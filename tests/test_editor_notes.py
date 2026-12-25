"""Verify paired presentation of the same complete, editable diagnostics."""

import json

import pytest
from benchmarks.editor_notes import presentations
from benchmarks.evaluation_identity import diagnostic_sha256
from benchmarks.feedback_trial import feedback
from benchmarks.local_editing import NOTE_BUDGET


def _row(start, end, rule="V001", line=1):
    return {
        "line": line,
        "column": start,
        "end_line": None,
        "end_column": end,
        "rule_id": rule,
    }


def test_transitive_overlaps_keep_all_hashes_and_do_not_absorb_adjacent_text():
    a = _row(1, 4)
    b = _row(3, 7, "V004")
    c = _row(6, 8)
    adjacent = _row(8, 9)
    summary = _row(2, None, "S010")
    raw, questions, history = presentations(
        "abcdefgh", [c, a, adjacent, summary, b], []
    )
    assert [json.loads(r) for r in raw.splitlines()] == [a, b, c, adjacent]
    assert questions.count("?") == 2
    group, excluded, last = history
    assert group["span"] == [0, 7]
    assert group["rules"] == ["V001", "V004", "V001"]
    assert group["hashes"] == [diagnostic_sha256(r) for r in (a, b, c)]
    assert "claim" in group["note"]
    assert excluded["excluded"] == "summary"
    assert excluded["hashes"] == [diagnostic_sha256(summary)]
    assert last["span"] == [7, 8]
    assert questions == group["note"] + "\n" + last["note"]


def test_scanner_output_preserves_wrapped_coordinates_and_raw_advice():
    text = "In order\nto make a decision, read the report."
    findings = feedback(text, "technical-docs", "baseline", [])["raw"]
    raw, questions, history = presentations(text, findings, [])
    assert [json.loads(r) for r in raw.splitlines()] == findings
    assert history[0]["span"] == [0, len("In order\nto")]
    assert '"In order to"' in questions
    assert "direct verb" in questions
    assert "high" in raw
    assert "decide" in raw
    assert "high" not in questions
    assert "decide" not in questions
    assert len(questions.encode()) <= NOTE_BUDGET < len(raw.encode())


@pytest.mark.parametrize(
    "protected_span",
    [
        "“harness”",
        '"harness"',
        "`harness`",
        "[harness](docs.md)",
        "https://test.example/harness",
        "Blue harness",
    ],
)
def test_withhold_protected_group_without_losing_other_occurrences(protected_span):
    source = protected_span + " harness"
    pos = source.index("harness") + 1
    outside = _row(source.rindex("harness") + 1, len(source) + 1)
    rows = [_row(pos, pos + 7), _row(pos + 3, pos + 6), outside]
    raw, questions, history = presentations(source, rows, ["Blue harness"])
    assert history[0]["excluded"] == "protected"
    assert len(history[0]["hashes"]) == 2
    assert json.loads(raw) == outside
    assert questions == history[1]["note"]


def test_no_editable_feedback_leaves_both_controls_identical():
    assert presentations("Hello.", [], []) == ("", "", [])
    rows = [_row(1, 4), _row(3, 7)]
    raw, questions, history = presentations("abcdef", rows, ["f"])
    assert raw == questions == ""
    assert history[0]["excluded"] == "protected"


def test_paragraph_and_utf8_limits_apply_before_either_presentation():
    rows = [_row(1, 2), _row(2, 3), _row(3, 4), _row(1, 2, line=3)]
    raw, _, history = presentations("ABC\n\nD", rows, [])
    assert [h["excluded"] for h in history[2:]] == ["paragraph", "budget"]
    assert [json.loads(r) for r in raw.splitlines()] == rows[:2]

    word = "é" * 15
    rows = [_row(1, 16, line=line) for line in (1, 3)]
    raw, questions, history = presentations(word + "\n\n" + word, rows, [])
    assert len(questions) * 2 < NOTE_BUDGET < len(questions.encode()) * 2
    assert history[-1]["excluded"] == "budget"
    assert json.loads(raw) == rows[0]


@pytest.mark.parametrize("row", [_row(1, 5), _row(2, 2), _row(1, 2, line=0)])
def test_reject_invalid_diagnostic_spans(row):
    with pytest.raises(ValueError, match="diagnostic"):
        presentations("abc", [row], [])


def test_two_rule_lead_in_is_one_optional_decision():
    text = "Let's dive into this report."
    findings = feedback(text, "general", "baseline", [])["raw"]
    raw, question, history = presentations(text, findings, [])
    assert len(raw.splitlines()) == 2
    [decision] = history
    assert set(decision["rules"]) == {"G009", "V002"}
    assert question.count("?") == 1
    assert "lead-in" in question


def test_repeated_word_anchors_are_unambiguous_even_if_one_is_protected():
    text = "harness and harness"
    rows = [_row(1, 8), _row(13, 20)]
    _, questions, history = presentations(text, rows, [])
    assert len(questions.splitlines()) == 2
    assert "column 1 " in history[0]["note"]
    assert "column 13 " in history[1]["note"]
    raw, questions, history = presentations(text, rows, ["harness and"])
    assert json.loads(raw) == rows[1]
    assert "column 13 " in questions
    assert history[0]["excluded"] == "protected"


def test_normalizing_spaces_does_not_point_to_the_protected_phrase():
    source = "“In order to” In  order to save the report."
    findings = feedback(source, "technical-docs", "baseline", [])["raw"]
    _, questions, _ = presentations(source, findings, [])
    assert 'column 15 near "In order to"' in questions
