"""Prepare fresh generated drafts and separate paired, authored challenge runs."""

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
    require,
    unlock,
    write,
)
from benchmarks.local_scans import build, verify_build

from ..archive import ROOT, raw
from ..study import identity, persist
from .selection import validate_anchors

HERE = Path(__file__).resolve().parent


def code(*modules: str) -> str:
    """Bind the original harness and only the modules used by this stage."""
    return digest(
        {
            "base": identity(),
            **{
                m: raw((HERE / f"{m}.py").read_bytes())
                for m in ("__init__", "design", *modules)
            },
        }
    )


def design(
    recipe: Record, models: Record, briefs: list[Record], sample: str
) -> tuple[Record, Record]:
    """Separate model-visible requirements from host annotations before expansion."""
    require(sample in ("generated", "authored"), "unknown sample")
    require(
        recipe["version"] == 1
        and recipe["baseline"] is None
        and recipe["primary"] == "L-P",
        "unsupported design",
    )
    policies = recipe["policies"]
    require(
        policies
        and set(policies) <= {"source", "economy", "modifiers"}
        and len(set(policies)) == len(policies),
        "unknown or repeated policy",
    )
    sources = []
    metadata: Record = {}
    for item in briefs:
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
        contract = item["contract"]
        require(source["split"] == "development", "development only")
        anchors = item["anchors"]
        repetition = item.get("repetition", [])
        validate_anchors(source, contract, anchors, repetition)
        for kind in (
            ["generated"] if sample == "generated" else ["challenge", "control"]
        ):
            row = source.copy()
            if sample == "authored":
                row.update(id=source["id"] + "-" + kind, draft=item[kind])
            sources.append(row)
            metadata[row["id"]] = {
                "brief_id": source["id"],
                "contract": contract,
                "anchors": anchors,
                "repetition": repetition,
                "kind": kind,
                "brief_sha256": raw(brief_text(source).encode()),
            }
    spec = {
        "version": 1,
        "study": recipe["study"] + "-" + sample,
        "seeds": recipe["seeds"] if sample == "generated" else recipe["seeds"][:1],
        "models": models,
        "briefs": sources,
    }
    cases(spec)
    return spec, metadata


def freeze(recipe_path: Path, root: Path, worker: Path, sample: str) -> Record:
    """Record the design, source, model and worker identities before any calls."""
    recipe = read(recipe_path)
    files = {
        key: (recipe_path.parent / recipe[key]).resolve()
        for key in ("source", "protocol", "models")
    }
    files.update(recipe=recipe_path.resolve(), worker=worker.resolve())
    inputs = {str(p): raw(p.read_bytes()) for p in files.values()}
    require(
        inputs[str(files["worker"])] == recipe["worker_sha256"], "unexpected worker"
    )
    spec, info = design(
        recipe, read(files["models"])["models"], read(files["source"]), sample
    )
    scanner = build(ROOT, {c["profile"] for c in cases(spec)})
    requests = drafts(spec)
    root.mkdir(mode=0o700, parents=True)
    (root / "receipts").mkdir(mode=0o700)
    frozen = persist(
        root,
        "manifest",
        {
            "inputs": inputs,
            "sample": sample,
            "recipe": recipe,
            "spec": spec,
            "metadata": info,
            "scanner": scanner,
            "draft": DRAFT,
            "edit": EDIT,
            "code": code("batch", "selection", "patch"),
            "drafts": digest(requests),
            "command": sys.argv,
            "machine": platform.uname()._asdict(),
        },
    )
    write(root / "draft-requests.json", requests)
    return {
        "manifest": digest(frozen),
        "assignments": len(cases(spec)),
        "requests": len(requests),
    }


def manifest(root: Path) -> Record:
    """Check request and input provenance before advancing a run."""
    frozen = unlock(root, "manifest")
    require(
        code("batch", "selection", "patch") == frozen["code"]
        and all(
            raw(Path(p).read_bytes()) == sha for p, sha in frozen["inputs"].items()
        ),
        "changed study inputs",
    )
    require(
        frozen["draft"] == DRAFT
        and frozen["edit"] == EDIT
        and digest(read(root / "draft-requests.json"))
        == frozen["drafts"]
        == digest(drafts(frozen["spec"])),
        "changed prompts",
    )
    require(Path(frozen["scanner"]["root"]) == ROOT, "changed checkout")
    verify_build(frozen["scanner"])
    return frozen
