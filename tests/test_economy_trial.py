"""Development comparisons must preserve existing profile filters and controls."""

import json

import pytest
from benchmarks.economy_trial import ECONOMY, TARGETS, run

from proseprobe.profiles import PROFILES


@pytest.fixture(scope="module")
def report():
    return run(
        [
            {
                "id": "queue",
                "text": "In order to save time, we made a decision to merge together the two queues.",
                "expected": ["V009", "V010", "V011"],
            },
            {
                "id": "concise",
                "text": "We merged the two queues to save time.",
                "expected": [],
            },
            {
                "id": "instructions",
                "text": (
                    "There are two retry queues for failed requests. "
                    "It is clear that the cache is stale. "
                    "You can proceed to restart the server. "
                    "In conclusion, advance planning helps."
                ),
                "expected": ["G016", "G017", "G025", "S014", "V013"],
            },
            {
                "id": "review",
                "text": (
                    "We acted in\r\norder to help. In order to save time, click here. "
                    "We made a decision. We merged together."
                ),
                "expected": ["V009", "V010", "V010"],
                "disputed": ["V011"],
            },
            {
                "id": "masked",
                "text": (
                    "`In order to`\n\n"
                    "<!-- proseprobe-ignore-next-line V010 -->\n"
                    "Repeat again."
                ),
                "expected": [],
            },
        ]
    )


def test_individual_toggles_retain_complete_profile_policy(report):
    assert json.loads(json.dumps(report)) == report
    assert set(report) == {
        "general",
        "technical-docs",
        "academic",
        "business",
        "journalism",
    }
    for profile, trials in report.items():
        original = PROFILES[profile]
        assert set(trials) == {"baseline", "combined", *TARGETS}
        for trial, result in trials.items():
            policy = result["policy"]
            selection = original.rules
            if trial in TARGETS:
                selection ^= {trial}
            elif trial == "combined":
                selection |= ECONOMY
            assert policy["select"] == sorted(selection)
            assert policy["profile"] == profile
            assert policy["severity"] == original.minimum_severity
            assert policy["min_confidence"] == original.min_confidence
            assert policy["ignore"] == []
            assert result["counts"]["documents"] == 5
            assert result["cases"]["concise"]["findings"] == []
            assert result["cases"]["masked"]["findings"] == []
    assert report["technical-docs"]["combined"] == report["technical-docs"]["baseline"]


def test_queue_prompts_and_boundaries(report):
    general = report["general"]
    assert general["baseline"]["cases"]["queue"]["missed"] == ["V009", "V010", "V011"]
    queue = general["combined"]["cases"]["queue"]
    assert [
        (f["rule_id"], f["column"], f["end_column"], f["suggestion"])
        for f in queue["findings"]
    ] == [
        ("V009", 1, 12, "To"),
        ("V011", 27, 42, "decided"),
        ("V010", 46, 60, "merge"),
    ]
    for rule in ("V009", "V010", "V011"):
        assert general[rule]["cases"]["queue"]["correct"] == [rule]


def test_openings_instructions_and_endings_are_separate(report):
    for rule in ("G016", "G017", "G025", "V013"):
        assert report["general"][rule]["cases"]["instructions"]["correct"] == sorted(
            [rule, "S014"]
        )
    assert report["general"]["S014"]["cases"]["instructions"]["findings"] == []


def test_repeats_and_disputes_preserve_the_denominator(report):
    combined = report["general"]["combined"]
    assert combined["counts"] == {
        "documents": 5,
        "clean": 2,
        "correct": 7,
        "missed": 4,
        "spurious": 1,
        "disputed": 1,
    }
    row = combined["cases"]["review"]
    assert row["missed"] == ["V010"]
    assert row["spurious"] == ["V009"]
    assert row["disputed"] == ["V011"]
    assert len(row["findings"]) == 4
    first = row["findings"][0]
    assert (first["line"], first["column"], first["end_line"], first["end_column"]) == (
        1,
        10,
        2,
        9,
    )


def test_reject_ambiguous_samples():
    sample = {"id": "draft", "text": "Please repeat again.", "expected": ["V010"]}
    with pytest.raises(ValueError, match="unique"):
        run([sample, sample])
    with pytest.raises(ValueError, match="target"):
        run([{**sample, "expected": ["V001"]}])
    with pytest.raises(ValueError, match="disputed"):
        run([{**sample, "disputed": ["V010"]}])
