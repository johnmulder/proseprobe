"""Separate operational results from independently assessed passage quality."""

from collections import Counter, defaultdict
from pathlib import Path
from statistics import median, quantiles

from benchmarks.local_editing import Record, digest, read, unlock

from ..archive import raw
from .batch import evidence, versions
from .design import code
from .readings import judgments
from .statistics import summarize


def _cost(records: list[Record]) -> Record:
    attempts = [a for r in records for a in r["attempts"]]
    times = [sum(a["seconds"] for a in r["attempts"]) for r in records]
    return {
        "requests": len(records),
        "attempts": len(attempts),
        "status": dict(Counter(a["status"] for a in attempts)),
        "input_tokens": sum(a["input_tokens"] for a in attempts),
        "output_tokens": sum(a["output_tokens"] for a in attempts),
        "seconds": round(sum(times), 3),
        "median_seconds": median(times) if times else None,
        "p90_seconds": quantiles(times, n=10, method="inclusive")[8]
        if len(times) > 1
        else None,
    }


def costs(root: Path, targets: Record) -> Record:
    """Count identical requests once for actual cost and once per standalone arm."""
    jobs = read(root / "draft-requests.json")
    edits = read(root / "edit-requests.json")
    replies = {k: unlock(root, "receipts/" + k)["response"] for k in jobs | edits}
    arms: dict[str, set[str]] = defaultdict(set)
    arms["D"] = set(jobs)
    for row in targets["rows"].values():
        for name, key in row["requests"].items():
            arms[name].add(key)
        for policy, plan in row["plans"].items():
            if plan["target"]:
                arms[policy + "/G"].add(row["requests"]["P"])
    return {
        "actual": _cost(list(replies.values())),
        "by_model": {
            m: _cost(
                [
                    r
                    for k, r in replies.items()
                    if (jobs.get(k) or edits[k])["model"] == m
                ]
            )
            for m in {j["model"] for j in (jobs | edits).values()}
        },
        "incremental": {
            name: _cost([replies[k] for k in sorted(keys)])
            for name, keys in arms.items()
        },
    }


def _operations(row: Record, result: Record, policy: str, counts: Counter[str]) -> None:
    plan = row["plans"][policy]
    target = plan["target"]
    counts["assigned"] += 1
    counts["eligible"] += int(bool(target))
    for item in plan["excluded"]:
        counts["excluded/" + item["reason"]] += 1
    if target:
        counts.update("target/" + rule for rule in set(target["rules"]))
    versions_by_method = versions(row, result, policy)
    for m, text in versions_by_method.items():
        name = m
        if m == "G":
            name = "P" if target else "D"
        elif m in ("W", "L"):
            name = policy + "/" + m
            attempt = result["outcomes"][policy][m]
            counts[m + "/" + attempt["status"]] += 1
            if attempt["status"] in ("failure", "rejected"):
                counts[m + "/referred"] += 1
                counts[m + "/reason/" + attempt["reason"]] += 1
            if attempt.get("references"):
                counts[m + "/check_references"] += 1
        if text is not None:
            counts[m + "/completed"] += 1
            counts[m + "/changed"] += int(text != row["case"]["D"])
            counts[m + "/hard_failures"] += int(bool(result["hard"][name]))
            if target and policy == "source":
                # Presence only. A reader must check the relation and units.
                counts[m + "/expected_spelling_only"] += int(
                    target["expected"] in text and target["observed"] not in text
                )
        else:
            counts[m + "/absent"] += 1


def score(
    root: Path, ratings: Path | None = None, rulings: Path | None = None
) -> Record:
    """Preserve all assignments and evaluate each target family independently."""
    frozen, targets, saved = evidence(root)
    result: Record = {
        "manifest": digest(frozen),
        "targets": digest(targets),
        "evidence": digest(saved),
        "code": code("selection", "batch", "patch", "readings", "report", "statistics"),
        "scanner": frozen["scanner"]["identity"]["source_sha256"],
        "costs": costs(root, targets),
        "operations": {},
        "quality": {},
    }
    if ratings is not None:
        outcomes, ranks, receipt = judgments(root, targets, saved, ratings, rulings)
        result["readings"] = receipt
    elif rulings is not None:
        raise ValueError("supply ratings with the rulings")
    for policy in frozen["recipe"]["policies"]:
        groups: dict[str, list[Record]] = defaultdict(list)
        counts: dict[str, Counter[str]] = defaultdict(Counter)
        for key, row in targets["rows"].items():
            case = row["case"]
            group = case["kind"]
            assessed = saved["rows"][key]
            for suffix in ("", "/" + case["model"]):
                _operations(row, assessed, policy, counts[group + suffix])
            if ratings is None:
                continue
            methods = {}
            eligible = row["plans"][policy]["target"] is not None
            for m, text in versions(row, assessed, policy).items():
                name = (
                    m
                    if m in "DP"
                    else "P"
                    if m == "G" and eligible
                    else "D"
                    if m == "G"
                    else policy + "/" + m
                )
                methods[m] = {
                    "sha256": raw(text.encode()) if text is not None else None,
                    "verdict": outcomes[key, text] if text is not None else "absent",
                    "hard_failures": assessed["hard"][name],
                    "ranks": ranks[key, text] if text is not None else [],
                }
            groups[group].append(
                {
                    **{
                        k: case[k]
                        for k in ("id", "group", "model", "seed", "genre", "kind")
                    },
                    "eligible": eligible,
                    "band": "long"
                    if case["contract"].get("words", {}).get("max", 0) > 100
                    else "short",
                    "methods": methods,
                }
            )
        result["operations"][policy] = dict(counts)
        if groups:
            result["quality"][policy] = {k: summarize(v) for k, v in groups.items()}
    return result
