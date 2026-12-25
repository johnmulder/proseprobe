"""Explore two editorial questions against the ordinary review on the same sources."""

import argparse
import json
from collections import Counter, defaultdict
from functools import partial
from pathlib import Path

from benchmarks.local_editing import (
    Record,
    cases,
    digest,
    read,
    request,
    require,
    unlock,
)
from benchmarks.local_scans import scan

from .. import review, study, trial
from ..archive import raw
from . import comprehension, design

QUESTIONS = {
    "K": "Which term or step, if any, assumes knowledge this reader may lack?",
    "R": "Can the reader see how each paragraph follows from the previous one, or how the sentences connect in a single paragraph?",
}


def _sources(ordinary: Path, pilot: Record, core: Record) -> Record:
    """Reconstruct only selected D and P from the receipts locked by pilot.preview."""
    require(
        pilot["recipe"]["core_manifest"] == digest(core)
        and set(pilot["assignments"]) == set(core["selection"].values()),
        "different review selection",
    )
    drafts = study.stage(ordinary, "drafts", pilot)
    selected = {}
    spec = pilot["spec"]
    for case in cases(spec):
        key = case["id"]
        if key not in pilot["assignments"]:
            continue
        model = spec["models"][case["model"]]
        row = drafts["rows"][key]
        idx = digest(request(case, model))
        original = study.stage(ordinary, "receipts/" + idx, pilot)
        require(
            original["request"] == idx
            and digest(original) == row["D_receipt"]
            and original["text"] == row["D"],
            "wrong draft receipt",
        )
        text = None
        if row["D"] is not None:
            idx = digest(request(case, model, row["D"]))
            edit = study.stage(ordinary, "receipts/" + idx, drafts)
            require(edit["request"] == idx, "wrong edit receipt")
            text = edit["text"]
        selected[key] = study.review_case(
            pilot, {"rows": {key: {"D": row["D"], "P": text}}}, case
        )
    return selected


def _packets(ordinary: Path, root: Path, pilot: Record, selected: Record) -> Record:
    """Counterbalance the two questions within each model and length block."""
    blocks: dict[tuple[str, int], list[str]] = defaultdict(list)
    for key, case in selected.items():
        blocks[case["model"], case["seconds"]].append(key)
    slots: Record = {}
    indices: Record = {}
    models = sorted({model for model, _ in blocks})
    for (model, seconds), keys in sorted(blocks.items()):
        position = models.index(model) + int(seconds > 300)
        for i, key in enumerate(sorted(keys), position):
            case = selected[key]
            if case["D"] is None:
                continue
            editor = next(e for e, a in pilot["assignments"][key].items() if a == "A")
            original = review.packet(case, "A", editor).encode()
            require(
                (ordinary / editor / f"{key}.md").read_bytes() == original,
                "ordinary packet mismatch",
            )
            slots[key] = {
                "A": editor,
                "K": "e1" if i % 2 == 0 else "e2",
                "R": "e2" if i % 2 == 0 else "e1",
            }
    for name in ("e1", "e2"):
        directory = root / name
        directory.mkdir(mode=0o700, exist_ok=True)
        hashes = {}
        for key, arms in slots.items():
            arm = "K" if arms["K"] == name else "R"
            body = (
                review.packet(selected[key], "A", name)
                .replace("## Brief", QUESTIONS[arm] + "\n\n## Brief", 1)
                .encode()
            )
            path = directory / f"{key}.md"
            if not path.exists():
                with path.open("xb") as file:
                    file.write(body)
            require(path.read_bytes() == body, "changed editor packet")
            hashes[key] = raw(body)
        indices[name] = {"reviewer": name, "packets": hashes}
        trial._export(directory / "index.json", indices[name])
    return study.persist(
        root,
        "packets",
        {
            "parent": digest(pilot),
            "code": design.code("questions", "comprehension"),
            "inputs": digest(selected),
            "slots": slots,
            "indices": indices,
        },
    )


def _choices(
    ordinary: Path, root: Path, pilot: Record, selected: Record, packets: Record
) -> Record:
    """Lock all three decisions before running shared checks on any choice."""
    decisions: Record = {}
    for name in (*trial.EDITORS, "e1", "e2"):
        folder = ordinary if name in trial.EDITORS else root
        index = read(folder / name / "index.json")
        data = read(folder / "decisions-in" / f"{name}.json")
        require(
            index == data["index"]
            and index["reviewer"] == name
            and data["decisions"].keys()
            == index["packets"].keys()
            == packets["slots"].keys(),
            "wrong editor assignment",
        )
        for key, arms in packets["slots"].items():
            for arm, reviewer in arms.items():
                if reviewer != name:
                    continue
                item = data["decisions"][key]
                require(
                    index["packets"][key]
                    == raw((folder / name / f"{key}.md").read_bytes()),
                    "changed packet hash",
                )
                review.validate_decision(selected[key], item)
                decisions.setdefault(key, {})[arm] = item
    require(
        len({d["reviewer_type"] for row in decisions.values() for d in row.values()})
        <= 1,
        "mixed reviewer types",
    )
    proposals = study.persist(
        root, "proposals", {"parent": digest(packets), "entries": decisions}
    )

    def rescan(profile: str, text: str) -> Record:
        name = "scan-" + digest([profile, text])
        if (root / (name + ".json")).exists():
            return unlock(root, name)
        return study.persist(root, name, scan(pilot["scanner"], profile, text))

    results: Record = {}
    for key, arms in packets["slots"].items():
        case = selected[key]
        results[key] = {
            arm: review.decide(
                case, "A", name, decisions[key][arm], partial(rescan, case["profile"])
            )
            for arm, name in arms.items()
        }
    if (ordinary / "choices.json").exists():
        official = unlock(ordinary, "choices")["results"]
        for key, row in results.items():
            require(
                all(
                    row["A"][k] == official[key]["A"][k]
                    for k in ("decision", "text", "disposition")
                ),
                "ordinary review drift",
            )
    return study.persist(
        root, "choices", {"parent": digest(proposals), "results": results}
    )


def _effort(folder: Path) -> Record:
    """Keep ease ratings private and pass only answers to the grader."""
    mapping = unlock(folder, "comprehension")
    ratings = {}
    plain = folder / "answers"
    plain.mkdir(mode=0o700, exist_ok=True)
    packets = {}
    for slot in "ab":
        packet = read(folder / f"read-{slot}.json")
        submissions = comprehension._submission(
            folder / "answers-in" / f"{slot}.json", packet
        )
        answers: Record = {}
        for key, item in submissions.items():
            if item is None:
                answers[key] = None
                continue
            require(
                isinstance(item, dict)
                and item.keys() == {"answer", "ease"}
                and isinstance(item["answer"], str)
                and item["answer"].strip()
                and type(item["ease"]) is int
                and item["ease"] in (1, 2, 3),
                "invalid answer or ease",
            )
            ratings[key] = item["ease"]
            answers[key] = item["answer"]
        packets[slot] = {"assignment": packet["assignment"], "cases": answers}
    saved = study.persist(
        folder,
        "effort",
        {"parent": digest(mapping), "ratings": ratings, "answers": digest(packets)},
    )
    for slot, packet in packets.items():
        trial._export(plain / f"{slot}.json", packet)
    return saved


def _comparison(
    folder: Path, command: str, arm: str, core: Record, choices: Record
) -> Record:
    frozen = {**core, "question": arm, "choices": digest(choices)}
    rows = {}
    for key in core["selection"].values():
        row = choices["results"].get(key, {})
        rows[key] = {
            "outputs": {
                alias: row[label]["text"]
                if row and row[label]["disposition"] != "timeout"
                else None
                for alias, label in (("L", arm), ("P", "A"))
            }
        }
    results = {"rows": rows}
    if command == "read":
        folder.mkdir(mode=0o700, exist_ok=True)
        (folder / "answers-in").mkdir(mode=0o700, exist_ok=True)
        return comprehension.prepare(folder, frozen, results)
    effort = _effort(folder)
    if command == "grade":
        return comprehension.grade(folder, frozen, results, folder / "answers")
    report = comprehension.score(
        folder, frozen, results, folder / "answers", folder / "grades.json"
    )
    pairs = unlock(folder, "comprehension")["pairs"]
    report["effort"] = digest(effort)
    for section in ("all", "different_pairs"):
        block = report[section]
        for alias, label in (("L", arm), ("P", "A")):
            counts = block.pop(alias)
            ease = Counter(
                effort["ratings"][p[alias]]
                for p in pairs
                if p[alias] in effort["ratings"]
                and (section == "all" or (not p["same"] and p["L"] and p["P"]))
            )
            counts["ease"] = {"easy": ease[1], "reread": ease[2], "uncertain": ease[3]}
            block[label] = counts
    return report


def run(command: str, core: Path, ordinary: Path, root: Path) -> Record:
    """Prepare editor packets, release two reader pairs, grade or score."""
    require(command in ("prepare", "read", "grade", "score"), "unknown step")
    require(
        root.resolve() not in {core.resolve(), ordinary.resolve()},
        "use a separate question trial directory",
    )
    frozen = design.manifest(core)
    pilot = study.manifest(ordinary)
    selected = _sources(ordinary, pilot, frozen)
    if command == "prepare":
        root.mkdir(mode=0o700, parents=True, exist_ok=True)
        (root / "decisions-in").mkdir(mode=0o700, exist_ok=True)
    packets = _packets(ordinary, root, pilot, selected)
    if command == "prepare":
        return {"packets": digest(packets), "assignments": 2 * len(packets["slots"])}
    choices = _choices(ordinary, root, pilot, selected, packets)
    report: Record = {
        "choices": digest(choices),
        "arms": {},
        "missing_drafts": len(selected) - len(choices["results"]),
    }
    for arm in "AKR":
        records = [row[arm] for row in choices["results"].values()]
        report["arms"][arm] = {
            "actions": dict(Counter(r["decision"]["action"] for r in records)),
            "dispositions": dict(Counter(r["disposition"] for r in records)),
        }
    for arm in QUESTIONS:
        report[arm] = _comparison(root / arm, command, arm, frozen, choices)
    return report


def main() -> None:
    """Run the exploratory review separately from the primary comparison."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("prepare", "read", "grade", "score"))
    for arg in ("core", "ordinary", "root"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    try:
        result = run(args.command, args.core, args.ordinary, args.root)
    except (OSError, KeyError, ValueError, TypeError) as error:
        parser.error(str(error))
    print(json.dumps(result, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
