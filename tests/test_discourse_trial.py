"""Development contrasts for paragraph continuity and reference resolution."""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any

import pytest
from benchmarks.discourse_trial import discourse_questions

from proseprobe.core.reporter import format_results
from proseprobe.rules.grammar import AmbiguousThisRule, FormerLatterReferenceRule
from proseprobe.rules.struct import AnaphoraAbuseRule

CHAIN = "The pump fills a tank. The tank feeds a boiler. The boiler heats the school."


def _trial(
    text: str, trial: str = "trial.reference", filename: str = "draft.md"
) -> list[dict[str, Any]]:
    findings = []
    for rule in (AnaphoraAbuseRule(), AmbiguousThisRule(), FormerLatterReferenceRule()):
        findings.extend(rule.check(text, filename))
    rows = [
        json.loads(row)
        for row in format_results({Path(filename): findings}, "jsonl").splitlines()
    ]
    before = deepcopy(rows)
    result = discourse_questions(text, rows, trial, filename)
    assert rows == before
    for item in result:
        assert item["rule_id"] == trial
        assert item["evidence"] in text
        assert item["suggestion"] is None
        assert item["reason"]
        if item["source_rule"]:
            assert any(
                (r["line"], r["column"], r["rule_id"])
                == (item["line"], item["column"], item["source_rule"])
                for r in rows
            )
    return result


def test_topic_records_complete_chain_and_keeps_scopes_separate() -> None:
    text = (
        "Before lunch. "
        + CHAIN
        + "\n\nThe school closes. The school reopens. The school closes."
    )
    chain, repeated = _trial(text, "trial.topic")
    assert chain["evidence"] == CHAIN
    assert not chain["keep"]
    assert chain["source_rule"] == "S010"
    assert chain["end_column"] == chain["column"] + 3
    assert [(r["opening"], r["ending"]) for r in chain["trace"]] == [
        ("The pump", "tank"),
        ("The tank", "boiler"),
        ("The boiler", "school"),
    ]
    for row in chain["trace"]:
        assert text.splitlines()[row["line"] - 1][row["column"] - 1 :].startswith(
            row["opening"]
        )
    assert repeated["scope"] != chain["scope"]
    assert repeated["keep"]
    assert len(repeated["trace"]) == 3


def test_preserve_reviewed_anaphora() -> None:
    fixture = Path(__file__).parent / "fixtures/all_markdown_rules_fire.md"
    rows = _trial(fixture.read_text(), "trial.topic")
    assert {45, 105} <= {r["line"] for r in rows if r["keep"]}


@pytest.mark.parametrize(
    "text",
    [
        CHAIN.replace("The tank feeds", "The tank cover feeds"),
        CHAIN.replace("The tank feeds", "The feed fills"),
        CHAIN.replace("the school.", "the school. The road closes."),
        "The pump fills a tank. The tank feeds a pump. The pump fills a boiler.",
        "The pilot boarded, and the crew followed. The followed path bends. The bends are tight.",
        "I packed his shirts. I packed his slippers. I packed his glasses.",
        "The pump fills a `new` tank. The tank feeds a boiler. The boiler heats the school.",
        "> " + CHAIN,
        "“Listen. " + CHAIN + " Ready?”",
    ],
)
def test_keep_broken_repeated_or_protected_runs(text: str) -> None:
    [row] = _trial(text, "trial.topic")
    assert row["keep"]


def test_topic_needs_an_existing_summary() -> None:
    assert not discourse_questions(CHAIN, [], "trial.topic")
    assert not _trial(CHAIN.replace("tank. The", "tank.\n\nThe"), "trial.topic")
    assert not _trial(
        "# The pump fills a tank.\nvalue = 1\n# The tank feeds a boiler. The boiler heats the school.",
        "trial.topic",
        "notes.py",
    )


def test_soft_wrapped_python_topic_chain() -> None:
    text = "# The pump fills a tank.\n# The tank feeds a boiler.\n# The boiler heats the school."
    [row] = _trial(text, "trial.topic", "notes.py")
    assert not row["keep"]
    assert row["evidence"] == text[2:]
    assert [(p["line"], p["column"]) for p in row["trace"]] == [(1, 3), (2, 3), (3, 3)]


def test_reference_question_marks_pronoun_without_picking_a_name() -> None:
    text = "The platform was empty. Nina told Sara that\nshe had missed the train."
    [row] = _trial(text)
    assert row["source_rule"] is None
    assert row["line"] == 2
    assert row["column"] == 1
    assert row["end_column"] == 4
    assert row["previous_sentence"] == "The platform was empty."
    assert row["previous_sentence"] in row["message"]
    assert "Who had missed the train?" in row["message"]
    assert "Nina" not in row["message"]
    assert "Sara" not in row["message"]


@pytest.mark.parametrize(
    "text",
    [
        "Nina told Sara that Sara had missed the train.",
        "Nina told Nina that she had missed the train.",
        "Nina said that she had missed the train.",
        "She told Sara that she had missed the train.",
        "Nina told Sara  \nthat she had missed the train.",
        "Nina told Sara `yesterday` that she had missed the train.",
        "“Listen. Nina told Sara that she had missed the train. Please hurry.”",
        "> Nina told Sara that she had missed the train.",
        "Nina told Sara that\n\nshe had missed the train.",
    ],
)
def test_no_new_question_for_unmatched_or_protected_names(text: str) -> None:
    assert _trial(text) == []


@pytest.mark.parametrize(
    "text",
    [
        "The gate closed. This means we must wait.",
        "The former director resigned.",
        "The latter half begins here.",
        "> This means we must wait.",
        "“Wait. This means the end.”",
    ],
)
def test_leave_clear_or_protected_source_alone(text: str) -> None:
    [row] = _trial(text)
    assert row["message"] == ""


def test_ambiguous_references_retain_original_spans_and_prior_context() -> None:
    text = "The system stopped and the files vanished. This means we need help. Choose red or blue. Use the\nlatter."
    this, latter = _trial(text)
    assert this["source_rule"] == "G019"
    assert "system stopped" in this["message"]
    assert "refer to?" in this["message"]
    assert latter["source_rule"] == "G022"
    assert "Choose red or blue." in latter["message"]
    assert latter["end_line"] == 2
    assert latter["end_column"] == 7


@pytest.mark.parametrize(
    ("text", "filename"),
    [
        ("The gate closed.\n\nThis means we must wait.", "docs.md"),
        ("# The gate closed.\nvalue = 3\n# This means we must wait.", "notes.py"),
        ("Use the `script`. This means we must wait.", "docs.md"),
        ("He said “look”. This means we must wait.", "docs.md"),
    ],
)
def test_previous_sentence_stays_in_unmasked_scope(text: str, filename: str) -> None:
    [row] = _trial(text, filename=filename)
    assert not row["previous_sentence"]
    assert "refer to?" in row["message"]


def test_reference_questions_respect_selected_findings() -> None:
    text = "This causes delays. Use the latter."
    assert not discourse_questions(text, [], "trial.reference")
    with pytest.raises(ValueError, match="unknown discourse trial"):
        discourse_questions(text, [], "trial.invalid")
