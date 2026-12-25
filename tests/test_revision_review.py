"""Synthetic packet isolation, decision logging and post-choice checks."""

import hashlib
import json
from copy import deepcopy
from unittest.mock import Mock

import pytest
from benchmarks.local_editing import Record
from experiments.local_revision.review import decide, packet

ORIGINAL = "Confirm either shot by Friday."
EDIT = "Keep both options open by Friday."
TAIL = "\r\nUse Café Bleu."


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def _scan(text: str) -> Record:
    finding = {
        "line": 1,
        "column": 1,
        "end_line": 1,
        "end_column": 5,
        "severity": "info",
        "confidence": "high",
        "suggestion": "Advice on the edit",
        "message": "Scanner message",
    }
    return {
        "source_sha256": _hash(text),
        "policy": "business",
        "stdout": "\n".join(json.dumps(dict(finding, rule_id=k)) for k in ("X1", "X2")),
    }


@pytest.fixture
def case() -> Record:
    return {
        "id": "sample",
        "brief": {
            "id": "photo",
            "case_id": "sample",
            "audience": "photographer",
            "purpose": "confirm availability",
            "brief": "Request an update.",
            "facts": ["Reserve time for either shot by Friday."],
            "protected": ["Café Bleu"],
            "expected": "hidden answer",
        },
        "contract": {
            "version": 1,
            "brief_id": "photo",
            "literals": [{"text": "Café Bleu", "min_count": 1}],
            "facts": [
                {"id": "booking", "index": 0, "required": True, "actor": "hidden actor"}
            ],
        },
        "D": ORIGINAL + TAIL,
        "P": EDIT + TAIL,
        "scan": _scan(EDIT + TAIL),
        "profile": "business",
        "seconds": 300,
        "choices": ["hidden choice"],
    }


def _decision(case: Record, action: str = "accept", version: str = "P") -> Record:
    return {
        "action": action,
        "parent": version,
        "parent_sha256": _hash(case[version]),
        "reason": "The request now concerns availability.",
        "elapsed_seconds": None,
        "reviewer_type": "agent",
        "affected_facts": [0],
        "evidence": {
            "0": '"by Friday" remains the booking deadline.',
            "additions": "No new claims.",
        },
    }


def test_packet_isolation_and_grouping(case: Record) -> None:
    for arm in ("A", "F", "S"):
        page = packet(case, arm, "editor")
        for field in ("audience", "purpose", "brief"):
            assert case["brief"][field] in page
        assert "[0] Reserve time" in page
        assert "300 seconds" in page
        assert "-" + ORIGINAL in page
        assert "+" + EDIT in page
        for version in ("D", "P"):
            assert case[version] in page
            assert _hash(case[version]) in page
        assert "hidden" not in page
        assert ("Source checklist" in page) == (arm == "F")
        assert ("Scanner message" in page) == (arm == "S")
        if arm == "S":
            assert page.count("Line 1, column 1") == 1
            assert "X1" in page
            assert "X2" in page
            assert "Advice on the edit" in page


def test_missing_edit_retains_draft_and_assignment(case: Record) -> None:
    stale = _decision(case)
    case.update(P=None, scan=None)
    for arm in ("A", "F", "S"):
        page = packet(case, arm, "editor")
        assert "Edit P failed" in page
        assert case["D"] in page
        assert "Scanner findings" not in page
        assert ("Source checklist" in page) == (arm == "F")
        with pytest.raises(ValueError, match="parent"):
            decide(case, arm, "editor", stale, _scan)


@pytest.mark.parametrize(("action", "version"), [("accept", "P"), ("keep", "D")])
def test_accurate_choices_receive_identical_rechecks(
    case: Record, action: str, version: str
) -> None:
    case["D"] = EDIT + TAIL
    decision = _decision(case, action, version)
    rescan = Mock(side_effect=_scan)
    for arm in ("A", "F", "S"):
        result = decide(case, arm, "editor", decision, rescan)
        assert result["decision"] == decision
        assert result["disposition"] == "ready"
        assert result["text"] == case[version]
        assert result["text_sha256"] == _hash(case[version])
        assert result["scan"] == _scan(case[version])
        assert {o["version"] for o in result["report"]["observations"]} == {
            "D",
            "chosen",
        }
        rescan.assert_called_once_with(case[version])
        rescan.reset_mock()


def test_inaccurate_keep_and_missing_answers_remain_open(case: Record) -> None:
    choice = _decision(case, "keep", "D")
    for evidence in ({}, {"0": None}, {"0": '"on Saturday" is unchanged.'}):
        choice["evidence"] = evidence
        result = decide(case, "A", "editor", choice, _scan)
        assert result["disposition"] == "open"
        assert result["unresolved"] == ["0", "additions"]
        assert result["text"] == case["D"]


def test_repair_reconstructs_and_retains_unanswered_claim(case: Record) -> None:
    unchanged = deepcopy(case)
    choice = _decision(case, "repair", "D")
    choice["change"] = {
        "before": ORIGINAL,
        "after": "Confirm by Friday because sales rose.",
    }
    result = decide(case, "F", "editor", choice, _scan)
    assert case == unchanged
    log = result["decision"]
    repair = log["change"]
    rebuilt = case[log["parent"]].replace(repair["before"], repair["after"])
    assert _hash(rebuilt) == result["text_sha256"]
    assert result["text"] == rebuilt == repair["after"] + TAIL
    assert result["disposition"] == "open"
    assert "claim/0" in result["unresolved"]
    choice["claims"] = [{"id": "sales", "quote": "sales rose", "reason": "invented"}]
    assert "claim:sales" in decide(case, "F", "editor", choice, _scan)["unresolved"]
    choice["claims"][0]["quote"] = "sales fell"
    with pytest.raises(ValueError, match="passage evidence"):
        decide(case, "F", "editor", choice, _scan)


def test_source_citation_can_resolve_ambiguous_addition(case: Record) -> None:
    choice = _decision(case, "repair", "D")
    choice["change"] = {
        "before": ORIGINAL,
        "after": "Your deadline to reserve time for either shot is Friday.",
    }
    choice["evidence"]["additions"] = 'Deadline paraphrases "by Friday".'
    assert decide(case, "A", "editor", choice, _scan)["disposition"] == "ready"


def test_hard_failure_retains_exact_chosen_text(case: Record) -> None:
    choice = _decision(case, "repair", "P")
    choice["change"] = {"before": "Use Café Bleu.", "after": "Use another location."}
    result = decide(case, "S", "editor", choice, _scan)
    assert result["disposition"] == "blocked"
    assert result["hard_failures"] == ["literal/0"]
    assert result["text"] == EDIT + "\r\nUse another location."


@pytest.mark.parametrize(
    ("before", "after"),
    [
        ("both options", "time"),
        (EDIT, EDIT),
        (EDIT, "One. Two."),
        (EDIT, ""),
        (EDIT, "Missing boundary"),
        (EDIT + TAIL, "Rewritten."),
    ],
)
def test_reject_unbounded_repair(case: Record, before: str, after: str) -> None:
    choice = _decision(case, "repair")
    choice["change"] = {"before": before, "after": after}
    with pytest.raises(ValueError, match=r"repair|nonempty"):
        decide(case, "A", "editor", choice, _scan)


@pytest.mark.parametrize("action", ["refer", "timeout", "withdraw"])
def test_no_deliverable(case: Record, action: str) -> None:
    choice = _decision(case, action, "D")
    del choice["evidence"]
    if action == "refer":
        with pytest.raises(ValueError, match="question"):
            decide(case, "A", "editor", choice, _scan)
        choice["question"] = "Who confirms availability?"
    run = Mock()
    result = decide(case, "A", "editor", choice, run)
    run.assert_not_called()
    assert result["decision"] == choice
    assert result["text"] is result["text_sha256"] is None
    assert result["disposition"] == ("referred" if action == "refer" else action)


def test_reject_stale_parent_and_wrong_profile(case: Record) -> None:
    choice = _decision(case)
    case["profile"] = "general"
    with pytest.raises(ValueError, match="profile"):
        packet(case, "S", "editor")
    with pytest.raises(ValueError, match="profile"):
        decide(case, "S", "editor", choice, _scan)
    case["P"] += " "
    with pytest.raises(ValueError, match="parent"):
        decide(case, "S", "editor", choice, _scan)


def test_time_and_reviewer_type(case: Record) -> None:
    choice = _decision(case)
    choice["elapsed_seconds"] = 300
    with pytest.raises(ValueError, match="time"):
        decide(case, "A", "editor", choice, _scan)
    choice["reviewer_type"] = "human"
    assert decide(case, "A", "editor", choice, _scan)["disposition"] == "ready"
    choice["elapsed_seconds"] += 1
    assert decide(case, "A", "editor", choice, _scan)["disposition"] == "timeout"


def test_referral_retains_exact_claim_from_rejected_parent(case: Record) -> None:
    decision = _decision(case, "refer")
    decision.update(
        question="Did you mean either or both?",
        evidence={},
        claims=[{"id": "scope", "quote": "both options", "reason": "Check the scope."}],
    )
    result = decide(case, "S", "editor", decision, _scan)
    assert result["text"] is None
    assert "claim:scope" in result["unresolved"]
    decision["claims"][0]["quote"] = "another claim"
    with pytest.raises(ValueError, match="passage evidence"):
        decide(case, "S", "editor", decision, _scan)
