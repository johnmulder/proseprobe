"""Collect original drafts, seal independent target decisions and queue matched edits."""

import random
from collections import defaultdict
from pathlib import Path

from benchmarks.local_editing import (
    Record,
    brief_text,
    cases,
    digest,
    read,
    request,
    require,
)

from ..selective.batch import _jobs, _pending
from ..selective.patch import request as targeted
from ..study import _collect, persist, stage
from ..trial import _export
from .design import code, full, manifest
from .targets import claim, modifiers, options

POLICY = {"L": "claim", "W": "claim", "M": "modifiers"}


def _cases(frozen: Record, receipts: Record) -> Record:
    result = {}
    for original in cases(frozen["spec"]):
        model = frozen["spec"]["models"][original["model"]]
        record = receipts[digest(request(original, model))]
        brief = {
            k: original[k]
            for k in (
                "model",
                "seed",
                "brief",
                "purpose",
                "audience",
                "facts",
                "protected",
            )
        }
        brief.update(id=original["brief_id"], case_id=original["id"])
        result[original["id"]] = {
            **frozen["metadata"][original["brief_id"]],
            **{
                k: original[k]
                for k in (
                    "id",
                    "brief_id",
                    "group",
                    "genre",
                    "profile",
                    "model",
                    "seed",
                )
            },
            "brief": brief,
            "D": record["text"],
            "receipt": digest(record),
        }
    return result


def _packets(rows: Record) -> Record:
    slots: Record = {}
    counts: dict[str, int] = defaultdict(int)
    for key, row in rows.items():
        group = row["group"]
        reviewer = f"s{counts[group]:02d}"
        counts[group] += 1
        label = digest([reviewer, key])[:16]
        slots.setdefault(reviewer, {})[label] = key
    return slots


def _packet(rows: Record, labels: Record) -> Record:
    data = {
        label: {
            "brief": brief_text(rows[key]["brief"]),
            "draft": rows[key]["D"],
            "sentences": options(rows[key]),
        }
        for label, key in labels.items()
    }
    return {"assignment": digest([labels, data]), "cases": data}


def _intake(frozen: Record, receipts: Record) -> Record:
    rows = _cases(frozen, receipts)
    return {
        "parent": digest(frozen),
        "rows": rows,
        "slots": _packets(rows),
        "code": code("batch", "targets"),
    }


def select(root: Path, answers: Path) -> Record:
    """Show only D, visible source material and verified editable sentences."""
    frozen = manifest(root)
    received, missing = _collect(
        root, answers, digest(frozen), read(root / "draft-requests.json"), None
    )
    if missing:
        return _pending(root, missing)
    intake = persist(root, "intake", _intake(frozen, received))
    for name, labels in intake["slots"].items():
        _export(root / f"select-{name}.json", _packet(intake["rows"], labels))
    return {"remaining": 0, "intake": digest(intake), "selectors": len(intake["slots"])}


def _load(root: Path, frozen: Record) -> Record:
    first = {
        key: stage(root, "receipts/" + key, frozen)
        for key in read(root / "draft-requests.json")
    }
    data = stage(root, "intake", frozen)
    require(data == _intake(frozen, first), "draft or selector changed")
    return data


def _choices(root: Path, folder: Path, intake: Record) -> Record:
    decisions = {}
    for name, labels in intake["slots"].items():
        packet = _packet(intake["rows"], labels)
        answer = read(folder / f"{name}.json")
        require(
            packet == read(root / f"select-{name}.json")
            and answer["assignment"] == packet["assignment"]
            and answer["cases"].keys() == labels.keys(),
            "incomplete or stale assignment",
        )
        for label, key in labels.items():
            decisions[key] = answer["cases"][label]
    return decisions


def _schedule(
    frozen: Record, intake: Record, decisions: Record
) -> tuple[Record, Record]:
    rows = {}
    jobs: Record = {}
    selected = set(frozen["selection"].values())
    blocks: list[list[str]] = [[], []]
    for key, case in intake["rows"].items():
        model = frozen["spec"]["models"][case["model"]]
        plans = {"claim": claim(case, decisions[key])}
        if "M" in frozen["methods"]:
            plans["modifiers"] = modifiers(case)
        calls = {}
        if case["D"] is not None:
            for method in frozen["methods"]:
                if method in "PTF":
                    job = full(case, model, method)
                elif method in POLICY and (target := plans[POLICY[method]]["target"]):
                    job = targeted(case, model, target, "W" if method == "W" else "L")
                else:
                    continue
                idx = digest(job)
                if idx not in jobs:
                    blocks[0 if key in selected else 1].append(idx)
                jobs[idx] = job
                calls[method] = idx
        rows[key] = {"case": case, "plans": plans, "requests": calls}
    rng = random.Random(681)  # noqa: S311 - reproducible order within preassigned blocks
    for block in blocks:
        rng.shuffle(block)
    jobs = {k: jobs[k] for block in blocks for k in block}
    return {
        "parent": digest(intake),
        "rows": rows,
        "decisions": decisions,
        "jobs": digest(list(jobs.items())),
    }, jobs


def prepare(root: Path, folder: Path) -> Record:
    """Lock choices before any edits. Randomize within the two prespecified blocks."""
    frozen = manifest(root)
    intake = _load(root, frozen)
    targets, jobs = _schedule(frozen, intake, _choices(root, folder, intake))
    saved = persist(root, "targets", targets)
    _jobs(root, "edit-requests", jobs)
    return {
        "targets": digest(saved),
        "requests": len(jobs),
        "eligible": {
            p: sum(
                row["plans"][p]["target"] is not None for row in saved["rows"].values()
            )
            for p in next(iter(saved["rows"].values()))["plans"]
        },
    }


def inputs(root: Path) -> tuple[Record, Record, Record]:
    """Rebuild and verify every draft, decision and edit request before import."""
    frozen = manifest(root)
    intake = _load(root, frozen)
    saved = stage(root, "targets", intake)
    targets, jobs = _schedule(frozen, intake, saved["decisions"])
    require(
        targets == saved
        and list(jobs.items()) == list(read(root / "edit-requests.json").items()),
        "edit request drift",
    )
    return frozen, saved, jobs
