"""Reconstruct the passages and route each distinct text to two blind readers."""

from pathlib import Path

from benchmarks.local_editing import Record, digest, require

from ..fidelity import compare, hard_failures
from ..selective.batch import _pending, _scan
from ..selective.readings import anonymous
from ..study import _collect, persist, stage
from ..trial import _lock_ranks, _release
from .batch import POLICY, inputs
from .design import code
from .targets import apply


def _evaluate(root: Path, frozen: Record, row: Record, received: Record) -> Record:
    case = row["case"]
    reports = {}
    outputs = {"D": case["D"]}
    receipts = {m: received[idx] for m, idx in row["requests"].items()}
    for m in frozen["methods"]:
        if m in "DG":
            continue
        if m not in receipts:
            require(
                case["D"] is None
                or (m in POLICY and not row["plans"][POLICY[m]]["target"]),
                "unexpected missing job",
            )
            outputs[m] = case["D"]
            reports[m] = {"status": "no-draft" if case["D"] is None else "skipped"}
        elif receipts[m]["text"] is None:
            outputs[m] = None
            reports[m] = {
                "status": "failure",
                "reason": receipts[m]["response"]["attempts"][-1]["status"],
            }
        elif m in POLICY:
            target = row["plans"][POLICY[m]]["target"]
            result = apply(case, target, "W" if m == "W" else "L", receipts[m]["text"])
            outputs[m] = result.pop("text")
            del result["report"]
            reports[m] = result
        else:
            outputs[m] = receipts[m]["text"]
            reports[m] = {"status": "rewrite"}
    outputs["G"] = outputs["P" if row["plans"]["claim"]["target"] else "D"]
    scans = {
        m: _scan(root, frozen["scanner"], case["profile"], text)
        for m, text in outputs.items()
        if text is not None
    }
    checked = compare(case["brief"], case["contract"], outputs)
    return {
        "outputs": outputs,
        "scans": scans,
        "report": checked,
        "attempts": reports,
        "receipts": {k: digest(v) for k, v in receipts.items()},
        "hard": {m: hard_failures(checked, m) for m in outputs},
    }


def _result(root: Path, frozen: Record, targets: Record, received: Record) -> Record:
    return {
        "parent": digest(targets),
        "code": code("batch", "targets", "evaluate"),
        "rows": {
            key: _evaluate(root, frozen, row, received)
            for key, row in targets["rows"].items()
        },
    }


def finish(root: Path, answers: Path) -> Record:
    """Keep failed responses as failures even if the original is available."""
    frozen, targets, jobs = inputs(root)
    received, missing = _collect(root, answers, digest(targets), jobs, None)
    if missing:
        return _pending(root, missing)
    (root / "scans").mkdir(mode=0o700, exist_ok=True)
    saved = persist(root, "results", _result(root, frozen, targets, received))
    return {"results": digest(saved), "remaining": 0, "assignments": len(saved["rows"])}


def evidence(root: Path) -> tuple[Record, Record, Record]:
    """Verify every receipt and candidate before revealing packets or scoring."""
    frozen, targets, jobs = inputs(root)
    received = {idx: stage(root, "receipts/" + idx, targets) for idx in jobs}
    saved = stage(root, "results", targets)
    require(_result(root, frozen, targets, received) == saved, "changed evidence")
    return frozen, targets, saved


def blind(targets: Record, results: Record) -> tuple[Record, Record]:
    """Present whole passages in opposite orders and never repeat a source."""
    selected = {k: r["case"] for k, r in targets["rows"].items()}
    return selected, {
        "parent": digest(results),
        "readers": anonymous(selected, results),
    }


def review(root: Path, rankings: Path | None = None) -> Record:
    """Seal both rankings before releasing the facts."""
    _, targets, results = evidence(root)
    selected, mapping = blind(targets, results)
    persist(root, "blind", mapping)
    if rankings is not None:
        _lock_ranks(root, rankings, selected, mapping)
    readers = _release(root, selected, mapping, facts=rankings is not None)
    return {
        "blind": digest(mapping),
        "readers": len(readers),
        "assignments": sum(len(cases) for cases in mapping["readers"].values()),
    }
