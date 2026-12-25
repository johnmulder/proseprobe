"""Lock D before selecting targets and keep every single-attempt model response."""

import random
from pathlib import Path

from benchmarks.local_editing import (
    Record,
    cases,
    digest,
    read,
    request,
    require,
    unlock,
    write,
)
from benchmarks.local_scans import scan

from ..archive import raw
from ..fidelity import compare, hard_failures
from ..study import _collect, persist, stage
from . import patch, selection
from .design import code, manifest


def _jobs(root: Path, name: str, jobs: Record) -> None:
    path = root / (name + ".json")
    if not path.exists():
        write(path, jobs)
    require(list(read(path).items()) == list(jobs.items()), "changed worker queue")


def _pending(root: Path, jobs: Record) -> Record:
    name = f"pending-{digest(jobs)}"
    _jobs(root, name, jobs)
    return {"queue": name + ".json", "remaining": len(jobs)}


def _select(frozen: Record, receipts: Record) -> tuple[Record, Record]:
    spec = frozen["spec"]
    jobs: Record = {}
    rows: Record = {}
    for item in cases(spec):
        model = spec["models"][item["model"]]
        meta = frozen["metadata"][item["brief_id"]]
        key = item["id"]
        first = None
        if "draft" in item:
            draft = item["draft"]
        else:
            first = receipts[digest(request(item, model))]
            draft = first["text"]
        brief = {
            k: item[k] for k in ("audience", "purpose", "brief", "facts", "protected")
        }
        case = {
            **meta,
            "id": key,
            "brief": {**brief, "case_id": key, "id": meta["brief_id"]},
            "D": draft,
            **{k: item[k] for k in ("seed", "genre", "profile", "model", "group")},
        }
        plans = {
            policy: selection.select(case, policy)
            for policy in frozen["recipe"]["policies"]
        }
        indices = {}
        if draft is not None:
            calls = {"P": request(item, model, draft)}
            for policy, plan in plans.items():
                if plan["target"] is not None:
                    for method in ("W", "L"):
                        calls[policy + "/" + method] = patch.request(
                            case, model, plan["target"], method
                        )
            for name, job in calls.items():
                idx = digest(job)
                jobs[idx] = job
                indices[name] = idx
        rows[key] = {
            "case": case,
            "plans": plans,
            "requests": indices,
            "generation": digest(first) if first else None,
            "draft_sha256": raw(draft.encode()) if draft is not None else None,
        }
    order = list(jobs)
    random.Random(681).shuffle(order)  # noqa: S311 - reproducible assignment order
    return rows, {k: jobs[k] for k in order}


def prepare(root: Path, answers: Path) -> Record:
    """Accept partial draft batches. Publish edits only after all selections lock."""
    frozen = manifest(root)
    first, pending = _collect(
        root, answers, digest(frozen), read(root / "draft-requests.json"), None
    )
    if pending:
        return _pending(root, pending)
    rows, jobs = _select(frozen, first)
    saved = persist(
        root,
        "targets",
        {
            "parent": digest(frozen),
            "rows": rows,
            "jobs": digest(list(jobs.items())),
            "code": code("batch", "selection", "patch"),
        },
    )
    _jobs(root, "edit-requests", jobs)
    return {
        "targets": digest(saved),
        "requests": len(jobs),
        "remaining": 0,
        "eligible": {
            p: sum(r["plans"][p]["target"] is not None for r in rows.values())
            for p in frozen["recipe"]["policies"]
        },
    }


def _inputs(root: Path) -> tuple[Record, Record, Record]:
    frozen = manifest(root)
    targets = stage(root, "targets", frozen)
    require(
        targets["code"] == code("batch", "selection", "patch"),
        "selection or patch code changed",
    )
    jobs = read(root / "edit-requests.json")
    require(targets["jobs"] == digest(list(jobs.items())), "changed edit requests")
    first = {
        k: stage(root, "receipts/" + k, frozen)
        for k in read(root / "draft-requests.json")
    }
    rows, expected = _select(frozen, first)
    require(rows == targets["rows"] and expected == jobs, "target or receipt mismatch")
    return frozen, targets, jobs


def _result(case: Record, plan: Record, method: str, item: Record | None) -> Record:
    if item is None:
        return {"status": "skipped" if case["D"] else "no-draft", "text": case["D"]}
    if item["text"] is None:
        return {
            "status": "failure",
            "reason": item["response"]["attempts"][-1]["status"],
            "text": None,
        }
    result = patch.apply(case, plan["target"], method, item["text"])
    # Keep one consolidated source report for the whole comparison.
    del result["report"]
    return result


def _scan(root: Path, scanner: Record, profile: str, text: str) -> str:
    name = "scans/" + digest([profile, text])
    if not (root / (name + ".json")).exists():
        persist(root, name, scan(scanner, profile, text))
    report = unlock(root, name)
    require(
        report["policy"] == profile and report["source_sha256"] == raw(text.encode()),
        "changed profile scan",
    )
    return digest(report)


def _evaluate(root: Path, frozen: Record, row: Record, answers: Record) -> Record:
    case = row["case"]
    draft = case["D"]
    receipts = {method: answers[idx] for method, idx in row["requests"].items()}
    full = receipts["P"]["text"] if draft else None
    outputs = {"D": draft, "P": full}
    results = {}
    for policy, plan in row["plans"].items():
        outcomes = {}
        for method in ("W", "L"):
            key = policy + "/" + method
            item = receipts.get(key)
            outcome = _result(case, plan, method, item)
            outputs[key] = outcome["text"]
            outcomes[method] = outcome
        results[policy] = outcomes
    scans = {
        name: _scan(root, frozen["scanner"], case["profile"], text)
        for name, text in outputs.items()
        if text is not None
    }
    report = compare(case["brief"], case["contract"], outputs)
    return {
        "receipts": {k: digest(v) for k, v in receipts.items()},
        "outcomes": results,
        "outputs": outputs,
        "scans": scans,
        "report": report,
        "hard": {m: hard_failures(report, m) for m in outputs},
    }


def finish(root: Path, answers: Path) -> Record:
    """Evaluate once per assignment. Rejections never acquire a substitute text."""
    frozen, targets, jobs = _inputs(root)
    received, pending = _collect(root, answers, digest(targets), jobs, None)
    if pending:
        return _pending(root, pending)
    (root / "scans").mkdir(mode=0o700, exist_ok=True)
    evaluated = {
        k: _evaluate(root, frozen, row, received) for k, row in targets["rows"].items()
    }
    saved = persist(root, "results", {"parent": digest(targets), "rows": evaluated})
    return {"results": digest(saved), "remaining": 0, "assignments": len(evaluated)}


def evidence(root: Path) -> tuple[Record, Record, Record]:
    """Reconstruct each captured text, including every constrained sentence edit."""
    frozen, targets, jobs = _inputs(root)
    saved = stage(root, "results", targets)
    receipts = {k: stage(root, "receipts/" + k, targets) for k in jobs}
    for key, row in targets["rows"].items():
        expected = _evaluate(root, frozen, row, receipts)
        require(saved["rows"][key] == expected, "candidate replay failed")
    return frozen, targets, saved


def versions(row: Record, results: Record, policy: str) -> Record:
    """Derive G without a worker request, preserving P failures on eligible cases."""
    outputs = results["outputs"]
    return {
        "D": outputs["D"],
        "P": outputs["P"],
        "G": outputs["P" if row["plans"][policy]["target"] else "D"],
        **{m: outputs[policy + "/" + m] for m in "WL"},
    }
