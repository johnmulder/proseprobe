"""Freeze the source and collect immutable draft and prompt-only responses."""

import platform
import random
import re
import sys
from pathlib import Path

from benchmarks.local_editing import (
    DRAFT,
    EDIT,
    Record,
    brief_text,
    cases,
    digest,
    drafts,
    lock,
    read,
    request,
    require,
    response,
    unlock,
    write,
)
from benchmarks.local_scans import build, scan, verify_build

from . import archive, fidelity
from .archive import ROOT, raw


def identity() -> str:
    """Keep this experiment outside the shipping scanner and evaluator digest."""
    package = Path(__file__).resolve().parent
    return digest(
        {p.name: raw(p.read_bytes()) for p in package.glob("*.py")}
        | {"../__init__.py": raw((package.parent / "__init__.py").read_bytes())}
    )


def persist(root: Path, name: str, data: Record) -> Record:
    """Allow exact replay, never replace an existing stage."""
    if not (root / f"{name}.json").exists():
        lock(root, name, data)
    saved = unlock(root, name)
    require(digest(saved) == digest(data), f"stale {name}")
    return saved


def stage(root: Path, name: str, previous: Record) -> Record:
    """Check the parent link before using any saved decisions."""
    record = unlock(root, name)
    require(record["parent"] == digest(previous), f"wrong parent for {name}")
    return record


def _selection(recipe: Record, design: list[Record]) -> Record:
    by_key = {(c["brief_id"], c["model"], c["seed"]): c for c in design}
    selected = {}
    groups = set()
    for item in recipe["selection"]:
        case = by_key[(item["brief"], item["model"], item["seed"])]
        require(case["group"] not in groups, "repeated reviewer exposure")
        groups.add(case["group"])
        selected[case["id"]] = case
    require(selected, "empty selection")
    # Randomize each model's blocks of three. An editor sees each source only once.
    rng = random.Random(recipe["review_seed"])  # noqa: S311 - reproducible rotation
    assignments = {}
    for model in sorted({c["model"] for c in selected.values()}):
        block = [k for k, c in selected.items() if c["model"] == model]
        rng.shuffle(block)
        arms = list("AFS")
        for i, key in enumerate(block):
            if i % 3 == 0:
                rng.shuffle(arms)
            assignments[key] = {f"editor{n + 1}": arms[(i + n) % 3] for n in range(3)}
    return assignments


def freeze(
    recipe_path: Path,
    root: Path,
    *,
    evidence: Path | None = None,
    worker: Path | None = None,
) -> Record:
    """Lock an audited brief set and its input-only selection before importing edits."""
    recipe = read(recipe_path)
    require(
        recipe["version"] == 1 and recipe["baseline"] is None,
        "unknown recipe or baseline",
    )
    require(
        recipe["archive"] in (None, "step9")
        and bool(evidence) == (recipe["archive"] == "step9"),
        "step 9 requires its private archive",
    )
    require(
        re.fullmatch(r"[0-9a-f]{64}", recipe["worker_sha256"])
        and type(recipe["review_seed"]) is int,
        "invalid worker or seed",
    )
    files = {
        k: (recipe_path.parent / recipe[k]).resolve()
        for k in ("protocol", "source", "requirements")
    }
    files["recipe"] = recipe_path.resolve()
    if evidence:
        files["worker"] = evidence.resolve() / "infer.py"
    else:
        require(worker is not None, "supply the offline worker")
        assert worker is not None
        files["worker"] = worker.resolve()
    inputs = {str(p): raw(p.read_bytes()) for p in files.values()}
    require(inputs[str(files["worker"])] == recipe["worker_sha256"], "worker mismatch")
    spec = read(files["source"])
    contracts = read(files["requirements"])
    design = cases(spec)
    require(not any("draft" in c for c in design), "use generated development drafts")
    require(
        set(contracts) == {b["id"] for b in spec["briefs"]}, "requirements coverage"
    )
    root.mkdir(mode=0o700, parents=True, exist_ok=False)
    pending = {}
    for b in spec["briefs"]:
        contract = contracts[b["id"]]
        if (
            isinstance(contract.get("clarification"), str)
            and contract["clarification"].strip()
        ):
            pending[b["id"]] = contract["clarification"]
        else:
            fidelity.validate_contract(b, contract)
    intake = persist(root, "intake", {"inputs": inputs, "pending": pending})
    require(not pending, "clarify the logged conflicts and freeze a new run")
    scanner = build(ROOT, {c["profile"] for c in design})
    historical = archive.verify(evidence, spec, scanner) if evidence else None
    jobs = drafts(spec)
    frozen = {
        "version": 1,
        "parent": digest(intake),
        "recipe": recipe,
        "spec": spec,
        "contracts": contracts,
        "history": historical,
        "briefs": {b["id"]: raw(brief_text(b).encode()) for b in spec["briefs"]},
        "source_bytes": {b["id"]: raw(b["brief"].encode()) for b in spec["briefs"]},
        "command": sys.argv,
        "machine": platform.uname()._asdict(),
        "experiment": identity(),
        "scanner": scanner,
        "policy": {
            "draft": DRAFT,
            "edit": EDIT,
            "notes": False,
            "temperatures": [0.7, 0],
            "repair_limit": 1,
            "baseline": None,
            "primary": "F-A",
            "secondary": "S-A",
        },
        "assignments": _selection(recipe, design),
        "jobs": digest(jobs),
    }
    persist(root, "manifest", frozen)
    write(root / "draft-requests.json", jobs)
    (root / "receipts").mkdir(mode=0o700)
    return {
        "manifest": digest(frozen),
        "requests": len(jobs),
        "selected": len(frozen["assignments"]),
    }


def manifest(root: Path) -> Record:
    """Reject input, experiment, policy, prompt or scanner drift on resume."""
    intake = unlock(root, "intake")
    frozen = stage(root, "manifest", intake)
    require(
        not intake["pending"]
        and all(raw(Path(p).read_bytes()) == v for p, v in intake["inputs"].items()),
        "input changed",
    )
    require(
        frozen["version"] == 1 and frozen["experiment"] == identity(),
        "experiment changed",
    )
    require(
        frozen["jobs"]
        == digest(read(root / "draft-requests.json"))
        == digest(drafts(frozen["spec"]))
        and frozen["policy"]["draft"] == DRAFT
        and frozen["policy"]["edit"] == EDIT,
        "request drift",
    )
    require(Path(frozen["scanner"]["root"]) == ROOT, "different checkout")
    verify_build(frozen["scanner"])
    return frozen


def _collect(
    root: Path, answers: Path, parent: str, jobs: Record, history: Record | None
) -> tuple[Record, Record]:
    receipts: Record = {}
    pending: Record = {}
    for key, job in jobs.items():
        target = answers / f"{key}.json"
        slot = f"receipts/{key}"
        saved = root / f"{slot}.json"
        if target.is_file():
            original = raw(target.read_bytes())
            if history:
                require(
                    history["receipts"][key] == original, "changed historical receipt"
                )
            answer, text = response(job, answers)
            require(raw(target.read_bytes()) == original, "unstable response")
            persist(
                root,
                slot,
                {
                    "parent": parent,
                    "request": key,
                    "raw_sha256": original,
                    "response": answer,
                    "text": text,
                    "text_sha256": raw(text.encode()) if text is not None else None,
                },
            )
        if saved.exists():
            item = unlock(root, slot)
            require(item["parent"] == parent and item["request"] == key, "stale answer")
            receipts[key] = item
        else:
            pending[key] = job
    return receipts, pending


def collect(root: Path, answers: Path) -> Record:
    """Accept partial batches. Emit just the outstanding jobs for each stage."""
    frozen = manifest(root)
    spec = frozen["spec"]
    rows: Record = {}
    parent = frozen
    jobs = read(root / "draft-requests.json")
    for method, name in (("D", "drafts"), ("P", "edits")):
        received, pending = _collect(
            root, answers, digest(parent), jobs, frozen["history"]
        )
        if pending:
            require(
                not frozen["history"],
                "historical receipt missing, use baseline for public totals",
            )
            queue = f"pending-{method}-{digest(pending)}.json"
            if not (root / queue).exists():
                write(root / queue, pending)
            require(read(root / queue) == pending, "changed queue")
            return {"stage": name, "remaining": len(pending), "queue": queue}
        next_jobs: Record = {}
        for case in cases(spec):
            model = spec["models"][case["model"]]
            row = rows.setdefault(case["id"], {})
            if method == "P" and row["D"] is None:
                row["P"] = None
                continue
            job = request(case, model, row.get("D"))
            item = received[digest(job)]
            row[method] = item["text"]
            row[method + "_receipt"] = digest(item)
            if method == "D" and item["text"] is not None:
                edit = request(case, model, item["text"])
                next_jobs[digest(edit)] = edit
        parent = persist(
            root,
            name,
            {"parent": digest(parent), "rows": rows, "next_jobs": digest(next_jobs)},
        )
        if method == "D":
            jobs = next_jobs
            if not (root / "edit-requests.json").exists():
                write(root / "edit-requests.json", jobs)
            require(read(root / "edit-requests.json") == jobs, "changed edit requests")
    return {
        "assigned": len(rows),
        "pairs": sum(r["P"] is not None for r in rows.values()),
        "remaining": 0,
        "edits": digest(parent),
    }


def imported(root: Path, frozen: Record) -> Record:
    """Verify all saved raw receipt links without requiring the worker inbox."""
    drafts_stage = stage(root, "drafts", frozen)
    edits = stage(root, "edits", drafts_stage)
    jobs = read(root / "edit-requests.json")
    require(digest(jobs) == drafts_stage["next_jobs"], "edit requests changed")
    for case in cases(frozen["spec"]):
        model = frozen["spec"]["models"][case["model"]]
        row = edits["rows"][case["id"]]
        for method, parent in (("D", frozen), ("P", drafts_stage)):
            if method == "P" and row["D"] is None:
                require(row["P"] is None, "edit without draft")
                continue
            key = digest(request(case, model, None if method == "D" else row["D"]))
            item = stage(root, "receipts/" + key, parent)
            require(
                row[method] == item["text"]
                and digest(item) == row[method + "_receipt"]
                and item["request"] == key,
                "stale receipt",
            )
            if frozen["history"]:
                require(
                    item["raw_sha256"] == frozen["history"]["receipts"][key],
                    "archive drift",
                )
    return edits


def review_case(frozen: Record, edits: Record, case: Record) -> Record:
    """Keep questions, answers, model provenance and judgments out of the brief."""
    key = case["id"]
    row = edits["rows"][key]
    brief = {k: case[k] for k in ("audience", "brief", "purpose", "facts", "protected")}
    contract = frozen["contracts"][case["brief_id"]]
    return {
        "id": key,
        "model": case["model"],
        "profile": case["profile"],
        "brief": {**brief, "id": case["brief_id"], "case_id": key},
        "contract": contract,
        "seconds": 600 if contract.get("words", {}).get("max", 0) > 100 else 300,
        "D": row["D"],
        "P": row["P"],
    }


def compare(root: Path) -> Record:
    """Scan only locked edits. Record discrepancies before reviewers choose."""
    frozen = manifest(root)
    edits = imported(root, frozen)
    results: Record = {}
    for case in cases(frozen["spec"]):
        c = review_case(frozen, edits, case)
        outputs = {k: c[k] for k in "DP"}
        report = fidelity.compare(c["brief"], c["contract"], outputs)
        name = "scan-" + c["id"]
        if c["P"] is None:
            scanned = None
        else:
            if not (root / (name + ".json")).exists():
                persist(
                    root,
                    name,
                    {
                        "parent": digest(edits),
                        "scan": scan(frozen["scanner"], c["profile"], c["P"]),
                    },
                )
            scanned = stage(root, name, edits)["scan"]
            require(
                scanned["source_sha256"] == raw(c["P"].encode())
                and scanned["policy"] == c["profile"],
                "scan mismatch",
            )
        results[c["id"]] = {"report": report, "scan": scanned}
    saved = persist(root, "comparisons", {"parent": digest(edits), "results": results})
    return {"compared": len(results), "comparisons": digest(saved)}
