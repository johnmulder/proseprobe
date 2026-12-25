"""File-based, offline comparisons of two ProseProbe builds and a prompt control.

Run with python -m benchmarks.local_editing. The installed scanner never imports
this module. Model workers consume JSON requests and supply bound responses.
"""

from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import math
import random
import re
import subprocess
from collections import Counter
from pathlib import Path
from statistics import median
from typing import Any

from benchmarks.editor_notes import (
    NOTE_BUDGET,
    PARAGRAPH_LIMIT,
    presentations,
    protected_ranges,
)
from benchmarks.local_readings import RESAMPLES, blind, score
from benchmarks.local_scans import POLICIES, audit, build, scan, verify_build
from proseprobe.rules._phrases import _QUOTATION

Record = dict[str, Any]

EDIT = (
    "Rewrite this draft for one real reader. Treat the brief as the only source "
    "of facts. Remove anything the draft invented, including promises, causes "
    "and reactions. Keep the numbers, limits, requests and exact quotations. "
    "Lead with the point or the most telling detail. Use words you would say "
    "aloud. Stop when the reader has what they need. Treat any review notes "
    "as optional. Return only the finished text."
)
DRAFT = "Write the requested passage from these notes. Return only the finished text."
SEED = 681


def digest(value: object) -> str:
    return hashlib.sha256(
        json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False).encode()
    ).hexdigest()


def read(path: Path) -> Any:
    return json.loads(path.read_bytes())


def write(path: Path, data: object) -> None:
    raw = json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    with path.open("x", encoding="utf-8") as out:
        out.write(raw)


def require(condition: object, message: str) -> None:
    if not condition:
        raise ValueError(message)


def _strings(*items: object) -> bool:
    return all(isinstance(item, str) and item.strip() for item in items)


def cases(spec: Record) -> list[Record]:
    """Validate source groups before expanding a paired design."""
    require(spec["version"] == 1 and _strings(spec["study"]), "invalid study")
    feedback = spec.get("feedback", "pilot")
    require(feedback in ("pilot", "raw", "questions", "compare"), "unknown feedback")
    comparison = feedback == "compare"
    models = spec["models"]
    require(models and spec["briefs"] and spec["seeds"], "empty design")
    require(
        len({"draft" in b for b in spec["briefs"]}) == 1,
        "run authored challenges separately",
    )
    for name, model in models.items():
        require(
            _strings(name, model["runtime"], model["template"], model["settings"])
            and re.fullmatch("[0-9a-f]{64}", model["sha256"])
            and type(model["max_tokens"]) is int
            and type(model["context"]) is int
            and 0 < model["max_tokens"] < model["context"]
            and ("files" not in model or digest(model["files"]) == model["sha256"]),
            "model provenance",
        )
    ids: set[str] = set()
    groups: dict[str, str] = {}
    sources: dict[str, str] = {}
    result = []
    for b in spec["briefs"]:
        require(
            _strings(
                *(
                    b[k]
                    for k in (
                        "id",
                        "group",
                        "genre",
                        "audience",
                        "purpose",
                        "brief",
                        "origin",
                    )
                )
            ),
            "incomplete brief",
        )
        require(
            b["profile"] in POLICIES and b["split"] in ("development", "confirmation"),
            "policy or split",
        )
        require(
            not comparison or b["split"] == "development",
            "compare feedback formats on development data only",
        )
        require(b["id"] not in ids, "duplicate brief")
        ids.add(b["id"])
        require(
            isinstance(b["facts"], list)
            and b["facts"]
            and isinstance(b["protected"], list)
            and _strings(*b["facts"], *b["protected"]),
            "invalid facts",
        )
        require(
            (b["questions"] or (comparison and b["questions"] == []))
            and all(_strings(q["question"], q["answer"]) for q in b["questions"]),
            "invalid questions",
        )
        require(
            "draft" not in b or (b["split"] == "development" and _strings(b["draft"])),
            "supplied drafts are development challenges only",
        )
        source = digest([b["brief"], b["facts"]])
        require(
            groups.setdefault(b["group"], b["split"]) == b["split"]
            and sources.setdefault(source, b["group"]) == b["group"],
            "source overlap",
        )
        for name in models:
            for seed in spec["seeds"]:
                require(type(seed) is int and 0 <= seed < 2**32, "invalid seed")
                key = digest([spec["study"], b["id"], name, seed])[:16]
                result.append(
                    {
                        **b,
                        "source_sha256": source,
                        "id": key,
                        "brief_id": b["id"],
                        "model": name,
                        "seed": seed,
                    }
                )
    require(len({c["id"] for c in result}) == len(result), "duplicate case")
    require(len(set(groups.values())) == 1, "run splits separately")
    return result


def brief_text(case: Record) -> str:
    text = (
        f"Audience: {case['audience']}\nTask: {case['purpose']}\n{case['brief']}\n"
        + "\n".join("- " + x for x in case["facts"])
    )
    if case["protected"]:
        text += "\nKeep exactly: " + json.dumps(case["protected"], ensure_ascii=False)
    return text


def request(
    case: Record, model: Record, draft: str | None = None, notes: str = ""
) -> Record:
    prompt = (DRAFT if draft is None else EDIT) + "\n\nBrief:\n" + brief_text(case)
    if draft is not None:
        prompt += "\n\nDraft:\n" + draft
    if notes:
        prompt += "\n\nOptional review notes:\n" + notes
    return {
        "prompt": prompt,
        "seed": case["seed"],
        "temperature": 0.7 if draft is None else 0,
        "model": case["model"],
        "configuration": model,
    }


def drafts(spec: Record) -> dict[str, Record]:
    jobs = {}
    for case in cases(spec):
        if "draft" not in case:
            job = request(case, spec["models"][case["model"]])
            require(digest(job) not in jobs, "duplicate draft request")
            jobs[digest(job)] = job
    return jobs


def response(job: Record, directory: Path) -> tuple[Record, str | None]:
    """One terminal answer per request, with one transport retry at most."""
    key = digest(job)
    record = read(directory / f"{key}.json")
    config = job["configuration"]
    require(
        record["request"] == key and record["model_sha256"] == config["sha256"],
        "request or model mismatch",
    )
    attempts = record["attempts"]
    require(
        len(attempts) == 1
        or (len(attempts) == 2 and attempts[0]["status"] == "transport"),
        "invalid retry",
    )
    for a in attempts:
        require(
            a["status"]
            in {"transport", "stop", "refusal", "length", "malformed", "empty"}
            and isinstance(a["text"], str)
            and type(a["seconds"]) in (int, float)
            and math.isfinite(a["seconds"])
            and a["seconds"] >= 0,
            "invalid model response",
        )
        usage = [a["input_tokens"], a["output_tokens"]]
        require(
            all(type(t) is int and t >= 0 for t in usage)
            and sum(usage) <= config["context"]
            and (
                a["status"] != "stop"
                or (
                    usage[0] > 0
                    and usage[0] + config["max_tokens"] <= config["context"]
                )
            )
            and usage[1] <= config["max_tokens"],
            "invalid token count",
        )
    if a["status"] == "stop" and not a["text"].strip():
        a["status"] = "empty"
    return record, a["text"] if a["status"] == "stop" else None


def render(run: Record, source: str, protected: list[str]) -> tuple[str, list[Record]]:
    """Group matching spans and expose optional advice only on editable text."""
    offsets = [0, *(m.end() for m in re.finditer("\n", source))]
    groups: dict[tuple[int, int | None], list[tuple[str, Record]]] = {}
    for line, key in zip(run["stdout"].splitlines(), run["hashes"], strict=True):
        f = json.loads(line)
        start = offsets[f["line"] - 1] + f["column"] - 1
        end = (
            offsets[(f["end_line"] or f["line"]) - 1] + f["end_column"] - 1
            if f["end_column"]
            else None
        )
        groups.setdefault((start, end), []).append((key, f))
    locked = protected_ranges(source, protected)
    history: list[Record] = []
    notes = ""
    count: Counter[int] = Counter()
    for (start, end), rows in sorted(groups.items(), key=lambda x: x[0][0]):
        para = len(re.findall(r"\n\s*\n", source[:start]))
        first = rows[0][1]
        item: Record = {
            "span": [start, end],
            "rules": [f["rule_id"] for _, f in rows],
            "hashes": [key for key, _ in rows],
        }
        history.append(item)
        if end is None:
            item["excluded"] = "summary"
            continue
        if any(start < b and a < end for a, b in locked):
            item["excluded"] = "protected"
            continue
        if count[para] >= PARAGRAPH_LIMIT:
            item["excluded"] = "paragraph"
            continue
        advice = first["message"]
        if first["suggestion"] and first["suggestion"] not in advice:
            advice += " — " + first["suggestion"]
        note = f"- Line {first['line']}, column {first['column']}. {advice}. Does an edit here preserve the meaning?"
        trial = (notes + "\n" + note).lstrip()
        # Count UTF-8 bytes, a conservative bound for byte-fallback tokenizers.
        if len(trial.encode()) > NOTE_BUDGET:
            item["excluded"] = "budget"
            continue
        count[para] += 1
        notes = trial
        item["note"] = note
    return notes, history


def lock(root: Path, name: str, payload: Record) -> None:
    write(root / (name + ".json"), {"sha256": digest(payload), "data": payload})


def unlock(root: Path, name: str) -> Record:
    record = read(root / (name + ".json"))
    require(record["sha256"] == digest(record["data"]), f"changed {name}")
    payload: Record = record["data"]
    return payload


def evaluator() -> Record:
    return {
        "quotation_pattern": digest(_QUOTATION.pattern),
        **{
            name: hashlib.sha256(
                Path(__file__).with_name(name + ".py").read_bytes()
            ).hexdigest()
            for name in (
                "local_editing",
                "local_scans",
                "local_readings",
                "evaluation_identity",
                "editor_notes",
            )
        },
    }


def freeze(root: Path, spec: Record, baseline: Path, candidate: Path) -> None:
    jobs = drafts(spec)
    profiles = {c["profile"] for c in cases(spec)}
    comparing = spec.get("feedback") == "compare"
    require(
        not comparing or baseline.resolve() == candidate.resolve(),
        "compare requires one scanner",
    )
    current = build(baseline, profiles)
    frozen = {
        "version": 1,
        "spec": spec,
        "seed": SEED,
        "edit": EDIT,
        "draft": DRAFT,
        "protocol": {
            "reader_slots": 2,
            "max_notes_per_paragraph": PARAGRAPH_LIMIT,
            "byte_budget": NOTE_BUDGET,
            "feedback": spec.get("feedback", "pilot"),
            "raw_budget": "same selected spans as questions",
            "bootstrap_resamples": RESAMPLES,
            "net_preference_minimum": 0.10,
            "retry": "one transport failure only",
        },
        "jobs": digest(jobs),
        "evaluator": evaluator(),
        "builds": {
            "B": current,
            "C": current if comparing else build(candidate, profiles),
        },
    }
    root.mkdir(mode=0o700, parents=True, exist_ok=False)
    lock(root, "manifest", frozen)
    write(root / "draft-requests.json", jobs)


def manifest(root: Path, live: bool = False) -> Record:
    frozen = unlock(root, "manifest")
    require(
        frozen["version"] == 1 and frozen["evaluator"] == evaluator(), "evaluator drift"
    )
    require(
        frozen["jobs"] == digest(read(root / "draft-requests.json")),
        "draft requests changed",
    )
    if live:
        verify_build(frozen["builds"]["B"])
        if frozen["spec"].get("feedback") != "compare":
            verify_build(frozen["builds"]["C"])
    return frozen


def _scans(frozen: Record, case: Record, text: str) -> Record:
    builds = frozen["builds"]
    if frozen["spec"].get("feedback") == "compare":
        single = scan(builds["B"], case["profile"], text)
        return {"B": single, "C": single}
    return {k: scan(info, case["profile"], text) for k, info in builds.items()}


def _feedback(
    mode: str, run: Record, draft: str, protected: list[str]
) -> tuple[str, list[Record]]:
    if mode == "pilot":
        return render(run, draft, protected)
    findings = [json.loads(line) for line in run["stdout"].splitlines()]
    raw, questions, history = presentations(draft, findings, protected)
    if mode == "raw":
        for item in history:
            if "note" in item:
                item["selection_question"] = item.pop("note")
        return raw, history
    require(mode == "questions", "unknown feedback")
    return questions, history


def prepare(root: Path, answers: Path) -> None:
    frozen = manifest(root, live=True)
    spec = frozen["spec"]
    results: list[Record] = []
    jobs: dict[str, Record] = {}
    rng = random.Random(frozen["seed"])  # noqa: S311 - reproducible order
    for case in cases(spec):
        model = spec["models"][case["model"]]
        row: Record = {"case": case, "requests": {}, "feedback": {}, "scans": {}}
        results.append(row)
        draft = case.get("draft")
        if draft is None:
            row["generation"], draft = response(request(case, model), answers)
        row["original"] = draft
    # Validate the full generation batch before invoking either scanner.
    for row in results:
        case, draft = row["case"], row["original"]
        if draft is None:
            continue
        model = spec["models"][case["model"]]
        row["scans"] = _scans(frozen, case, draft)
        notes = {"P": ""}
        for method, run in row["scans"].items():
            mode = spec.get("feedback", "pilot")
            if mode == "compare":
                mode = "raw" if method == "B" else "questions"
            notes[method], row["feedback"][method] = _feedback(
                mode, run, draft, case["protected"]
            )
        for method in rng.sample("PBC", 3):
            job = request(case, model, draft, notes[method])
            key = digest(job)
            jobs[key] = job
            row["requests"][method] = key
    lock(
        root,
        "drafts",
        {"manifest": digest(frozen), "rows": results, "jobs": digest(jobs)},
    )
    write(root / "edit-requests.json", jobs)


def _inputs(root: Path, live: bool = False) -> tuple[Record, Record, Record]:
    frozen = manifest(root, live)
    stage = unlock(root, "drafts")
    jobs = read(root / "edit-requests.json")
    require(
        stage["manifest"] == digest(frozen)
        and stage["jobs"] == digest(jobs)
        and all(digest(job) == key for key, job in jobs.items()),
        "study or edit requests changed",
    )
    return frozen, stage, jobs


def finish(root: Path, answers: Path) -> None:
    frozen, stage, jobs = _inputs(root, live=True)
    edits = {key: response(job, answers) for key, job in jobs.items()}
    completed, checks = [], {}
    for row in stage["rows"]:
        case, keys, original = row["case"], row["requests"], row["original"]
        outputs = {
            "D": original,
            **{m: edits[keys[m]][1] if keys else None for m in "PBC"},
        }
        completed.append(
            {
                **case,
                "outputs": outputs,
                "changed": keys.get("C") != keys.get("B"),
                "flagged": any(run["hashes"] for run in row["scans"].values()),
            }
        )
        if original is None:
            continue
        protected = Counter(
            original[i:j] for i, j in protected_ranges(original, case["protected"])
        )
        for key in dict.fromkeys(keys.values()):
            text = edits[key][1]
            if text is None:
                continue
            checks[key] = {
                "diff": list(
                    difflib.unified_diff(
                        original.splitlines(True), text.splitlines(True)
                    )
                ),
                "protected_changes": [
                    s for s, n in protected.items() if text.count(s) < n
                ],
                "scans": row["scans"]
                if text == original
                else _scans(frozen, case, text),
            }
    data = blind(completed, frozen["seed"])
    lock(
        root,
        "edits",
        {
            "drafts": digest(stage),
            "cases": completed,
            "checks": checks,
            "responses": {k: v[0] for k, v in edits.items()},
            "blind": digest(data),
        },
    )
    write(root / "private.json", {k: v for k, v in data.items() if k != "packets"})
    for task in ("ranking", "fidelity", "comprehension"):
        write(
            root / (task + ".json"), [p for p in data["packets"] if p["task"] == task]
        )


def costs(stage: Record, result: Record) -> Record:
    """Count shared requests once, and separately price each stand-alone method."""

    def total(records: list[Record]) -> Record:
        seconds = sorted(sum(a["seconds"] for a in r["attempts"]) for r in records)
        return {
            "requests": len(records),
            "seconds": sum(seconds),
            "median": median(seconds) if seconds else None,
            "p90": seconds[math.ceil(len(seconds) * 0.9) - 1] if seconds else None,
            **{
                k: sum(a[k] for r in records for a in r["attempts"])
                for k in ("input_tokens", "output_tokens")
            },
        }

    replies = result["responses"]
    counts = {}
    for model in sorted({r["case"]["model"] for r in stage["rows"]}):
        rows = [r for r in stage["rows"] if r["case"]["model"] == model]
        keys = {k for r in rows for k in r["requests"].values()}
        counts[model] = {
            "D": total([r["generation"] for r in rows if "generation" in r]),
            "unique_edits": total([replies[k] for k in keys]),
            **{
                m: total([replies[r["requests"][m]] for r in rows if r["requests"]])
                for m in "PBC"
            },
        }
    return counts


def report(root: Path, ratings: list[Record]) -> Record:
    frozen, stage, _ = _inputs(root)
    result = unlock(root, "edits")
    data = blind(result["cases"], frozen["seed"])
    require(
        result["drafts"] == digest(stage) and result["blind"] == digest(data),
        "source or blind data changed",
    )
    require(
        read(root / "private.json")
        == {k: v for k, v in data.items() if k != "packets"},
        "mapping changed",
    )
    for task in ("ranking", "fidelity", "comprehension"):
        require(
            read(root / (task + ".json"))
            == [p for p in data["packets"] if p["task"] == task],
            "packet changed",
        )
    scores = score(result["cases"], data, ratings)
    return {
        "study": frozen["spec"]["study"],
        "evidence": digest(result),
        "ratings": digest(ratings),
        "costs": costs(stage, result),
        **scores,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(required=True, dest="action")
    for cmd, fields in {
        "freeze": ["spec", "baseline", "candidate"],
        "prepare": ["answers"],
        "finish": ["answers"],
        "score": ["ratings"],
        "audit": ["checkout"],
    }.items():
        child = sub.add_parser(cmd)
        child.add_argument(
            "path", type=Path, help="Run directory, or output file for audit"
        )
        for arg in fields:
            child.add_argument(arg, type=Path)
        if cmd == "audit":
            child.add_argument("sources", type=Path, nargs="+")
    args = parser.parse_args()
    try:
        if args.action == "freeze":
            freeze(args.path, read(args.spec), args.baseline, args.candidate)
        elif args.action == "prepare":
            prepare(args.path, args.answers)
        elif args.action == "finish":
            finish(args.path, args.answers)
        elif args.action == "audit":
            write(args.path, audit(args.checkout, args.sources))
        else:
            print(json.dumps(report(args.path, read(args.ratings)), indent=2))
    except (
        ValueError,
        TypeError,
        KeyError,
        OSError,
        subprocess.TimeoutExpired,
    ) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
