"""Assign three editors and release blind passages in two stages."""

import random
from functools import partial
from pathlib import Path

from benchmarks.local_editing import (
    Record,
    brief_text,
    cases,
    digest,
    read,
    require,
    unlock,
    write,
)
from benchmarks.local_scans import scan

from .archive import raw
from .review import _cites, decide, packet, validate_decision
from .study import imported, manifest, persist, review_case, stage

EDITORS = ("editor1", "editor2", "editor3")
READERS = ("reader1", "reader2")


def load_trial(root: Path) -> tuple[Record, Record, Record]:
    """Recover the selected cases without disclosing private metadata."""
    frozen = manifest(root)
    edits = imported(root, frozen)
    comparisons = stage(root, "comparisons", edits)
    selected = {}
    for c in cases(frozen["spec"]):
        key = c["id"]
        if key in frozen["assignments"]:
            selected[key] = {
                **review_case(frozen, edits, c),
                "scan": comparisons["results"][key]["scan"],
            }
    return frozen, selected, comparisons


def _export(path: Path, data: Record) -> None:
    if not path.exists():
        write(path, data)
    require(digest(read(path)) == digest(data), "packet changed")


def _packets(
    root: Path, frozen: Record, selected: Record, comparisons: Record
) -> Record:
    packets: Record = {}
    for reviewer in EDITORS:
        directory = root / reviewer
        directory.mkdir(mode=0o700, exist_ok=True)
        hashes = {}
        for key, case in selected.items():
            if case["D"] is None:
                continue
            arm = frozen["assignments"][key][reviewer]
            body = packet(case, arm, reviewer).encode()
            path = directory / f"{key}.md"
            if not path.exists():
                with path.open("xb") as out:
                    out.write(body)
            require(path.read_bytes() == body, "changed review packet")
            hashes[key] = raw(body)
        index = {"reviewer": reviewer, "packets": hashes}
        _export(directory / "index.json", index)
        packets[reviewer] = index
    return persist(root, "packets", {"parent": digest(comparisons), "editors": packets})


def _decisions(
    root: Path, folder: Path, frozen: Record, selected: Record, packets: Record
) -> Record:
    entries: Record = {}
    for reviewer, index in packets["editors"].items():
        submission = read(folder / f"{reviewer}.json")
        require(
            submission["index"] == index
            and submission["decisions"].keys() == index["packets"].keys(),
            "wrong editor assignment",
        )
        for key, decision in submission["decisions"].items():
            try:
                validate_decision(selected[key], decision)
            except ValueError as exc:
                raise ValueError(f"{reviewer} {key}: {exc}") from exc
        entries[reviewer] = submission["decisions"]
    require(
        len(
            {
                item["reviewer_type"]
                for rows in entries.values()
                for item in rows.values()
            }
        )
        <= 1,
        "separate agent and human batches",
    )
    # Seal every proposal together, before revealing any common post-review checks.
    locked = persist(root, "proposals", {"parent": digest(packets), "entries": entries})
    final: Record = {}
    for key, case in selected.items():
        final[key] = {}
        if case["D"] is None:
            continue
        for reviewer, arm in frozen["assignments"][key].items():
            decision = entries[reviewer][key]
            name = f"choice-{key}-{reviewer}"
            if not (root / f"{name}.json").exists():
                result = decide(
                    case,
                    arm,
                    reviewer,
                    decision,
                    partial(scan, frozen["scanner"], case["profile"]),
                )
                persist(root, name, {"parent": digest(locked), "result": result})
            result = stage(root, name, locked)["result"]
            require(
                result["decision"] == decision
                and result["arm"] == arm
                and result["case_id"] == key
                and result["reviewer"] == reviewer,
                "invalid choice binding",
            )
            final[key][arm] = result
    return persist(root, "choices", {"parent": digest(locked), "results": final})


def _anonymous(selected: Record, choices: Record, seed: int) -> Record:
    rng = random.Random(seed)  # noqa: S311 - balanced reproducible presentation
    records: Record = {reader: {} for reader in READERS}
    for key, case in selected.items():
        texts = {"D": case["D"], "P": case["P"]}
        texts.update(
            {
                arm: r["text"]
                for arm, r in choices["results"][key].items()
                if r["disposition"] != "timeout"
            }
        )
        passages = list(dict.fromkeys(t for t in texts.values() if t is not None))
        rng.shuffle(passages)
        for reader in READERS:
            if passages:
                code = digest([reader, key, seed])[:12]
                labels = {str(n): t for n, t in enumerate(passages, 1)}
                records[reader][code] = {
                    "id": key,
                    "texts": labels,
                    "methods": {
                        m: next((i for i, v in labels.items() if v == t), None)
                        for m, t in texts.items()
                    },
                }
            passages.reverse()
    return records


def _release(root: Path, selected: Record, mapping: Record, *, facts: bool) -> Record:
    stage_name = "facts" if facts else "rank"
    assignments = {}
    for reader, rows in mapping["readers"].items():
        data = {}
        for code, row in rows.items():
            brief = selected[row["id"]]["brief"]
            item = {
                "purpose": brief["purpose"],
                "audience": brief["audience"],
                "texts": row["texts"],
            }
            if facts:
                item.update({k: brief[k] for k in ("brief", "facts", "protected")})
            data[code] = item
        public = {"reader": reader, "stage": stage_name, "cases": data}
        assignment = digest(public)
        _export(
            root / f"{stage_name}-{reader}.json", {"assignment": assignment, **public}
        )
        assignments[reader] = assignment
    return assignments


def _responses(folder: Path, assignments: Record, mapping: Record) -> Record:
    responses = {}
    for reader, expected in assignments.items():
        data = read(folder / f"{reader}.json")
        require(
            data["assignment"] == expected
            and data["cases"].keys() == mapping["readers"][reader].keys(),
            "wrong reader assignment",
        )
        responses[reader] = data["cases"]
    return responses


def _lock_ranks(root: Path, folder: Path, selected: Record, mapping: Record) -> Record:
    responses = _responses(
        folder, _release(root, selected, mapping, facts=False), mapping
    )
    for reader, rows in responses.items():
        for code, vote in rows.items():
            order = vote["order"]
            require(
                isinstance(order, list)
                and all(isinstance(group, list) and group for group in order)
                and sorted(k for group in order for k in group)
                == sorted(mapping["readers"][reader][code]["texts"])
                and isinstance(vote["reason"], str)
                and vote["reason"].strip(),
                "incomplete ranking",
            )
    return persist(root, "rankings", {"parent": digest(mapping), "votes": responses})


def review(
    root: Path,
    *,
    decisions: Path | None = None,
    rankings: Path | None = None,
    questions: bool = False,
    resolutions: Path | None = None,
) -> Record:
    """Export editor packets, lock choices, then lock both readings before facts."""
    frozen, selected, comparisons = load_trial(root)
    packets = _packets(root, frozen, selected, comparisons)
    if questions or resolutions is not None:
        return _clarify(root, selected, packets, resolutions)
    if rankings is not None:
        mapping = blind_stage(root, packets)
        votes = _lock_ranks(root, rankings, selected, mapping)
        return {
            "rankings": digest(votes),
            "facts": _release(root, selected, mapping, facts=True),
        }
    if decisions is None:
        return {
            "packets": digest(packets),
            "assignments": sum(len(v["packets"]) for v in packets["editors"].values()),
        }
    choices = _decisions(root, decisions, frozen, selected, packets)
    mapping = persist(
        root,
        "blind",
        {
            "parent": digest(choices),
            "readers": _anonymous(selected, choices, frozen["recipe"]["review_seed"]),
        },
    )
    return {
        "choices": digest(choices),
        "rank": _release(root, selected, mapping, facts=False),
    }


def blind_stage(root: Path, packets: Record) -> Record:
    """Verify the chain from the editor packets through anonymous label assignment."""
    proposals = stage(root, "proposals", packets)
    choices = stage(root, "choices", proposals)
    return stage(root, "blind", choices)


def _clarify(
    root: Path, selected: Record, packets: Record, folder: Path | None
) -> Record:
    """Ask only about unresolved evidence after every passage and ranking is fixed."""
    mapping = blind_stage(root, packets)
    rankings = stage(root, "rankings", mapping)
    choices = unlock(root, "choices")
    replies: Record = {}
    pending = 0
    for reviewer in EDITORS:
        items: Record = {}
        for key, results in choices["results"].items():
            for result in results.values():
                if result["reviewer"] != reviewer or result["disposition"] != "open":
                    continue
                cues = {
                    claim["id"]: claim
                    for row in result["report"]["observations"]
                    if row["kind"] == "additions" and row["version"] == "chosen"
                    for claim in row["observed"]
                }
                brief = selected[key]["brief"]
                items[key] = {
                    "source": brief_text(brief),
                    "text": result["text"],
                    "questions": {
                        k: cues.get(k, brief["facts"][int(k)] if k.isdigit() else k)
                        for k in result["unresolved"]
                        if not k.startswith("claim:")
                    },
                }
        pending += len(items)
        assignment = digest([reviewer, items])
        _export(
            root / f"questions-{reviewer}.json",
            {"assignment": assignment, "cases": items},
        )
        if folder is None:
            continue
        answers = read(folder / f"{reviewer}.json")
        require(
            answers["assignment"] == assignment
            and items.keys() == answers["cases"].keys(),
            "wrong clarification assignment",
        )
        for key, item in items.items():
            reply = answers["cases"][key]
            require(
                reply.keys() == item["questions"].keys(),
                "answer each open question or use null",
            )
            for question, answer in reply.items():
                source = (
                    item["questions"][question]
                    if question.isdigit()
                    else item["source"]
                )
                require(
                    answer is None
                    or (isinstance(answer, str) and _cites(answer, source)),
                    "cite exact source evidence",
                )
        replies[reviewer] = answers
    if folder is None:
        return {"open": pending}
    saved = persist(
        root, "clarifications", {"parent": digest(rankings), "replies": replies}
    )
    return {"clarifications": digest(saved), "open_before": pending}
