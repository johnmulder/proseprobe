"""Reviewer evidence, modifier boundaries and protected names in sentence trials."""

import json
from copy import deepcopy

import pytest
from benchmarks.local_editing import Record
from experiments.local_revision.archive import raw
from experiments.local_revision.outcomes.targets import apply, claim, modifiers, options
from experiments.local_revision.selective import patch, selection

STACK = "Check the reference image layer selection status."
INTRO = "Choose Reference."
CLAIM = "Lee plans to post it tomorrow for free."


def _case(draft: str, name: str = "Reference") -> Record:
    return {
        "D": draft,
        "profile": "general",
        "seed": 681,
        "model": "local",
        "brief": {
            "id": "notice",
            "case_id": "trial",
            "audience": "Staff",
            "purpose": "Explain the next step.",
            "brief": "Write a short note.",
            "facts": ["Lee plans to post it tomorrow."],
            "protected": [name],
        },
        "contract": {
            "version": 1,
            "brief_id": "notice",
            "facts": [{"id": "plan", "index": 0, "required": True}],
            "literals": [{"text": name, "min_count": 1}],
        },
    }


def _choice(case: Record, quote: str = "for free") -> Record:
    return {
        "action": "repair",
        "sentence_id": next(iter(options(case))),
        "quote": quote,
        "reason": "Private assessment of the extra charge.",
    }


def _reply(text: str) -> str:
    return json.dumps({"action": "replace", "text": text})


def test_review_locations_disambiguate_identical_sentences_and_bind_utf8_bytes() -> (
    None
):
    prefix = INTRO + " Café costs £3.\r\n\r\n" + CLAIM + " "
    sentence = "Lee plans to post it tomorrow for free."
    case = _case(prefix + sentence)
    first = deepcopy(case)
    ids = options(case)
    assert list(ids.values()) == ["Café costs £3.", CLAIM, sentence]
    choice = {**_choice(case), "sentence_id": list(ids)[-1]}
    plan = claim(case, choice)
    assert case == first
    assert plan["excluded"][0]["reason"] == "protected"
    target = plan["target"]
    assert target["start"] == len(prefix.encode())
    a, b = target["span"]
    assert case["D"].encode()[a:b] == b"for free"
    assert a > len(prefix.encode())
    for label in ("L", "W"):
        prompt = patch.request(case, {}, target, label)["prompt"]
        assert choice["reason"] not in prompt
        assert choice["sentence_id"] not in prompt
        assert "for free" in json.loads(prompt.split("\n\n")[1])["objective"]
    revision = "Lee plans to post it tomorrow."
    assert apply(case, target, "L", _reply(revision))["text"] == prefix + revision
    with pytest.raises(ValueError, match="stale"):
        claim(case | {"D": case["D"] + " "}, choice)
    case["brief"]["facts"][0] = "Lee will send it for free."
    with pytest.raises(ValueError, match="stale"):
        claim(case, choice)


@pytest.mark.parametrize("action", ["keep", "review"])
def test_no_target_for_restraint_or_unlocated_claim(action: str) -> None:
    case = _case(INTRO + " " + CLAIM)
    plan = claim(case, {"action": action, "reason": "No specific local change."})
    assert plan["target"] is None
    assert plan["excluded"][-1] == {"reason": action}


@pytest.mark.parametrize(
    "change",
    [
        {"reason": "  "},
        {"reason": 7},
        {"action": "review"},
        {"action": "invent"},
        {"start": 0},
        {"sentence_id": "stale"},
        {"quote": "FREE"},
        {"quote": "."},
        {"quote": "  "},
        {"quote": "free"},
        {"quote": "aa"},
    ],
)
def test_malformed_or_ambiguous_claim_fails_import(change: Record) -> None:
    case = _case(INTRO + " It is free because aaa is free.")
    with pytest.raises(ValueError, match=r"claim|stale"):
        claim(case, _choice(case) | change)


@pytest.mark.parametrize(
    "text",
    [
        "# A title",
        "Read `code` here.",
        "- A list item.",
        "We said “hello” to each other.",
        "<!-- proseprobe-ignore-next-line V009 -->\nIgnore this sentence.",
    ],
)
def test_protected_content_never_appears_in_choices(text: str) -> None:
    case = _case(INTRO + "\n\n" + text)
    assert options(case) == {}


def test_nonlength_failures_and_missing_drafts_block_both_policies() -> None:
    case = _case(STACK)
    assert options(case) == {}
    assert modifiers(case)["hard_failures"] == ["literal/0"]
    case["D"] = None
    assert options(case) == {}
    assert modifiers(case)["excluded"] == [{"reason": "missing-draft"}]
    case["D"] = "```\nReference\n```"
    assert options(case) == {}
    assert modifiers(case)["excluded"] == [{"reason": "no-sentence"}]


def test_local_repair_does_not_hide_length_failures() -> None:
    case = _case(INTRO + " " + CLAIM + " " + STACK)
    case["contract"]["words"] = {"min": 50, "max": 80, "required": True}
    for plan in (claim(case, _choice(case)), modifiers(case)):
        assert plan["hard_failures"] == ["words"]
        assert plan["target"]
        changed = apply(case, plan["target"], "L", _reply("We can do this."))
        assert changed["status"] == "replace"
        assert changed["hard_failures"] == ["words"]


@pytest.mark.parametrize(
    "phrase",
    [
        "the book cart across several separate aisles",
        "a single image onto another screen",
        "my own faint reflection staring back",
        "the main notice outside city hall",
    ],
)
def test_filter_modifier_boundaries_before_selecting_next_group(phrase: str) -> None:
    case = _case(f"{INTRO} Check {phrase}. {STACK} {STACK}")
    old = selection.select(case, "modifiers")
    plan = modifiers(case)
    assert plan["findings"] == old["findings"]
    assert plan["target"]["start"] == case["D"].index(STACK)
    assert plan["excluded"][-1]["reason"] == "later"
    assert old["target"]["sentence"] == f"Check {phrase}."
    assert plan["excluded"][0]["reason"] == "doubtful-modifiers"
    assert plan["excluded"][0]["hashes"] == old["target"]["hashes"]


def test_unaffected_modifier_target_and_no_match_preserve_prior_behavior() -> None:
    case = _case(INTRO + " " + STACK)
    assert modifiers(case)["target"] == selection.select(case, "modifiers")["target"]
    assert modifiers(_case(INTRO))["excluded"] == [{"reason": "no-finding"}]


def test_allow_one_new_name_in_another_unprotected_sentence() -> None:
    prefix, suffix = INTRO + "\r\n\r\n", " It should be active."
    case = _case(prefix + STACK + suffix)
    case["contract"]["literals"][0]["max_count"] = 2
    first = deepcopy(case)
    target = modifiers(case)["target"]
    text = "Check that you selected Reference."
    answer = _reply(text)
    assert patch.apply(case, target, "L", answer)["status"] == "rejected"
    result = apply(case, target, "L", answer)
    assert case == first
    assert result["status"] == "replace"
    assert result["text"] == prefix + text + suffix
    assert result["text_sha256"] == raw(result["text"].encode())
    assert result["hard_failures"] == []
    literals = [r for r in result["report"]["observations"] if r["kind"] == "literal"]
    assert [r["observed"] for r in literals] == [1, 2]
    assert result["references"][-1]["previous"] == text
    with pytest.raises(ValueError, match="stale"):
        apply(case | {"D": "x" + case["D"]}, target, "L", answer)


@pytest.mark.parametrize(
    "text",
    [
        "Read ReferenceManual.",
        "Read Reference and Reference.",
        "Read “Reference” now.",
        "Read Reference. Stop.",
        "Check Reference in `code`.",
        "Check Reference and repeat this.",
    ],
)
def test_name_exception_never_disables_other_protections(text: str) -> None:
    case = _case(INTRO + " " + STACK)
    case["brief"]["brief"] += " Please repeat this."
    case["repetition"] = ["repeat this"]
    result = apply(case, modifiers(case)["target"], "L", _reply(text))
    assert result["status"] == "rejected"
    assert result["text"] is None


def test_name_exception_requires_available_count_and_no_declared_repetition() -> None:
    case = _case(INTRO + " " + STACK)
    target = modifiers(case)["target"]
    answer = _reply("Choose Reference again.")
    case["contract"]["literals"][0]["max_count"] = 1
    assert apply(case, target, "L", answer)["status"] == "rejected"
    case["contract"]["literals"][0]["max_count"] = 2
    case["repetition"] = ["Reference"]
    assert apply(case, target, "L", answer)["status"] == "rejected"
