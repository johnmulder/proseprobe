"""Give each reader a single exposure per source, then release the source facts."""

import random
from collections import defaultdict
from pathlib import Path

from benchmarks.local_editing import Record, digest, require

from ..analysis import Outcomes, _adjudicate
from ..study import persist, stage
from ..trial import _lock_ranks, _release
from .batch import evidence
from .design import code


def anonymous(selected: Record, results: Record) -> Record:
    """Use opposite orders for each pair of readers and share labels for duplicates."""
    rng = random.Random(681)  # noqa: S311 - reproducible presentation
    by_group: dict[str, list[str]] = defaultdict(list)
    readers: Record = {}
    for key, case in selected.items():
        by_group[case["group"]].append(key)
    for keys in by_group.values():
        rng.shuffle(keys)
        for slot, key in enumerate(keys):
            texts = results["rows"][key]["outputs"]
            distinct = list(dict.fromkeys(t for t in texts.values() if t is not None))
            if not distinct:
                continue
            rng.shuffle(distinct)
            for offset in (0, 1):
                reader = f"r{slot * 2 + offset:02d}"
                label = digest([reader, key, 681])[:12]
                readers.setdefault(reader, {})[label] = {
                    "id": key,
                    "texts": {str(i): v for i, v in enumerate(distinct, 1)},
                }
                distinct.reverse()
    return readers


def packets(root: Path, rankings: Path | None = None) -> Record:
    """Export only whole passages. Lock both preference readings before fact checks."""
    _, targets, results = evidence(root)
    selected = {k: row["case"] for k, row in targets["rows"].items()}
    mapping = persist(
        root,
        "blind",
        {
            "parent": digest(results),
            "code": code("readings"),
            "readers": anonymous(selected, results),
        },
    )
    if rankings is not None:
        _lock_ranks(root, rankings, selected, mapping)
    assignments = _release(root, selected, mapping, facts=rankings is not None)
    return {
        "assignments": len(assignments),
        "cases": sum(map(len, mapping["readers"].values())),
        "blind": digest(mapping),
    }


def judgments(
    root: Path, targets: Record, results: Record, folder: Path, rulings: Path | None
) -> tuple[Outcomes, dict[tuple[str, str], list[int]], Record]:
    """Keep preferences independent of source verdicts and disputed-case rulings."""
    mapping = stage(root, "blind", results)
    selected = {k: row["case"] for k, row in targets["rows"].items()}
    require(
        mapping["code"] == code("readings")
        and mapping["readers"] == anonymous(selected, results),
        "blind assignment changed",
    )
    locked = stage(root, "rankings", mapping)
    outcomes, receipt = _adjudicate(root, selected, mapping, locked, folder, rulings)
    ranks: dict[tuple[str, str], list[int]] = defaultdict(list)
    for reader, rows in mapping["readers"].items():
        for label, item in rows.items():
            vote = locked["votes"][reader][label]
            for i, tie in enumerate(vote["order"]):
                for n in tie:
                    ranks[item["id"], item["texts"][n]].append(i)
    return outcomes, ranks, {"rankings": digest(locked), **receipt}
