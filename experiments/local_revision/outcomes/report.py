"""Report blind preference, fidelity, constraints and costs on original assignments."""

from collections import Counter, defaultdict
from pathlib import Path

from benchmarks.local_editing import Record, digest, read, require, unlock

from ..analysis import _adjudicate
from ..archive import raw
from ..selective.report import _cost
from ..study import stage
from . import comprehension
from .design import code
from .evaluate import blind, evidence
from .scoring import summarize


def _claims(ratings: list[Record]) -> Record:
    """Count stable fact IDs and exact added excerpts. Do not guess at paraphrases."""
    result = {}
    for i, checks in enumerate(zip(*(r["facts"] for r in ratings), strict=True)):
        statuses = {
            "ok" if s == "preserved" else "unresolved" if s == "unresolved" else "error"
            for s, _ in checks
        }
        result[f"fact:{i}"] = (
            next(iter(statuses)) if len(statuses) == 1 else "unresolved"
        )
    quotes = Counter(digest(q) for r in ratings for q in set(r["additions"]))
    result.update(
        {
            "added:" + key: "error" if n == len(ratings) else "unresolved"
            for key, n in quotes.items()
        }
    )
    return result


def _readings(
    mapping: Record, ranked: Record, locked: Record
) -> tuple[dict[tuple[str, str], list[int]], dict[tuple[str, str], list[Record]]]:
    ranks: dict[tuple[str, str], list[int]] = defaultdict(list)
    reviews: dict[tuple[str, str], list[Record]] = defaultdict(list)
    for reader, items in mapping["readers"].items():
        for label, item in items.items():
            key = item["id"]
            for i, tie in enumerate(ranked["votes"][reader][label]["order"]):
                for n in tie:
                    pair = (key, item["texts"][n])
                    ranks[pair].append(i)
                    reviews[pair].append(locked["reviews"][reader][label][n])
    return ranks, reviews


def _assess(
    root: Path, targets: Record, results: Record, folder: Path, rulings: Path | None
) -> tuple[Record, Record]:
    selected, expected = blind(targets, results)
    mapping = stage(root, "blind", results)
    require(mapping == expected, "changed blind mapping")
    ranked = stage(root, "rankings", mapping)
    verdicts, receipt = _adjudicate(root, selected, mapping, ranked, folder, rulings)
    locked = stage(root, "readings", ranked)
    decisions = (
        stage(root, "adjudication", locked)["rulings"]["cases"] if rulings else {}
    )
    ranks, reviews = _readings(mapping, ranked, locked)
    scores: Record = defaultdict(dict)
    for (key, text), verdict in verdicts.items():
        decision = decisions.get(digest([key, text])[:16])
        claims = _claims([decision] if decision else reviews[key, text])
        scores[key][text] = {
            "sha256": raw(text.encode()),
            "verdict": verdict,
            "ranks": ranks[key, text],
            "claims": claims,
        }
    return scores, {**receipt, "rankings": digest(ranked)}


def _length(case: Record, text: str | None) -> str | None:
    if text is None:
        return None
    limits = case["contract"]["words"]
    n = len(text.split())
    return "short" if n < limits["min"] else "long" if n > limits["max"] else "met"


def _costs(root: Path, targets: Record, methods: str) -> Record:
    drafts = read(root / "draft-requests.json")
    jobs = drafts | read(root / "edit-requests.json")
    receipts = {k: unlock(root, "receipts/" + k)["response"] for k in jobs}
    keys: dict[str, set[str]] = defaultdict(set)
    keys["D"] = set(drafts)
    for row in targets["rows"].values():
        for m, idx in row["requests"].items():
            keys[m].add(idx)
        if row["plans"]["claim"]["target"]:
            keys["G"].add(row["requests"]["P"])
    return {
        "actual": _cost(list(receipts.values())),
        "by_model": {
            name: _cost(
                [receipts[k] for k, job in jobs.items() if job["model"] == name]
            )
            for name in sorted({job["model"] for job in jobs.values()})
        },
        "incremental": {
            m: _cost([receipts[k] for k in sorted(keys[m])]) for m in methods
        },
    }


def _operations(targets: Record, results: Record) -> Record:
    counts: Counter[str] = Counter()
    for key, row in targets["rows"].items():
        value = results["rows"][key]
        counts["assigned"] += 1
        counts["decision/" + targets["decisions"][key]["action"]] += 1
        for name, plan in row["plans"].items():
            if plan["target"]:
                counts["eligible/" + name] += 1
            counts.update(name + "/excluded/" + x["reason"] for x in plan["excluded"])
        for m, record in value["attempts"].items():
            counts[m + "/" + record["status"]] += 1
            if record["status"] in ("failure", "rejected"):
                counts[m + "/reason/" + record["reason"]] += 1
            if record.get("references"):
                counts[m + "/references"] += 1
        for m, text in value["outputs"].items():
            if text is not None:
                counts[m + "/changed"] += int(text != row["case"]["D"])
                counts[m + "/completed"] += 1
                counts[m + "/length/" + str(_length(row["case"], text))] += 1
                counts[m + "/hard_failures"] += int(bool(value["hard"][m]))
                counts[m + "/literal_failure"] += int(
                    any(x.startswith("literal/") for x in value["hard"][m])
                )
    return dict(counts)


def _rows(
    frozen: Record, targets: Record, results: Record, scores: Record
) -> list[Record]:
    rows = []
    for key, row in targets["rows"].items():
        case = row["case"]
        saved = results["rows"][key]
        versions = {}
        for m, text in saved["outputs"].items():
            result = (
                scores[key][text]
                if text is not None
                else {"sha256": None, "verdict": "absent", "ranks": []}
            )
            versions[m] = {
                **result,
                "length": _length(case, text),
                "hard_failures": saved["hard"][m],
            }
        rows.append(
            {
                **{
                    field: case[field]
                    for field in ("id", "group", "genre", "model", "seed")
                },
                "kind": frozen["sample"],
                "band": str(case["contract"]["words"]["min"]),
                "eligible": {
                    p: plan["target"] is not None for p, plan in row["plans"].items()
                },
                "methods": versions,
            }
        )
    return rows


def score(
    root: Path,
    ratings: Path | None = None,
    rulings: Path | None = None,
    answers: Path | None = None,
    grades: Path | None = None,
) -> Record:
    """Rebuild all outputs. Never substitute an original for a failed attempt."""
    frozen, targets, results = evidence(root)
    report = {
        "manifest": digest(frozen),
        "targets": digest(targets),
        "evidence": digest(results),
        "scanner": frozen["scanner"]["identity"]["source_sha256"],
        "code": code(
            "batch", "targets", "evaluate", "scoring", "report", "comprehension"
        ),
        "costs": _costs(root, targets, frozen["methods"]),
        "operations": _operations(targets, results),
    }
    require(rulings is None or ratings is not None, "rulings require ratings")
    require((grades is None) == (answers is None), "supply both answers and grades")
    if ratings is not None:
        scores, report["readings"] = _assess(root, targets, results, ratings, rulings)
        report["quality"] = summarize(
            _rows(frozen, targets, results, scores),
            frozen["methods"],
            tuple(frozen["contrasts"]),
        )
        for m, method in report["quality"]["all"]["methods"].items():
            seconds = report["costs"]["incremental"][m]["seconds"]
            if m != "D":
                seconds += report["costs"]["incremental"]["D"]["seconds"]
            method["model_seconds_per_usable"] = (
                seconds / method["usable"] if method["usable"] else None
            )
    if grades is not None and answers is not None:
        report["comprehension"] = comprehension.score(
            root, frozen, results, answers, grades
        )
    return report


def reviewer_score(root: Path, ratings: Path, rulings: Path | None = None) -> Record:
    """Extend the three-editor score with paired intervals for F and S versus A."""
    from .. import analysis, trial
    from ..selective.statistics import _comparison

    data = analysis.score(root, ratings, rulings)
    frozen, selected, checks = trial.load_trial(root)
    require(
        frozen["history"] is None and "core_manifest" in frozen["recipe"],
        "expected a fresh pilot",
    )
    mapping = trial.blind_stage(root, stage(root, "packets", checks))
    ranked = stage(root, "rankings", mapping)
    decisions = unlock(root, "choices")
    outcomes, _ = _adjudicate(root, selected, mapping, ranked, ratings, rulings)
    ranks, _ = _readings(mapping, ranked, stage(root, "readings", ranked))
    rows = []
    for key, case in selected.items():
        methods = {}
        for method in "AFS":
            result = decisions["results"][key].get(method, {})
            text = (
                result.get("text") if result.get("disposition") != "timeout" else None
            )
            methods[method] = {
                "sha256": raw(text.encode()) if text else None,
                "ranks": ranks[key, text] if text is not None else [],
                "verdict": outcomes[key, text] if text is not None else "absent",
                "hard_failures": []
                if result.get("disposition") == "ready"
                else ["not-ready"],
            }
        rows.append(
            {"group": case["brief"]["id"], "model": case["model"], "methods": methods}
        )
    data["paired"] = {
        contrast: _comparison(rows, contrast, True) for contrast in ("F-A", "S-A")
    }
    data["code"] = code("report", "pilot")
    return data
