"""Freeze the three-editor pilot on the prespecified core subset."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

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

from .. import study, trial
from . import design


def freeze(core: Path, inputs: Path, root: Path, worker: Path) -> Record:
    """Reuse all D and P requests, rotating the aids only on selected cases."""
    frozen = design.manifest(core)
    require(frozen["sample"] == "core", "review the core sample only")
    source = frozen["recipe"]
    protocols = [
        p for p in frozen["inputs"] if Path(p).name == Path(source["protocol"]).name
    ]
    require(len(protocols) == 1, "ambiguous core protocol")
    recipe = {
        "version": 1,
        "source": "source.json",
        "requirements": "requirements.json",
        "protocol": protocols[0],
        "worker_sha256": source["worker_sha256"],
        "archive": None,
        "baseline": None,
        "review_seed": 681,
        "selection": source["selection"],
        "core_manifest": digest(frozen),
    }
    contracts = {k: v["contract"] for k, v in frozen["metadata"].items()}
    inputs.mkdir(mode=0o700, parents=True, exist_ok=False)
    write(inputs / "source.json", frozen["spec"])
    write(inputs / "requirements.json", contracts)
    write(inputs / "study.json", recipe)
    receipt = study.freeze(inputs / "study.json", root, worker=worker)
    pilot = unlock(root, "manifest")
    require(
        pilot["jobs"] == frozen["drafts"]
        and pilot["spec"] == frozen["spec"]
        and set(pilot["assignments"]) == set(frozen["selection"].values()),
        "review pilot drift",
    )
    return {
        **receipt,
        "drafts": pilot["jobs"],
        "core_manifest": recipe["core_manifest"],
    }


def preview(root: Path, answers: Path) -> Record:
    """Lock selected edits and publish editor packets ahead of the full comparison."""
    frozen = study.manifest(root)
    drafts = study.stage(root, "drafts", frozen)
    queue = read(root / "edit-requests.json")
    require(digest(queue) == drafts["next_jobs"], "edit requests changed")
    spec = frozen["spec"]
    selected = [c for c in cases(spec) if c["id"] in frozen["assignments"]]
    jobs = {}
    keys = {}
    for case in selected:
        key = case["id"]
        model = spec["models"][case["model"]]
        row = drafts["rows"][key]
        job = digest(request(case, model))
        receipt = study.stage(root, "receipts/" + job, frozen)
        require(
            receipt["request"] == job
            and digest(receipt) == row["D_receipt"]
            and receipt["text"] == row["D"],
            "stale draft receipt",
        )
        if row["D"] is not None:
            edit = request(case, model, row["D"])
            idx = digest(edit)
            require(queue.get(idx) == edit, "missing selected request")
            keys[key] = idx
            jobs[idx] = edit
    received, pending = study._collect(
        root, answers, digest(drafts), jobs, frozen["history"]
    )
    if pending:
        return {"remaining": len(pending), "assignments": 0}
    packets = {}
    for case in selected:
        key = case["id"]
        text = received[keys[key]]["text"] if key in keys else None
        edits = {"rows": {key: {"D": drafts["rows"][key]["D"], "P": text}}}
        item = study.review_case(frozen, edits, case)
        item["scan"] = (
            scan(frozen["scanner"], case["profile"], text) if text is not None else None
        )
        packets[key] = item

    # Leave the definitive packets lock for the full comparisons stage. The
    # regular review command checks every file against its own rendering.
    with TemporaryDirectory(dir=root) as staging:
        temp = Path(staging)
        snapshot = trial._packets(temp, frozen, packets, received)
        count = 0
        for name, index in snapshot["editors"].items():
            source, dest = temp / name, root / name
            if not dest.exists():
                source.rename(dest)
            else:
                for path in source.iterdir():
                    require(
                        (dest / path.name).read_bytes() == path.read_bytes(),
                        "changed review packet",
                    )
            count += len(index["packets"])
    return {"remaining": 0, "assignments": count}


def main() -> None:
    """Prepare private inputs for the existing offline review commands."""
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("core", "inputs", "root"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--worker", type=Path, required=True)
    args = parser.parse_args()
    try:
        receipt = freeze(args.core, args.inputs, args.root, args.worker)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        parser.error(str(exc))
    print(json.dumps(receipt, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
