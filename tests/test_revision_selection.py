"""Synthetic selection tests independent of any model output and private brief."""

from __future__ import annotations

import hashlib
from copy import deepcopy

import pytest
from benchmarks.evaluation_identity import diagnostic_sha256
from benchmarks.local_editing import Record, digest
from experiments.local_revision.selective import selection
from experiments.local_revision.selective.selection import select, windows

from proseprobe.profiles import PROFILES


def _case(draft: str, value: str = "£36", kind: str = "currency") -> Record:
    return {
        "id": "case",
        "brief": {
            "id": "notice",
            "case_id": "case",
            "purpose": "Explain the fee",
            "audience": "Guests",
            "brief": "Write a notice.",
            "facts": [f"The deposit is {value}."],
            "protected": [],
        },
        "contract": {
            "brief_id": "notice",
            "version": 1,
            "facts": [{"id": "fee", "index": 0, "required": True, "values": [value]}],
            "literals": [],
        },
        "profile": "general",
        "D": draft,
        "anchors": [
            {"fact_id": "fee", "anchor": "deposit", "value": value, "kind": kind}
        ],
    }


def test_localized_source_conflict_binds_raw_bytes_and_excludes_other_edits() -> None:
    prefix = "Élodie paid.\r\n\r\n"
    sentence = "The deposit\r\nis £63."
    draft = prefix + sentence + "\r\nThanks.\r\n"
    case = _case(draft)
    original = deepcopy(case)
    decision = select(case, "source")
    assert case == original
    assert select({**case, "P": "The deposit is £36."}, "source") == decision
    assert decision["excluded"] == []
    target = decision["target"]
    assert target["sentence"] == sentence
    assert target["start"] == len(prefix.encode())
    assert target["end"] == len((prefix + sentence).encode())
    assert target["parent_sha256"] == hashlib.sha256(draft.encode()).hexdigest()
    assert target["slice_sha256"] == hashlib.sha256(sentence.encode()).hexdigest()
    assert target["id"] == digest({k: v for k, v in target.items() if k != "id"})
    for field, expected in (("anchor_span", "deposit"), ("value_span", "£63")):
        left, right = target[field]
        assert draft.encode()[left:right].decode() == expected
        assert expected in target["objective"]
    assert "£36" in target["objective"]
    assert "fee" not in target["objective"]


@pytest.mark.parametrize(
    ("value", "kind", "wrong", "equivalent"),
    [
        ("£36", "currency", "£63", "£36.00"),
        ("45%", "percent", "54%", "45.0%"),
        ("1,200", "count", "120", "1200"),
    ],
)
def test_value_types_and_equivalent_spellings(
    value: str, kind: str, wrong: str, equivalent: str
) -> None:
    case = _case(f"The deposit is {wrong}.", value, kind)
    assert select(case, "source")["target"]["observed"] == wrong
    for correct in [value, equivalent]:
        case["D"] = f"The deposit is {correct}."
        decision = select(case, "source")
        assert decision["target"] is None
        assert decision["excluded"][0]["reason"] == "no-conflict"


@pytest.mark.parametrize(
    "draft",
    [
        "Pay £63.",
        "The deposits are £63.",
        "Deposit £63. Pay the deposit.",
        "This is a deposit. Pay £63.",
        "The deposit is £63 or £36.",
        "The deposit is £63 for 2 tickets.",
        "The deposit is €63.",
        "The deposit is 63.",
        "The deposit is £63. Other fees total £36.",
        "The deposit is £63.50.00.",
        "The deposit is £63k.",
        "The deposit is £63 to £64.",
    ],
)
def test_uncertain_localization_abstains(draft: str) -> None:
    result = select(_case(draft), "source")
    assert result["target"] is None
    assert result["excluded"]


@pytest.mark.parametrize(
    "value", ["45%", "45 percent", "45 %", "45.5", "£45", "£ 45", "4:55", "4/5", "-45"]
)
def test_count_does_not_select_other_types(value: str) -> None:
    case = _case(f"The deposit is {value}.", "36", "count")
    assert select(case, "source")["target"] is None


@pytest.mark.parametrize(
    "change",
    [
        {"fact_id": "other"},
        {"anchor": "balance"},
        {"anchor": "pos"},
        {"anchor": "£36"},
        {"kind": "count"},
        {"kind": "time"},
        {"value": "£3"},
        {"extra": True},
    ],
)
def test_anchor_must_be_bound_to_typed_fact(change: Record) -> None:
    case = _case("The deposit is £63.")
    case["anchors"][0].update(change)
    with pytest.raises(ValueError, match="anchor"):
        select(case, "source")


def test_reject_undeclared_anchor_repetition_and_duplicate_designations() -> None:
    case = _case("The deposit is £63.")
    with pytest.raises(ValueError, match="anchor"):
        select({**case, "anchors": case["anchors"] * 2}, "source")
    with pytest.raises(ValueError, match="repetition"):
        select({**case, "repetition": ["Invented"]}, "source")
    case["contract"]["facts"][0]["values"] = []
    with pytest.raises(ValueError, match="anchor"):
        select(case, "source")


def test_multiple_conflicts_or_missing_required_fact_defer_to_reviewer() -> None:
    case = _case("The deposit is £63. The balance is £17.")
    case["brief"]["facts"].append("The balance is £71.")
    case["contract"]["facts"].append(
        {"id": "rest", "index": 1, "values": ["£71"], "required": True}
    )
    case["anchors"].append(
        {"fact_id": "rest", "anchor": "balance", "kind": "currency", "value": "£71"}
    )
    result = select(case, "source")
    assert result["target"] is None
    assert [row["reason"] for row in result["excluded"]] == ["competing-risks"] * 2
    case["D"] = "The deposit is £63. The balance is £71."
    assert select(case, "source")["target"]["fact_id"] == "fee"
    case["D"] = "The deposit is £63."
    case["anchors"].pop()
    assert select(case, "source")["target"] is None


@pytest.mark.parametrize(
    ("draft", "reason"),
    [
        ("# The deposit is £63.", "heading"),
        ("- The deposit is £63.", "list_item"),
        ("> The deposit is £63.", "blockquote"),
        ("## Examples\n\n### Policy\n\nThe deposit is £63.", "example"),
        ("Example: The deposit is £63.", "example"),
        ("The deposit in `code` is £63.", "masked"),
        ("I ran. `Pay` the deposit of £63.", "masked"),
        ("The [deposit](fee) is £63.", "masked"),
        ("The deposit is **£63**.", "markup"),
        ("The deposit is  \r\n£63.", "markup"),
        ("The deposit is £63, says “Mo”.", "protected"),
        ("The deposit is £63, see https://example.org.", "protected"),
        (
            "<!-- proseprobe-ignore-next-line V009 -->\nThe deposit is £63.",
            "suppressed",
        ),
        ("The deposit is £63", "incomplete"),
        ("~~~\nThe deposit is £63.\n~~~", "unmapped"),
    ],
)
def test_whole_sentence_protection(draft: str, reason: str) -> None:
    result = select(_case(draft), "source")
    assert result["target"] is None
    assert reason in {r["reason"] for r in result["excluded"]}


@pytest.mark.parametrize("policy", ["economy", "modifiers", "source"])
def test_global_hard_failures_exclude_but_preferences_do_not(policy: str) -> None:
    case = _case(
        "The deposit is £63. A new city council review panel met in order to pay."
    )
    case["contract"]["words"] = {"min": 50, "max": 85, "required": True}
    assert select(case, policy)["target"] is None
    case["contract"]["words"]["required"] = False
    assert select(case, policy)["target"]


@pytest.mark.parametrize("profile", sorted(PROFILES))
def test_economy_scan_selects_only_requested_rules_across_profiles(
    profile: str,
) -> None:
    draft = "Élodie left. We work in\r\norder to pay. We repeat again."
    case = {**_case(draft), "profile": profile}
    decision = select(case, "economy")
    assert {f["rule_id"] for f in decision["findings"]} == {"V009", "V010"}
    target = decision["target"]
    assert target["rules"] == ["V009"]
    assert target["sentence"] == "We work in\r\norder to pay."
    a, b = target["span"]
    assert draft.encode()[a:b] == b"in\r\norder to"
    assert decision["excluded"][0]["rules"] == ["V010"]
    assert select(case, "modifiers")["target"] is None


def test_declared_repetition_literals_and_suppression_protect_complete_windows() -> (
    None
):
    draft = (
        "Wait here in order to pay.\n\n<!-- proseprobe-ignore-next-line G -->\nWe repeat again. "
        "We merge together.\n\nSit in order to rest. We revert back."
    )
    case = _case(draft)
    case["brief"]["brief"] += " Repeat Wait here."
    case["repetition"] = ["Wait here"]
    case["brief"]["protected"] = ["rest"]
    case["contract"]["literals"] = [{"text": "rest", "min_count": 1}]
    assert [w["reason"] for w in windows(case, draft)] == [
        "protected",
        "suppressed",
        "suppressed",
        "protected",
        None,
    ]
    decision = select(case, "economy")
    assert decision["target"]["sentence"] == "We revert back."
    assert len(decision["excluded"]) == 4


def test_withheld_economy_suggestion_is_not_replaced() -> None:
    result = select(_case("We may have the ability to help."), "economy")
    assert result["target"] is None
    assert result["excluded"][0]["reason"] == "withheld"
    assert result["findings"][0]["suggestion"] is None


def test_independent_modifiers_selects_first_eligible_phrase() -> None:
    case = _case(
        "We repeat again. A new city council review panel met. A new city council review panel met."
    )
    result = select(case, "modifiers")
    assert len(result["findings"]) == 2
    assert result["target"]["rules"] == ["trial.modifiers"]
    assert result["target"]["start"] == len("We repeat again. ")
    assert result["excluded"][0]["reason"] == "later"
    assert select(case, "economy")["target"]["rules"] == ["V010"]


def test_overlaps_and_summaries_preserve_diagnostic_ids(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def finding(column: int, end: int | None, rule: str) -> Record:
        return {
            "line": 1,
            "column": column,
            "end_line": None,
            "end_column": end,
            "rule_id": rule,
            "suggestion": "test",
        }

    rows = [
        finding(5, 11, "V010"),
        finding(2, None, "V009"),
        finding(1, 7, "V010"),
        finding(1, 4, "V009"),
        finding(9, 14, "V009"),
        finding(16, 99, "V010"),
    ]
    monkeypatch.setattr(selection, "_findings", lambda *_: rows)
    result = select(_case("We repeat again."), "economy")
    assert result["target"]["hashes"] == [
        diagnostic_sha256(rows[i]) for i in [3, 2, 0, 4]
    ]
    assert result["target"]["span"] == [0, 13]
    assert [r["reason"] for r in result["excluded"]] == ["summary", "unmapped"]
