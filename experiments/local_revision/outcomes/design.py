"""Freeze development sources, comparison prompts and reader assignments."""

import platform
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
    read,
    request,
    require,
    unlock,
    write,
)
from benchmarks.local_scans import build, verify_build

from ..archive import ROOT, raw
from ..selective.design import code as base_code
from ..selective.selection import validate_anchors
from ..study import persist

LENGTH = (
    "Keep the finished passage within the brief's word range. "
    "Use the supplied details to reach the range without padding or repetition. "
    "Check the length silently before returning the text."
)
FIDELITY = (
    "Check each statement against the notes. Keep who does what, the conditions, "
    "quantities and degree of certainty. Restore any omitted details and remove "
    "claims the notes do not support."
)
ARMS = {"core": "DPTFGWLM", "stress": "DPGWL"}
CONTRASTS = ("L-P", "L-D", "L-W", "W-G", "G-P", "P-D")
EXTRA = ("T-P", "T-D", "F-P", "F-D", "M-P", "M-D")
HERE = Path(__file__).parent


def code(*modules: str) -> str:
    """Bind the unchanged earlier experiment and the modules needed here."""
    return digest(
        {
            "previous": base_code(
                "batch", "selection", "patch", "readings", "statistics", "report"
            ),
            **{
                m: raw((HERE / f"{m}.py").read_bytes())
                for m in ("__init__", "design", *modules)
            },
        }
    )


def full(case: Record, model: Record, method: str) -> Record:
    """Change one instruction at a time, leaving the common P request intact."""
    job = request(case["brief"], model, case["D"])
    if method != "P":
        note = {"T": LENGTH, "F": FIDELITY}[method]
        job["prompt"] = EDIT + " " + note + job["prompt"][len(EDIT) :]
    return job


def freeze(recipe_path: Path, root: Path, worker: Path) -> Record:
    """Lock the source, model identities and intended comparisons before drafting."""
    recipe = read(recipe_path)
    sample = recipe["sample"]
    require(
        recipe["version"] == 1
        and sample in ARMS
        and recipe["baseline"] is None
        and recipe["primary"] == "L-P"
        and recipe["seeds"] == ([681, 682, 683] if sample == "core" else [681]),
        "unsupported design",
    )
    paths = {
        k: (recipe_path.parent / recipe[k]).resolve()
        for k in ("source", "models", "protocol")
    }
    paths.update(worker=worker.resolve(), recipe=recipe_path.resolve())
    inputs = {str(p): raw(p.read_bytes()) for p in paths.values()}
    require(inputs[str(paths["worker"])] == recipe["worker_sha256"], "worker drift")
    models = read(paths["models"])["models"]
    if sample == "stress":
        for model in models.values():
            model["max_tokens"] = 1152
    items = read(paths["source"])
    sources = []
    meta = {}
    groups = set()
    for item in items:
        require(
            item["split"] == "development"
            and item["group"] not in groups
            and "draft" not in item,
            "need unique development sources",
        )
        groups.add(item["group"])
        contract = item["contract"]
        source = {
            k: item[k]
            for k in (
                "id",
                "group",
                "genre",
                "profile",
                "split",
                "origin",
                "audience",
                "purpose",
                "brief",
                "facts",
                "protected",
                "questions",
            )
        }
        validate_anchors(source, contract, item["anchors"], item.get("repetition", []))
        limits = contract["words"]
        require(
            (limits["min"], limits["max"])
            in ([(300, 500)] if sample == "stress" else [(50, 85), (150, 180)])
            and limits["required"]
            and f"{limits['min']}\u2013{limits['max']}" in source["brief"]
            and all(f["required"] for f in contract["facts"]),
            "undeclared length or optional fact",
        )
        sources.append(source)
        meta[item["id"]] = {
            "contract": contract,
            "repetition": item.get("repetition", []),
            "brief_sha256": raw(brief_text(source).encode()),
        }
    spec = {
        "version": 1,
        "study": recipe["study"],
        "seeds": recipe["seeds"],
        "models": models,
        "briefs": sources,
    }
    rows = cases(spec)
    selected = {}
    for item in recipe["selection"]:
        matches = [
            r
            for r in rows
            if (r["brief_id"], r["seed"], r["model"])
            == (item["brief"], item["seed"], item["model"])
        ]
        require(
            len(matches) == 1 and item["brief"] not in selected,
            "invalid comprehension selection",
        )
        selected[item["brief"]] = matches[0]["id"]
    require(selected.keys() == meta.keys(), "incomplete comprehension selection")
    scanner = build(ROOT, {c["profile"] for c in rows})
    jobs = drafts(spec)
    root.mkdir(mode=0o700, parents=True, exist_ok=False)
    (root / "receipts").mkdir(mode=0o700)
    frozen = persist(
        root,
        "manifest",
        {
            "recipe": recipe,
            "inputs": inputs,
            "sample": sample,
            "spec": spec,
            "metadata": meta,
            "selection": selected,
            "scanner": scanner,
            "drafts": digest(jobs),
            "code": code(),
            "instructions": [DRAFT, EDIT, LENGTH, FIDELITY],
            "methods": ARMS[sample],
            "contrasts": list(CONTRASTS + (EXTRA if sample == "core" else ())),
            "command": sys.argv,
            "machine": platform.uname()._asdict(),
        },
    )
    write(root / "draft-requests.json", jobs)
    return {"manifest": digest(frozen), "assignments": len(rows), "requests": len(jobs)}


def manifest(root: Path) -> Record:
    """Reject changes to the inputs or worker queue on resume."""
    data = unlock(root, "manifest")
    require(
        data["code"] == code()
        and all(raw(Path(p).read_bytes()) == h for p, h in data["inputs"].items()),
        "input or design drift",
    )
    require(
        data["instructions"] == [DRAFT, EDIT, LENGTH, FIDELITY]
        and data["drafts"]
        == digest(read(root / "draft-requests.json"))
        == digest(drafts(data["spec"])),
        "changed requests",
    )
    require(Path(data["scanner"]["root"]) == ROOT, "different checkout")
    verify_build(data["scanner"])
    return data
