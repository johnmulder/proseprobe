"""Exercise the actor trial with findings from the two existing grammar rules."""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any

import pytest
from benchmarks.actor_questions import actor_questions

from proseprobe.core.reporter import format_results
from proseprobe.rules.grammar import (
    ImpersonalCorporatePassiveRule,
    UnclearActorRequirementRule,
)


def _trial(text: str, filename: str = "draft.md") -> list[dict[str, Any]]:
    issues = ImpersonalCorporatePassiveRule().check(text, filename)
    issues += UnclearActorRequirementRule().check(text, filename)
    output = format_results({Path(filename): issues}, "jsonl")
    findings = [json.loads(row) for row in output.splitlines()]
    before = deepcopy(findings)
    trials = actor_questions(text, findings, filename)
    assert findings == before
    for trial, finding in zip(trials, findings, strict=True):
        assert trial["source_rule"] == finding["rule_id"]
        assert trial["rule_id"] == "trial.actor"
        assert trial["suggestion"] is None
        assert trial["evidence"]
        assert trial["evidence"] in text
        assert trial["reason"]
        assert trial["action"]
        for key in ("line", "column", "end_line", "end_column"):
            assert trial[key] == finding[key]
    return trials


@pytest.mark.parametrize(
    ("text", "actor", "action"),
    [
        ("A decision was made by the board.", "the board", "decided"),
        ("After lunch, a decision was reached by Maya Lee.", "Maya Lee", "decided"),
        (
            "It has been decided by the board that the crew will close the pool.",
            "the board",
            "decided",
        ),
        ("- Changes will be made\n  by the city council.", "the city council", "made"),
        ("It must be ensured that the clerk checks each file.", "the clerk", "checks"),
        ("It must be ensured that the system saves receipts.", "the system", "saves"),
        ("It must be ensured that Maya will sign the form.", "Maya", "sign"),
        (
            "It must be ensured that the form is filed by the clerk.",
            "the clerk",
            "filed",
        ),
    ],
)
def test_named_actor_needs_no_question(text: str, actor: str, action: str) -> None:
    (row,) = _trial(text)
    assert row["actor"] == actor
    assert row["action"] == action
    assert row["message"] == ""


@pytest.mark.parametrize(
    "text",
    [
        "It has been decided that the crew will close the pool.",
        "It has been decided that the pool will be closed by the crew.",
        "A decision was made to use the design by Maya.",
        "A decision was made by Friday.",
        "A decision was made by noon.",
        "A decision was made by the deadline.",
        "A decision was made by May 6.",
        "A decision was made by 5 pm.",
    ],
)
def test_missing_decision_maker_is_not_inferred(text: str) -> None:
    (row,) = _trial(text)
    assert row["actor"] is None
    assert row["action"] == "decided"
    assert row["message"] == "If the brief says who decided, would naming them help?"


@pytest.mark.parametrize(
    ("text", "action", "modal"),
    [
        ("It must be ensured that the clerk is notified by noon.", "notified", "must"),
        ("It must be ensured that the form is filed by Friday.", "filed", "must"),
        (
            "Care should be taken to review the file by the deadline.",
            "review",
            "should",
        ),
        (
            "It must be ensured that the form is filed before Maya arrives.",
            "filed",
            "must",
        ),
        ("It must be ensured that the form is filed.", "filed", "must"),
    ],
)
def test_missing_executor(text: str, action: str, modal: str) -> None:
    (row,) = _trial(text)
    assert row["actor"] is None
    assert row["action"] == action
    assert f"{modal} act" in row["message"]


@pytest.mark.parametrize(
    "text",
    [
        "A decision was made by an unknown person.",
        "A decision was made, but the decision maker is unknown.",
        "Changes will be made by an unidentified contractor.",
        "A decision was made by a show of hands.",
        "A decision was made by the board's chair.",
        "A decision was made by the river.",
        "A decision was made  \nby Maya.",
        "She wrote, “A decision was made.”",
        "> It must be ensured that the file is signed.",
        "A decision was made `later` by Maya.",
        "It must be ensured that Nina uploads the files.",
        "It must be ensured that the checksum matches.",
        "## Methods\n\nIt has been determined that the sample is dry.",
        "## Methods\n\n### Sampling\n\nCare should be taken to check the seals.",
        "# Examples\n\nA decision was made.",
    ],
)
def test_withholds_unsafe_or_unhelpful_advice(text: str) -> None:
    (row,) = _trial(text)
    assert row["message"] == ""
    assert row["actor"] is None


def test_same_line_and_section_boundaries() -> None:
    text = "## Methods\n\nA decision was made.\n\n## Staff\n\nA decision was made. A decision was made by Maya."
    methods, open_question, named = _trial(text)
    assert not methods["message"]
    assert open_question["message"]
    assert open_question["evidence"] == "A decision was made."
    assert named["actor"] == "Maya"
    assert named["evidence"] == "A decision was made by Maya."


def test_actor_in_another_clause_does_not_make_the_agreement() -> None:
    first, second = _trial(
        "It has been agreed that changes will be made by the committee."
    )
    assert first["actor"] is None
    assert "who agreed" in first["message"]
    assert second["actor"] == "the committee"
    assert not second["message"]


def test_wrapped_requirement_keeps_literal_python_source() -> None:
    text = "# It must be\n# ensured that\n# the clerk checks the file."
    (row,) = _trial(text, "guide.py")
    assert row["end_line"] == 2
    assert row["actor"] == "the clerk"
    assert row["evidence"] == text[2:]


def test_unselected_rules_and_absent_evidence_are_not_rescanned() -> None:
    assert actor_questions("A decision was made.", [{"rule_id": "G011"}]) == []
    assert _trial("The sample was washed. It was then dried.") == []
