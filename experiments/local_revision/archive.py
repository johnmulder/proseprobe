"""Validate the frozen step 9 development evidence and reproduce its public totals."""

import csv
import hashlib
from importlib import import_module
from pathlib import Path

from benchmarks.local_editing import (
    Record,
    _inputs,
    digest,
    read,
    request,
    require,
    response,
    unlock,
)

ROOT = Path(__file__).resolve().parents[2]
REVIEWS = ROOT / "quality/reviews"
DECISION = REVIEWS / "2026-12-15-decision"
TABLE = REVIEWS / "2026-12-15-reevaluation/cases.csv"


def raw(data: bytes) -> str:
    """Hash exact file or passage bytes independently of JSON serialization."""
    return hashlib.sha256(data).hexdigest()


def baseline() -> Record:
    """Calculate the earlier word and spelling substitution without private text."""
    with TABLE.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    require(len({(r["brief"], r["model"]) for r in rows}) == len(rows), "duplicate row")
    complete = [r for r in rows if r["P_words"]]
    require(
        all(bool(r["P_words"]) == bool(r["C_words"]) for r in rows), "unpaired failure"
    )
    revert = [
        r
        for r in complete
        if int(r["P_literal_missing"])
        or not int(r["minimum"]) <= int(r["P_words"]) <= int(r["maximum"])
    ]
    errors = sum(int(r["P_material_error"]) for r in complete)
    harm = sum(r["P_material_error"] < r["D_material_error"] for r in revert)
    fixed = sum(r["P_material_error"] > r["D_material_error"] for r in revert)
    return {
        "assigned": len(rows),
        "pairs": len(complete),
        "shared_failures": len(rows) - len(complete),
        "P_errors": errors,
        "would_revert": len(revert),
        "restored_errors": harm,
        "fixed_errors": fixed,
        "after_reversion": errors + harm - fixed,
        "errors_despite_passing": sum(
            int(r["P_material_error"]) for r in complete if r not in revert
        ),
        "table_sha256": raw(TABLE.read_bytes()),
    }


def verify(root: Path, spec: Record, scanner: Record) -> Record:
    """Bind each historical D/P receipt to the exact request, passage and judgment."""
    expected = read(DECISION / "freeze.json")
    results = read(DECISION / "results.json")
    require(
        raw((root / "infer.py").read_bytes()) == expected["worker_sha256"],
        "worker changed",
    )
    require(
        raw((DECISION / "protocol.md").read_bytes()) == expected["protocol_sha256"],
        "step 9 protocol changed",
    )
    require(
        scanner["identity"]["source_sha256"] == expected["identities"]["C"]
        and scanner["baseline"] == expected["baseline"]
        and {p: digest(v) for p, v in scanner["policies"].items()}
        == {p: v["effective"] for p, v in expected["policies"].items()},
        "shipping policy drift",
    )
    pilot = root / "pilot"
    frozen, stage, jobs = _inputs(pilot)
    edits = unlock(pilot, "edits")
    require(
        spec == frozen["spec"]
        and digest(frozen) == expected["inputs"][spec["study"]]["manifest"]
        and digest(jobs) == results["pilot"]["edit_requests"]
        and digest(stage) == edits["drafts"]
        and digest(edits) == results["pilot"]["evidence"],
        "different step 9 study",
    )
    replay = import_module("quality.reviews.2026-12-15-decision.report")
    rulings = read(DECISION / "adjudication.json")
    require(
        all(
            replay.summarize(root / k, rulings[k], expected) == results[k]
            for k in ("pilot", "challenges")
        ),
        "step 9 results changed",
    )
    receipts = {}
    for row, case in zip(stage["rows"], edits["cases"], strict=True):
        model = spec["models"][case["model"]]
        require(
            case["id"] == row["case"]["id"] and row["original"] == case["outputs"]["D"],
            "case changed",
        )
        for arm, draft in (("D", None), ("P", row["original"])):
            job = request(case, model, draft)
            key = digest(job)
            if arm == "P":
                require(
                    key == row["requests"]["P"] and jobs[key] == job,
                    "edit request changed",
                )
            record = row["generation"] if arm == "D" else edits["responses"][key]
            require(
                response(job, root / "answers") == (record, case["outputs"][arm]),
                "historical answer changed",
            )
            receipts[key] = raw((root / "answers" / f"{key}.json").read_bytes())
    return {
        "results": raw((DECISION / "results.json").read_bytes()),
        "evidence": digest(edits),
        "receipts": receipts,
        "baseline": baseline(),
    }
