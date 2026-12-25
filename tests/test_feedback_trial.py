"""Review a single editorial intervention at a time without changing the CLI."""

import json
from pathlib import Path

import pytest
from benchmarks.feedback_trial import feedback, literal_positions

from proseprobe.profiles import PROFILES

PAIRS = json.loads(
    (
        Path(__file__).parents[1] / "quality/reviews/2026-12-14-economy/pairs.json"
    ).read_bytes()
)


@pytest.mark.parametrize(("literal", "figurative"), PAIRS["literal"])
def test_literal_filter_is_a_caller_decision(literal, figurative):
    base = feedback(literal, "general", "baseline", [])
    trial = feedback(literal, "general", "literal", [])
    assert base["notes"]
    assert trial["raw"] == base["raw"]
    assert len(trial["withheld"]) == 1
    assert trial["notes"] == ""
    control = feedback(figurative, "general", "literal", [])
    assert not control["withheld"]
    assert control["notes"]


def test_keep_other_findings_while_filtering_one_span():
    text = "A wiring harness failed. We harness solar energy."
    result = feedback(text, "general", "literal", [])
    assert len(result["withheld"]) == 1
    assert len(result["raw"]) == 2
    assert "column 29" in result["notes"]
    assert "consider 'use'" in result["notes"]


@pytest.mark.parametrize(
    "text",
    [
        "Use `two` underscores.",
        "The thread stopped. Work is unraveling.",
        "The dog slept. Can we harness the wind?",
        "We can harness expertise.",
        "The report underscores the need for shade.",
        "The story is unraveling.",
        "Use  \nunderscores.",
        "The [wiring](url) harness slipped.",
    ],
)
def test_no_suppression_without_evidence(text):
    assert literal_positions(text) == set()


def test_original_coordinates_survive_wrapping():
    assert literal_positions("> Use\n> underscores here.", "case.mdx") == {(2, 3)}
    assert literal_positions("# The wiring\n# harness broke.", "case.py") == {(2, 3)}


@pytest.mark.parametrize("trial", ["trial.series", "trial.outcome"])
def test_only_one_intervention_reaches_the_editor(trial):
    source = " ".join(PAIRS[key][0][0] for key in ("trial.series", "trial.outcome"))
    result = feedback(source, "general", trial, [])
    [note] = result["trial_findings"]
    assert note["rule_id"] == trial
    assert result["raw"] == []
    assert note["message"] in result["notes"]
    assert "?. " not in result["notes"]
    assert ".. " not in result["notes"]
    assert feedback(source, "general", trial, [source])["notes"] == ""
    assert not any(trial in profile.rules for profile in PROFILES.values())


def test_renderer_budget_preserves_the_audit_record():
    source = PAIRS["combined"][0][0]
    result = feedback(source, "general", "combined", [])
    assert {r["rule_id"] for r in result["raw"]} == {"V009", "V010", "V011"}
    assert len(result["history"]) == 3
    assert sum("excluded" in r for r in result["history"]) == 1
    assert len(result["notes"].encode()) <= 200
    assert not feedback(source, "general", "baseline", [])["notes"]


def test_switching_off_a_selected_rule_is_scoped():
    source = "In conclusion, we should leave."
    assert feedback(source, "general", "baseline", [])["notes"]
    assert not feedback(source, "general", "S014", [])["notes"]
    assert "S014" in PROFILES["general"].rules
    with pytest.raises(ValueError, match="unknown intervention"):
        feedback(source, "general", "V999", [])


def test_step_five_replay_rejects_altered_exports(tmp_path):
    from importlib import import_module

    from benchmarks.local_editing import read, write

    driver = import_module("quality.reviews.2026-12-14-economy.study")
    root = tmp_path / "trial"
    driver.prepare(root)
    jobs = read(root / "requests.json")
    assert len(jobs) == 108
    for key, job in jobs.items():
        write(
            tmp_path / (key + ".json"),
            {
                "model_sha256": job["configuration"]["sha256"],
                "request": key,
                "attempts": [
                    {
                        "status": "stop",
                        "seconds": 1,
                        "text": "Same answer.",
                        "input_tokens": 200,
                        "output_tokens": 4,
                    }
                ],
            },
        )
    driver.collect(root, tmp_path)
    packet = read(root / "ranking.json")[0]
    assert len(packet["versions"]) == 2
    ratings = [
        {
            "packet": packet["hash"],
            "reader": "fixture",
            "type": "agent",
            "seconds": None,
            "exposure": "test",
            "reason": "test",
            "ranking": [list(packet["versions"])],
        }
    ]
    result = driver.evaluate(root, ratings)
    assert result["overall"]["C-B"]["ties"] == 1
    assert result["overall"]["C-B"]["missing"] == 107
    (root / "ranking.json").write_text("[]")
    with pytest.raises(ValueError, match="changed reading packet"):
        driver.evaluate(root, ratings)
