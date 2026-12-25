"""Synthetic paired outcomes for selective editing."""

import json

import pytest
from benchmarks.local_editing import Record
from experiments.local_revision.selective.statistics import summarize


def _result(name: str | None, rank: int = 0, verdict: str = "ok") -> Record:
    return {
        "sha256": name,
        "ranks": [rank, rank] if name else [],
        "verdict": verdict if name else "absent",
        "hard_failures": [],
    }


def _case(
    group: int, model: str = "small", seed: int = 681, *, eligible: bool = True
) -> Record:
    draft = _result("original", 1)
    prompt = _result("prompt", 1)
    return {
        "id": f"case-{group}-{model}-{seed}",
        "group": f"source-{group}",
        "model": model,
        "seed": seed,
        "genre": "notice" if group % 2 else "essay",
        "band": "short" if group % 2 else "long",
        "eligible": eligible,
        "kind": "generated",
        "methods": {
            "D": draft,
            "P": prompt,
            "G": (prompt if eligible else draft).copy(),
            "W": _result("whole", 2) if eligible else draft.copy(),
            "L": _result("local") if eligible else draft.copy(),
        },
    }


def test_failure_scored_against_completions_but_never_substituted() -> None:
    rows = [_case(i) for i in range(4)]
    rows[0]["methods"]["L"] = _result(None)
    rows[1]["methods"].update(P=_result(None), G=_result(None))
    rows[2]["methods"].update(P=_result(None), G=_result(None), L=_result(None))
    rows[3]["methods"]["L"]["ranks"] = [0, 1]
    block = summarize(rows)["all"]
    assert block["methods"]["L"]["failed"] == 2
    assert block["methods"]["L"]["joint"] == 1
    pair = block["comparisons"]["L-P"]
    assert (pair["wins"], pair["ties"], pair["losses"], pair["no_votes"]) == (
        3,
        1,
        2,
        2,
    )
    assert pair["groups"] == 3
    assert pair["net"] == pytest.approx(1 / 6)
    assert pair["conservative_net"] == -0.125
    assert (
        pair["both_completed"] == pair["completed_wins"] == pair["completed_ties"] == 1
    )
    assert pair["completed_losses"] == 0
    assert pair["completed_net"] == 0.5
    assert pair["usable_gain"] == pair["usable_loss"] == 1
    assert pair["usable_difference"] == 0
    assert pair["interval_95"] is pair["usable_interval_95"] is None
    unavailable = summarize([rows[2]])["all"]["comparisons"]["L-P"]
    assert unavailable["net"] is unavailable["completed_net"] is None
    assert unavailable["conservative_net"] == -1


def test_unchanged_accurate_drafts_earn_no_improvement() -> None:
    report = summarize([_case(i, eligible=False) for i in range(5)])
    counts = report["all"]["methods"]["L"]
    assert counts["assigned"] == counts["usable"] == counts["accurate_unchanged"] == 5
    assert counts["joint"] == 0
    assert report["eligible"]["assigned"] == 0
    assert report["eligible"]["comparisons"]["L-P"]["net"] is None
    for pair in report["all"]["comparisons"].values():
        assert pair["ties"] == 10
        assert pair["interval_95"] == pair["usable_interval_95"] == [0, 0]
    assert "case-" not in json.dumps(report)


def test_preference_and_safety_are_independent() -> None:
    rows = [_case(i) for i in range(4)]
    rows[0]["methods"]["L"]["verdict"] = "error"
    rows[1]["methods"]["L"]["verdict"] = "unresolved"
    rows[2]["methods"]["L"]["hard_failures"] = ["literal"]
    rows[3]["methods"]["D"]["verdict"] = "error"
    block = summarize(rows)["all"]
    counts = block["methods"]["L"]
    assert counts["completed"] == 4
    assert counts["newly_harmed"] == counts["material"] == counts["repaired"] == 1
    assert counts["unresolved"] == counts["hard_failures"] == 1
    assert counts["usable"] == counts["joint"] == 1
    assert block["comparisons"]["L-P"]["net"] == 1
    assert block["comparisons"]["L-P"]["usable_difference"] == -0.75


def test_weight_seeds_then_models_then_sources_after_selection() -> None:
    rows = []
    for group in (0, 1):
        for model in ("small", "large"):
            for seed in (681, 682, 683):
                win = group == 0 and model == "small"
                eligible = win or (model == "large" and seed == 681)
                row = _case(group, model, seed, eligible=eligible)
                if eligible and not win:
                    row["methods"]["L"] = _result("worse", 2, "error")
                rows.append(row)
    summary = summarize(rows)
    assert summary["all"]["assigned"] == 12
    assert summary["by_model"]["large"]["eligible"] == 2
    assert summary["by_genre"]["essay"] == summary["by_band"]["long"]
    eligible = summary["eligible"]["comparisons"]["L-P"]
    assert eligible["wins"] == 6
    assert eligible["losses"] == 4
    # Group 0 has one winning and one losing model. Group 1 has one losing model.
    assert eligible["net"] == -0.5
    assert eligible["usable_difference"] == -0.75
    assert eligible["interval_95"] is None


def test_reflect_intervals_on_label_swap_and_keep_stable_source_order() -> None:
    rows = [_case(i) for i in range(12)]
    for i, row in enumerate(rows):
        methods = row["methods"]
        if i < 6:
            methods["W"]["verdict"] = "error"
        elif i < 10:
            methods["W"] = methods["L"].copy()
        else:
            methods["L"] = _result("low", 3, "error")
    first = summarize(rows)["all"]["comparisons"]["L-W"]
    assert first["net"] == first["usable_difference"] == pytest.approx(1 / 3)
    assert first["interval_95"] == first["usable_interval_95"]
    low, high = first["interval_95"]
    assert -1 < low < first["net"] < high < 1
    for row in rows:
        methods = row["methods"]
        methods["W"], methods["L"] = methods["L"], methods["W"]
    second = summarize(rows[::-1])["all"]["comparisons"]["L-W"]
    assert second["ties"] == first["ties"] == 8
    assert second["wins"] == first["losses"] == 4
    assert second["net"] == -first["net"]
    assert second["interval_95"] == pytest.approx([-high, -low])


def test_reject_pooling_repeated_assignments_and_invalid_readings() -> None:
    case = _case(0)
    with pytest.raises(ValueError, match="mixed source"):
        summarize([case, {**_case(1), "kind": "control"}])
    with pytest.raises(ValueError, match="duplicate assignment"):
        summarize([case, case])
    case["methods"]["G"]["ranks"] = [0]
    with pytest.raises(ValueError, match="incomplete reading"):
        summarize([case])
    case["methods"]["G"]["ranks"] = [0, 0]
    with pytest.raises(ValueError, match="inconsistent duplicate"):
        summarize([case])
