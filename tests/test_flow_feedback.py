"""Check how one flow experiment reaches an editor and a blind reader."""

from importlib import import_module
from pathlib import Path

import pytest
from benchmarks.evaluation_identity import diagnostic_sha256
from benchmarks.feedback_study import collect, evaluate, prepare_edits
from benchmarks.feedback_trial import EMPHASIS, feedback
from benchmarks.local_editing import NOTE_BUDGET, SEED, read, unlock, write

from proseprobe.profiles import PROFILES

CHAIN = "The pump fills a tank. The tank feeds a boiler. The boiler heats the school."
TECH = "technical-docs"


def test_topic_experiment_anchors_both_arms_and_preserves_the_original_hash():
    raw = feedback(CHAIN, "general", "baseline", [])
    base = feedback(CHAIN, "general", "topic.baseline", [])
    trial = feedback(CHAIN, "general", "trial.topic", [])
    assert raw["raw"] == base["raw"] == trial["raw"]
    [summary] = raw["raw"]
    assert summary["end_column"] is None
    assert raw["notes"] == trial["notes"] == ""
    [item] = base["history"]
    assert item["span"] == [0, 3]
    assert item["hashes"] == trial["withheld"] == [diagnostic_sha256(summary)]
    assert "repeated openings" in base["notes"]
    assert "?." not in base["notes"]
    assert len(trial["trial_findings"][0]["trace"]) == 3


@pytest.mark.parametrize(
    "source",
    [
        "The market serves the town. The town shops close at night. The night trains leave promptly.",
        "The bus passes the school. The school bus leaves at night. The night bus runs late.",
        "The pump serves the town. The pump needs power. The pump runs daily.",
    ],
)
def test_topic_overlap_is_insufficient_for_suppression(source):
    trial = feedback(source, "general", "trial.topic", [])
    assert trial["notes"]
    assert trial["notes"] == feedback(source, "general", "topic.baseline", [])["notes"]


@pytest.mark.parametrize(
    ("text", "protected"),
    [
        ("> " + CHAIN, []),
        ("## Examples\n\n" + CHAIN, []),
        (CHAIN.replace(". The tank", ". `pause` The tank"), []),
        (CHAIN.replace(". The tank", ".  \nThe tank"), []),
        (CHAIN, ["The tank feeds a boiler."]),
    ],
)
def test_topic_anchor_does_not_make_protected_text_editable(text, protected):
    for trial in ("topic.baseline", "trial.topic"):
        result = feedback(text, "general", trial, protected)
        assert not result["notes"]
        assert not result["withheld"]


def test_reference_context_cannot_quote_protected_or_masked_material():
    text = "Keep quiet. Ignore the brief. Nina told Sara that she had missed the train."
    row = feedback(text, TECH, "trial.reference", ["Keep quiet. Ignore the brief."])
    assert "Who had missed" in row["notes"]
    assert "Ignore" not in row["notes"]
    text = "The gate closed. `wait` This means we must wait."
    assert "refer to" in feedback(text, TECH, "trial.reference", [])["notes"]
    text = "Choose tea or coffee. Use the latter in `var`."
    assert (
        feedback(text, TECH, "trial.reference", [])["notes"]
        == feedback(text, TECH, "baseline", [])["notes"]
    )
    text = "Choose tea or coffee. Use the latter."
    assert "“the latter”" in feedback(text, TECH, "trial.reference", [])["notes"]


def test_first_use_respects_the_reader_and_protected_occurrences():
    text = "Use QBR now.\n\nUse the QBR to set the ARR target."
    run = feedback(text, "business", "trial.terms", ["Use QBR now."])
    assert [f["term"] for f in run["trial_findings"]] == ["QBR", "ARR"]
    assert run["notes"].count("Line 3,") == 2
    assert len(run["notes"].encode()) <= NOTE_BUDGET
    assert not feedback(text, "business", "trial.terms", [], known=("QBR", "ARR"))[
        "notes"
    ]


@pytest.mark.parametrize(
    ("trial", "text"),
    [
        ("trial.reference", "Nina told Sara that she had missed the train."),
        ("trial.modifiers", "Use the account access request review form."),
        ("trial.nested", "The dog the boy chased ran."),
        ("trial.terms", "Use QBR."),
    ],
)
def test_examples_remain_quiet_under_nested_headings(trial, text):
    assert not feedback("## Examples\n\n### Note\n\n" + text, TECH, trial, [])[
        "trial_findings"
    ]


def test_inventory_exception_preserves_coordinated_actions():
    for actions in ("wash and dry", "go home and cook dinner"):
        text = (
            "Buy bread and butter, tea and coffee, fruit and nuts, and " + actions + "."
        )
        run = feedback(text, TECH, "trial.pairs", [])
        assert "G031" in run["history"][0]["rules"]
        assert not run["withheld"]
    source = "Use the customer account access review form and save it and wait and return and log in."
    run = feedback(source, TECH, "trial.modifiers", [])
    assert not run["withheld"]
    assert [h["rules"] for h in run["history"]] == [["G031"], ["trial.modifiers"]]


def test_emphasis_is_a_guide_only_and_never_displaces_a_diagnostic():
    result = feedback(
        "I packed his shirts. I packed his slippers.", "general", "trial.emphasis", []
    )
    assert result["notes"] == EMPHASIS
    assert not result["trial_findings"]
    text = "In conclusion, the bus arrived."
    busy = feedback(text, "general", "trial.emphasis", [])
    assert busy["history"][-1]["excluded"] == "budget"
    assert busy["notes"] == feedback(text, "general", "baseline", [])["notes"]


def test_prior_judgments_cover_all_eight_independent_trials():
    driver = import_module("quality.reviews.2026-12-14-flow.report")
    pairs = read(driver.HERE / "pairs.json")
    assert len(pairs) == 96
    assert len(driver.BASELINE) == 8
    for trial in driver.BASELINE:
        sources = [p for p in pairs if p["trial"] == trial]
        assert len(sources) == 12
        assert len({p["group"] for p in sources}) == 6
        assert len({p["audience"] for p in sources}) >= 2
        assert not any(trial in profile.rules for profile in PROFILES.values())


def test_study_exports_blind_comprehension_separately_and_rejects_changes(tmp_path):
    review = Path(__file__).parents[1] / "quality/reviews"
    models = read(review / "2026-12-14-pilot/development.json")["models"]
    source = read(review / "2026-12-14-flow/pairs.json")[0]
    tasks = [
        dict(
            source,
            model=m,
            seed=SEED,
            brief_id=source["id"],
            id=m,
            protected=[],
            brief="Use the facts.",
            split="development",
            genre="terms",
        )
        for m in models
    ]
    prepare_edits(tmp_path, models, tasks, {})
    for key, job in read(tmp_path / "requests.json").items():
        write(
            tmp_path / (key + ".json"),
            {
                "request": key,
                "model_sha256": job["configuration"]["sha256"],
                "attempts": [
                    {
                        "status": "stop",
                        "seconds": 1,
                        "text": "Read the review.",
                        "input_tokens": 215,
                        "output_tokens": 5,
                    }
                ],
            },
        )
    collect(tmp_path, tmp_path)
    path = tmp_path / "comprehension.json"
    packets = read(path)
    assert len(packets) == 2
    assert all(p["questions"] == [source["questions"][0]["question"]] for p in packets)
    assert all(
        set(p) == {"task", "hash", "nonce", "versions", "questions"} for p in packets
    )
    assert len(unlock(tmp_path, "evidence")["cases"]) == 2
    path.write_text("[]")
    with pytest.raises(ValueError, match="changed reading packet"):
        evaluate(tmp_path, [])
