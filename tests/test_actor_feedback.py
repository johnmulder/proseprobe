"""Check the actor experiments against the production profiles and editing protocol."""

from importlib import import_module

import pytest
from benchmarks.evaluation_identity import diagnostic_sha256
from benchmarks.feedback_trial import feedback
from benchmarks.local_editing import read, unlock, write

from proseprobe.profiles import PROFILES


@pytest.mark.parametrize(
    ("source", "profile", "rule", "noun"),
    [
        (
            "Maya conducted an analysis of the files.",
            "technical-docs",
            "V011",
            "analysis",
        ),
        ("A decision was made by the board.", "business", "G014", "decision"),
        (
            "Maya conducted an\nanalysis of the files.",
            "technical-docs",
            "V011",
            "analysis",
        ),
    ],
)
def test_merge_on_action_noun_without_rewriting_diagnostics(
    source, profile, rule, noun
):
    base = feedback(source, profile, "baseline", [])
    result = feedback(source, profile, "trial.action", [])
    assert result["raw"] == base["raw"]
    [production] = result["raw"]
    [trial] = result["trial_findings"]
    [item] = result["history"]
    assert item["rules"] == ["trial.action", rule]
    assert item["hashes"] == [diagnostic_sha256(f) for f in (trial, production)]
    assert source[slice(*item["span"])] == noun
    assert result["notes"] == item["note"]
    assert "Consider whether" in result["notes"]
    assert not feedback(source, profile, "trial.action", [noun])["notes"]


def test_threshold_and_summary_are_independent_of_single_verb_question():
    source = "The evaluation of the files was performed by the panel."
    assert not feedback(source, "academic", "baseline", [])["raw"]
    assert feedback(source, "academic", "trial.action", [])["notes"]
    source += "\n\nThe evaluation of the form took hours. The evaluation of the samples took longer."
    result = feedback(source, "academic", "trial.action", [])
    assert sum(r["rule_id"] == "G011" for r in result["raw"]) == 3
    assert [h["rules"] for h in result["history"] if "G011" in h["rules"]] == [
        ["trial.action", "G011"],
        ["G011"],
        ["G011"],
    ]
    assert len(result["notes"].encode()) <= 200


def test_replace_only_the_relevant_question_and_preserve_the_other_evidence():
    source = "Changes will be implemented by the team. A decision was made."
    trial = feedback(source, "business", "trial.actor", [])
    assert trial["raw"] == feedback(source, "business", "baseline", [])["raw"]
    named, missing = sorted(trial["trial_findings"], key=lambda f: f["column"])
    assert named["actor"] == "the team"
    assert not named["message"]
    assert missing["actor"] is None
    assert "who decided" in missing["message"]
    assert [item["rules"] for item in trial["history"]] == [
        ["V001"],
        ["trial.actor", "G014"],
    ]
    assert len(trial["withheld"]) == 2
    assert all(
        "trial.actor" not in p.rules and "trial.action" not in p.rules
        for p in PROFILES.values()
    )
    assert feedback(source, "general", "trial.actor", [])["trial_findings"] == []


def test_overlap_keeps_every_rule_even_when_the_question_is_protected():
    source = "Changes will be implemented by Friday."
    trial = feedback(source, "business", "trial.actor", ["Changes"])
    [item] = trial["history"]
    assert item["excluded"] == "protected"
    assert set(item["rules"]) == {"trial.actor", "G014", "V001"}
    assert len(set(item["hashes"])) == 3
    assert trial["notes"] == ""


def test_actor_design_binds_generated_drafts_and_separates_matched_pairs(tmp_path):
    study = import_module("quality.reviews.2026-12-14-actors.study")
    run = tmp_path / "run"
    study.design(run)
    jobs = read(run / "drafts.json")
    assert len(jobs) == 16
    for key, job in jobs.items():
        write(
            tmp_path / (key + ".json"),
            {
                "model_sha256": job["configuration"]["sha256"],
                "request": key,
                "attempts": [
                    {
                        "status": "stop",
                        "text": "Maya inspected the roof.",
                        "seconds": 1,
                        "input_tokens": 99,
                        "output_tokens": 6,
                    }
                ],
            },
        )
    study.prepare(run, tmp_path)
    trial = unlock(run, "trial")
    assert set(trial["drafts"]) == set(jobs)
    assert trial["design"] == read(run / "design.json")["sha256"]
    assert len(trial["cases"]) == 88
    report = import_module("quality.reviews.2026-12-14-actors.report")
    screen = report.screen(trial["cases"])
    assert len(screen["questions"]) == 36
    assert screen["questions"]["V4a"] == {"B": False, "C": True}
    assert screen["questions"]["B2b"] == {"B": True, "C": False}
    assert screen["counts"]["B"]["C"]["spurious"] == 1
    for row in trial["cases"]:
        c = row["case"]
        if c["origin"] == "generated":
            assert c["draft"] == "Maya inspected the roof."
            assert len(set(row["keys"].values())) == 1
        else:
            assert c["group"] == c["brief_id"][:-1]
        assert row["runs"]["B"]["trial"] == "baseline"
        assert row["runs"]["C"]["trial"] == c["trial"]
    (run / "drafts.json").write_text("{}")
    with pytest.raises(ValueError, match="changed draft requests"):
        study.prepare(run, tmp_path)
