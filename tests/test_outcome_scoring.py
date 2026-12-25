"""Phase 5 scoring checks with synthetic reader decisions."""

import json

import pytest
from benchmarks.local_editing import Record
from experiments.local_revision.outcomes.scoring import summarize


def _answer(name: str | None, rank: int = 0, verdict: str = "ok") -> Record:
    return {
        "sha256": name,
        "ranks": [rank, rank] if name else [],
        "verdict": verdict if name else "absent",
        "hard_failures": [],
    }


def _row(n: int, model: str = "small") -> Record:
    return {
        "id": f"private-id-{n}-{model}",
        "group": f"source-{n}",
        "model": model,
        "seed": 681,
        "genre": "notice" if n % 2 else "letter",
        "kind": "generated",
        "band": "short" if n % 2 else "long",
        "eligible": {"claim": n % 2 == 0, "modifiers": n < 2},
        "methods": {
            "D": _answer("draft", 2),
            "P": _answer("prompt", 1),
            "T": _answer("trial"),
        },
    }


def test_eligibility_overlaps_and_length_failures_preserve_assignments() -> None:
    rows = [_row(i) for i in range(4)]
    rows[0]["methods"]["T"].update(length="long", hard_failures=["words"])
    rows[1]["methods"]["T"].update(length="short", hard_failures=["words"])
    rows[2]["methods"]["T"]["length"] = "met"
    rows[3]["methods"]["T"] = rows[3]["methods"]["D"].copy()
    report = summarize(rows, "DPT", ("T-P", "T-D"))
    block = report["all"]
    assert block["eligible"] == {"claim": 2, "modifiers": 2}
    assert block["methods"]["T"]["assigned"] == 4
    assert block["methods"]["T"]["under"] == block["methods"]["T"]["over"] == 1
    assert block["methods"]["T"]["joint"] == 1
    assert block["methods"]["T"]["usable_unchanged"] == 1
    assert block["comparisons"]["T-D"]["wins"] == 6
    assert report["eligible"]["claim"]["methods"]["T"]["usable"] == 1
    assert report["eligible"]["modifiers"]["methods"]["T"]["usable"] == 0
    assert report["by_genre"]["notice"] == report["by_band"]["short"]
    assert "private-id" not in json.dumps(report)


def test_failed_controls_missing_pairs_and_unresolved_cases() -> None:
    rows = [_row(i) for i in range(4)]
    rows[0]["methods"]["T"] = _answer(None)
    rows[1]["methods"]["P"] = _answer(None)
    rows[2]["methods"].update(P=_answer(None), T=_answer(None))
    rows[3]["methods"]["T"]["verdict"] = "unresolved"
    block = summarize(rows, "DPT", ("T-P",))["all"]
    pair = block["comparisons"]["T-P"]
    assert pair["losses"] == pair["no_votes"] == 2
    assert pair["wins"] == 4
    assert pair["net"] == pytest.approx(1 / 3)
    assert pair["completed_net"] == 1
    assert pair["conservative_net"] == 0
    assert block["methods"]["P"]["failed"] == 2
    assert block["methods"]["T"]["usable"] == block["methods"]["T"]["joint"] == 1


def test_no_op_and_referral_cannot_earn_improvement_credit() -> None:
    rows = [_row(i) for i in (3, 5, 7, 9, 11)]
    for row in rows:
        row["methods"].update(T=row["methods"]["D"].copy(), R=_answer(None))
    report = summarize(rows, "DPTR", ("T-D", "R-D"))
    methods = report["all"]["methods"]
    assert methods["T"]["usable_unchanged"] == 5
    assert methods["T"]["joint"] == methods["R"]["usable"] == 0
    assert report["all"]["comparisons"]["T-D"]["interval_95"] == [0, 0]
    assert report["eligible"]["claim"]["assigned"] == 0
    assert report["eligible"]["modifiers"]["comparisons"]["T-D"]["net"] is None


def test_date_repair_inventing_a_cause_preserves_both_claim_transitions() -> None:
    row = _row(0)
    row["methods"]["D"].update(
        verdict="error",
        claims={
            "fact:date": "error",
            "fact:party": "error",
            "fact:quantity": "ok",
            "added:old": "error",
            "added:uncertain": "unresolved",
        },
    )
    row["methods"]["T"].update(
        verdict="error",
        claims={
            "fact:date": "ok",
            "fact:party": "error",
            "fact:quantity": "unresolved",
            "added:cause": "error",
        },
    )
    report = summarize([row], "DPT", ("T-D",))
    methods = report["all"]["methods"]
    assert methods["T"]["repaired"] == methods["T"]["joint"] == 0
    assert methods["T"]["claims"] == {
        "paired": 1,
        "fact": {"repaired": 1, "introduced": 0, "inherited": 1, "unresolved": 1},
        "added": {"repaired": 1, "introduced": 1, "inherited": 0, "unresolved": 1},
    }
    assert methods["P"]["claims"]["paired"] == 0
    assert "added:cause" not in json.dumps(report)


def test_variable_contrasts_use_source_weighting_and_reflected_intervals() -> None:
    rows = [_row(i) for i in range(6)]
    rows += [_row(0, "large")]
    rows[-1]["methods"]["T"] = _answer("low", 3, "error")
    report = summarize(rows[::-1], "TPD", ("T-P", "P-T"))
    a, b = report["all"]["comparisons"].values()
    assert a["net"] == pytest.approx(5 / 6)
    assert b["net"] == -a["net"]
    assert b["interval_95"] == pytest.approx([-x for x in reversed(a["interval_95"])])
    assert b["usable_interval_95"] == pytest.approx(
        [-x for x in reversed(a["usable_interval_95"])]
    )
    assert report["by_model"]["small"]["comparisons"]["T-P"]["interval_95"] is None
    assert report["by_model"]["large"]["methods"]["T"]["newly_harmed"] == 1


@pytest.mark.parametrize(
    ("methods", "contrasts"),
    [
        ("PT", ("T-P",)),
        ("DPTT", ("T-P",)),
        ("DPT", ("T-T",)),
        ("DPT", ("P-Q",)),
        ("DPT", ("T-P", "T-P")),
        ("DPT", ("T-",)),
    ],
)
def test_invalid_labels_and_contrasts(methods: str, contrasts: tuple[str, ...]) -> None:
    with pytest.raises(ValueError, match=r"invalid (method labels|contrast)"):
        summarize([_row(1)], methods, contrasts)


@pytest.mark.parametrize(
    "change",
    [
        {"verdict": "absent"},
        {"ranks": []},
        {"ranks": [1, True]},
        {"length": "poor"},
        {"claims": {"added:": "error"}},
        {"claims": {"fact:1": "missing"}},
        {"sha256": "draft"},
        {"sha256": None},
    ],
)
def test_incomplete_or_inconsistent_results(change: Record) -> None:
    row = _row(0)
    row["methods"]["T"].update(change)
    with pytest.raises(
        ValueError,
        match=r"incomplete reading|invalid claim|inconsistent duplicate|rated failure",
    ):
        summarize([row], "DPT", ("T-D",))


def test_incompatible_populations_and_assignments() -> None:
    row = _row(1)
    for reason, other in (
        ("duplicate assignment", row),
        ("mixed source", {**_row(2), "kind": "stress"}),
        ("inconsistent eligibility", {**_row(3), "eligible": {"claim": False}}),
    ):
        with pytest.raises(ValueError, match=reason):
            summarize([row, other], "DPT", ("T-D",))
    row["methods"]["D"]["claims"] = {"fact:1": "ok"}
    row["methods"]["T"]["claims"] = {"fact:2": "ok"}
    with pytest.raises(ValueError, match="fact"):
        summarize([row], "DPT", ("T-P",))
    with pytest.raises(ValueError, match="method"):
        summarize([row], "DP", ("D-P",))
