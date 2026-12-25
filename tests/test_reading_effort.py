"""Compare bounded reading questions with the two existing sentence rules."""

import pytest
from benchmarks.reading_effort import effort_questions

from proseprobe.rules.grammar import ClauseCoordinationOverloadRule
from proseprobe.rules.style import SentenceLengthRule

SHORT = {
    "trial.nested": "The dog the boy chased ran.",
    "trial.modifiers": "Open the customer account access review form.",
    "trial.interruption": "The clerk, after a week of sorting the old files, left.",
}
LIST = "Buy bread and butter, tea and coffee, fruit and nuts, and rice and beans."
ALL = {**SHORT, "trial.pairs": LIST}


@pytest.mark.parametrize(("trial", "text"), SHORT.items())
def test_short_sentences_get_one_independent_question(trial: str, text: str) -> None:
    assert not ClauseCoordinationOverloadRule().check(text, "draft.md")
    assert not SentenceLengthRule().check(text, "draft.md")
    [row] = effort_questions(text, trial)
    assert row["rule_id"] == trial
    assert row["message"].endswith("?")
    assert len(row["message"]) <= 75
    assert row["suggestion"] is None
    assert text[row["column"] - 1 : row["end_column"] - 1] == row["evidence"]
    assert all(not effort_questions(text, key) for key in ALL if key != trial)


@pytest.mark.parametrize(
    ("trial", "text"),
    [
        ("trial.nested", "The bill that the committee approved failed."),
        ("trial.nested", "The bill the committee that Maya chaired approved failed."),
        ("trial.modifiers", "Our customer account access review process starts now."),
        ("trial.modifiers", "Open the emergency water supply maintenance plan."),
        (
            "trial.interruption",
            "The board (after a week of reviewing every single file) voted.",
        ),
        (
            "trial.interruption",
            "Maya—after a week of reviewing every single file—voted.",
        ),
    ],
)
def test_supported_structures(trial: str, text: str) -> None:
    [row] = effort_questions(text, trial)
    assert row["evidence"] in text


@pytest.mark.parametrize(
    "text",
    [
        "The boy chased the dog and the dog ran.",
        "The board said the budget was cut.",
        "The board confirmed the budget was approved.",
        "The clerk who signed the report left.",
        "Use the account access review form.",
        "The quick brown fox jumps over the lazy dog.",
        "The clerk, after a brief pause, left.",
        "The clerk, after a week of sorting the old files.",
        "The dog\n\nthe boy chased ran.",
        "The dog the boy `never` chased ran.",
        "The dog the boy  \nchased ran.",
        "Use the customer account [access](link) review form.",
        "The clerk, after a week of `extra` sorting the old files, left.",
    ],
)
def test_avoid_false_structure_or_gaps(text: str) -> None:
    for trial in ALL:
        assert not effort_questions(text, trial)


@pytest.mark.parametrize(("trial", "text"), ALL.items())
def test_protected_contexts(trial: str, text: str) -> None:
    for source in [
        f"## {text}",
        f"> {text}",
        f"“Start here. {text} Next step.”",
        f"Use `{text}` here.",
        f"## Example\n\n{text}",
        f"```\n{text}\n```",
    ]:
        assert not effort_questions(source, trial)


@pytest.mark.parametrize(
    ("filename", "prefix"), [("guide.md", "- "), ("guide.py", "# ")]
)
def test_literal_evidence_and_soft_wrap(filename: str, prefix: str) -> None:
    wrap = "\r\n# " if filename.endswith(".py") else "\r\n  "
    source = f"{prefix}The dog the boy{wrap}chased ran."
    [row] = effort_questions(source, "trial.nested", filename)
    assert row["evidence"] == source[len(prefix) : -1]
    assert (row["line"], row["column"]) == (1, 3)
    assert (row["end_line"], row["end_column"]) == (2, len("  chased ran") + 1)


@pytest.mark.parametrize(
    "text",
    [
        LIST,
        "We need paper and pens, clips and pins, glue and tape, chalk and wax.",
        "Pack apples and pears, salt and pepper, cups and plates and tea and coffee.",
        "Shopping list: brown sugar and flour, cups and plates,\nsalt and pepper, and pens and ink.",
    ],
)
def test_withhold_g031_only_at_exact_inventory_span(text: str) -> None:
    [raw] = ClauseCoordinationOverloadRule().check(text, "draft.md")
    [row] = effort_questions(text, "trial.pairs")
    assert row["source_rule"] == raw.rule_id == "G031"
    assert row["reason"]
    assert not row["message"]
    assert row["evidence"] == text
    for key in ("line", "column", "end_line", "end_column"):
        assert row[key] == getattr(raw, key)
    for trial in SHORT:
        assert not effort_questions(text, trial)


@pytest.mark.parametrize(
    "text",
    [
        "Although the cache is warm, requests stall because the lock is held, while workers wait, and retries accumulate.",
        "The parser reads and validates and normalizes and writes and logs each record.",
        "The parser reads input; the validator checks fields; the writer stores output; the logger records status; the worker exits.",
        "Buy bread and butter, eggs and ham, tea and coffee, and we wait.",
    ],
)
def test_no_exception_for_clauses_or_actions(text: str) -> None:
    assert ClauseCoordinationOverloadRule().check(text, "draft.md")
    for trial in ALL:
        assert not effort_questions(text, trial)
