"""Compare comprehension of a single L or P passage per source and reader."""

import random
from pathlib import Path

from benchmarks.local_editing import Record, digest, read, require

from ..study import persist, stage
from ..trial import _export
from .design import code


def _packet(parent: Record, owner: str, cases: Record) -> Record:
    return {
        "assignment": digest([parent, owner, cases]),
        "cases": dict(sorted(cases.items())),
    }


def _selected(frozen: Record, results: Record) -> Record:
    """Bind the same selected L and P texts in partial and complete runs."""
    selected = {}
    for key in frozen["selection"].values():
        require(key in results["rows"], "missing selected case")
        outputs = results["rows"][key]["outputs"]
        require({"L", "P"} <= outputs.keys(), "missing selected method")
        selected[key] = {m: outputs[m] for m in "LP"}
    return selected


def _allocate(frozen: Record, selected: Record) -> tuple[Record, Record]:
    """Balance L and P before considering missing texts or identical pairs."""
    selection = frozen["selection"]
    briefs = frozen["spec"]["briefs"]
    require(
        set(selection) == {b["id"] for b in briefs}
        and len(briefs)
        == len(selection)
        == len(set(selection.values()))
        == len({b["group"] for b in briefs}),
        "require one selected case per source",
    )
    parent = digest(selected)
    pairs: list[Record] = []
    readers: Record = {"a": {}, "b": {}}
    order = sorted(briefs, key=lambda b: b["id"])
    random.Random(681).shuffle(order)  # noqa: S311 - balanced assignment
    for i, brief in enumerate(order):
        key = selection[brief["id"]]
        outputs = selected[key]
        question = brief["questions"][0]
        pair: Record = {"question": question}
        for slot, method in zip("ab", "LP" if i % 2 == 0 else "PL", strict=True):
            text = outputs[method]
            require(
                text is None or (isinstance(text, str) and text.strip()),
                "invalid passage",
            )
            if text is None:
                pair[method] = None
                continue
            label = digest([parent, key, slot])[:16]
            readers[slot][label] = {"text": text, "question": question["question"]}
            pair[method] = label
        pair["same"] = outputs["L"] == outputs["P"] and outputs["L"] is not None
        pairs.append(pair)
    mapping = {
        "parent": parent,
        "frozen": digest(frozen),
        "code": code("comprehension"),
        "pairs": pairs,
    }
    return mapping, {
        slot: _packet(mapping, slot, items) for slot, items in readers.items()
    }


def prepare(root: Path, frozen: Record, results: Record) -> Record:
    """Send each reader one passage and the first question per available brief."""
    mapping, packets = _allocate(frozen, _selected(frozen, results))
    saved = persist(root, "comprehension", mapping)
    for slot, packet in packets.items():
        _export(root / f"read-{slot}.json", packet)
    return {
        "assignment": digest(saved),
        "assigned": len(saved["pairs"]),
        "passages": sum(len(p["cases"]) for p in packets.values()),
    }


def _submission(path: Path, packet: Record) -> Record:
    data = read(path)
    require(
        isinstance(data, dict)
        and data.get("assignment") == packet["assignment"]
        and isinstance(data.get("cases"), dict)
        and data["cases"].keys() == packet["cases"].keys(),
        "wrong or incomplete comprehension assignment",
    )
    cases: Record = data["cases"]
    return cases


def _readings(
    root: Path, frozen: Record, results: Record, answers: Path
) -> tuple[Record, Record, Record, Record]:
    selected = _selected(frozen, results)
    mapping, packets = _allocate(frozen, selected)
    require(
        mapping == stage(root, "comprehension", selected),
        "changed comprehension selection",
    )
    replies: Record = {}
    for slot, packet in packets.items():
        require(read(root / f"read-{slot}.json") == packet, "changed reader packet")
        responses = _submission(answers / f"{slot}.json", packet)
        require(
            all(
                a is None or (isinstance(a, str) and a.strip())
                for a in responses.values()
            ),
            "supply a nonempty answer or null",
        )
        replies.update(responses)
    locked = {"parent": digest(mapping), "responses": replies}
    nonce = digest(locked)
    tasks = {}
    labels = {}
    for pair in mapping["pairs"]:
        question = pair["question"]
        for method in "LP":
            key = pair[method]
            if key is None or replies[key] is None:
                continue
            label = digest([nonce, key])[:16]
            labels[key] = label
            tasks[label] = {
                "question": question["question"],
                "expected": question["answer"],
                "answer": replies[key],
            }
    return mapping, locked, _packet(locked, "grader", tasks), labels


def grade(root: Path, frozen: Record, results: Record, answers: Path) -> Record:
    """Seal both sets of answers before releasing an anonymous grading packet."""
    _, locked, packet, _ = _readings(root, frozen, results, answers)
    saved = persist(root, "comprehension-answers", locked)
    _export(root / "grader.json", packet)
    return {"readings": digest(saved), "questions": len(packet["cases"])}


def _counts(pairs: list[Record], labels: Record, marks: Record) -> Record:
    counts: Record = {}
    paired = [p for p in pairs if p["L"] in labels and p["P"] in labels]
    counts["paired"] = len(paired)
    for method in "LP":
        missing = sum(p[method] is None for p in pairs)
        available = [labels[p[method]] for p in pairs if p[method] in labels]
        counts[method] = {
            "assigned": len(pairs),
            "missing_output": missing,
            "missing_answer": len(pairs) - missing - len(available),
            "answered": len(available),
            "correct": sum(marks[key] for key in available),
            "paired_correct": sum(marks[labels[p[method]]] for p in paired),
        }
    return counts


def score(
    root: Path, frozen: Record, results: Record, answers: Path, grades: Path
) -> Record:
    """Return counts on every assignment and on the subset with two distinct texts."""
    mapping, locked, packet, labels = _readings(root, frozen, results, answers)
    require(
        stage(root, "comprehension-answers", mapping) == locked
        and read(root / "grader.json") == packet,
        "changed answers or grader packet",
    )
    marks = _submission(grades, packet)
    require(all(type(v) is bool for v in marks.values()), "require boolean grades")
    saved = persist(
        root, "comprehension-grades", {"parent": digest(locked), "marks": marks}
    )
    pairs = mapping["pairs"]
    identical = sum(p["same"] for p in pairs)
    different = [p for p in pairs if p["L"] and p["P"] and not p["same"]]
    return {
        "readings": digest(locked),
        "grades": digest(saved),
        "assigned": len(pairs),
        "different": len(different),
        "identical": identical,
        "incomplete": len(pairs) - len(different) - identical,
        "all": _counts(pairs, labels, marks),
        "different_pairs": _counts(different, labels, marks),
    }
