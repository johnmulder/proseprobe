"""Actor, action and literal evidence for the single-sentence experiment."""

import pytest
from benchmarks.buried_actions import action_prompts

from proseprobe.rules.grammar import NominalizationOverloadRule


@pytest.mark.parametrize(
    ("clause", "noun", "actor", "action", "example"),
    [
        (
            "An inspection of the roof was conducted by Maya",
            "inspection",
            "Maya",
            "inspected",
            "Maya inspected the roof",
        ),
        (
            "The review of the bids was carried out by the City Council",
            "review",
            "the City Council",
            "reviewed",
            "The City Council reviewed the bids",
        ),
        (
            "An evaluation of the program was performed by Mia Lee Palmer",
            "evaluation",
            "Mia Lee Palmer",
            "evaluated",
            "Mia Lee Palmer evaluated the program",
        ),
        (
            "Maya conducted an analysis of the samples",
            "analysis",
            "Maya",
            "analyzed",
            "Maya analyzed the samples",
        ),
        (
            "The inspector performed an examination of the bridge",
            "examination",
            "The inspector",
            "examined",
            "The inspector examined the bridge",
        ),
        (
            "A decision was made by the board",
            "decision",
            "the board",
            "decided",
            "The board decided",
        ),
        (
            "The decision was reached by the board to close the pool",
            "decision",
            "the board",
            "decided",
            "The board decided to close the pool",
        ),
        (
            "Maya made a decision to wait",
            "decision",
            "Maya",
            "decided",
            "Maya decided to wait",
        ),
    ],
)
def test_prompt_marks_only_the_noun(
    clause: str, noun: str, actor: str, action: str, example: str
) -> None:
    text = f"Work began. {clause}."
    [prompt] = action_prompts(text, facts=(example + ".",))
    assert prompt["rule_id"] == "trial.action"
    assert prompt["line"] == 1
    assert prompt["column"] == text.index(noun) + 1
    assert prompt["end_line"] is None
    assert prompt["end_column"] == prompt["column"] + len(noun)
    assert prompt["actor"] == actor
    assert prompt["action"] == action
    assert prompt["evidence"] == clause
    assert prompt["suggestion"] is None
    assert prompt["message"] == f"Consider whether “{example}” fits here"
    assert not NominalizationOverloadRule().check(text, "draft.md")
    assert not action_prompts(example)


@pytest.mark.parametrize(
    "text",
    [
        "An inspection of the roof was conducted.",
        "A review of the bids was requested by Maya.",
        "It has been decided that the pool will close.",
        "A decision was made by Friday.",
        "A decision was made by the deadline.",
        "A decision was made by January Jones.",
        "A decision was made by Anonymous.",
        "A decision was made by Them.",
        "An inspection of the roof was conducted by Hand.",
        "An inspection of the roof was conducted by someone.",
        "An inspection of the roof was conducted by Maya or Lee.",
        "A decision was made by the board not to close the pool.",
        "The board made a decision to never reopen.",
        "Maya has conducted an analysis of the samples.",
        "Maya may have conducted an analysis of the samples.",
        "An inspection of the roof was not conducted by Maya.",
        "An inspection of the roof was conducted by Maya?",
        "If a decision was made by the board, tell me.",
        "The application of record was reviewed by Maya.",
        "The board approved an inspection. The inspection of the roof was conducted by Maya.",
        "“Work began. A decision was made by the board. We left.”",
        "> A decision was made by the board.",
        "# A decision was made by the board.",
        "## Examples\n\nA decision was made by the board.",
        "```\nA decision was made by the board.\n```",
        "A decision was `not` made by the board.",
        "A decision was made by `Maya`.",
        "A decision was made  \nby the board.",
        "A decision was made\n\nby the board.",
    ],
)
def test_leave_ambiguous_or_protected_prose_alone(text: str) -> None:
    assert not action_prompts(
        text, facts=("Maya inspected the roof.", "Maya reviewed the bids.")
    )


@pytest.mark.parametrize("name", ["Thanksgiving", "Zoom", "Maya"])
def test_bare_by_phrase_alone_does_not_establish_agency(name: str) -> None:
    text = f"An inspection of the bridge was conducted by {name}."
    assert not action_prompts(text)
    assert not action_prompts(text, facts=(f"{name} inspected the roof.",))
    assert not action_prompts(
        text, facts=(f"{name} inspected the bridge only in a simulation.",)
    )


def test_brief_can_confirm_the_actor_without_giving_the_rewrite() -> None:
    text = "An inspection of the bridge was conducted by Maya."
    fact = "Maya performed an inspection of the bridge."
    [prompt] = action_prompts(text, facts=(fact,))
    assert prompt["support"] == fact
    assert "Maya inspected the bridge" in prompt["message"]


def test_methods_and_topic_exceptions_end_at_scope_boundaries() -> None:
    text = (
        "Materials and methods\n---------------------\n\n### Samples\n\n"
        "An analysis of the samples was performed by Mia.\n\n"
        "## Results\n\nThe next step was an inspection.\n\n"
        "An inspection of the roof was conducted by Maya."
    )
    [prompt] = action_prompts(
        text, facts=("Mia analyzed the samples.", "Maya inspected the roof.")
    )
    assert prompt["actor"] == "Maya"


@pytest.mark.parametrize(("filename", "prefix"), [("draft.md", ""), ("draft.py", "# ")])
def test_wrapped_evidence_is_literal(filename: str, prefix: str) -> None:
    clause = (
        f"An\r\n{prefix}inspection of the roof was conducted\r\n{prefix}by Maya Lee"
    )
    [prompt] = action_prompts(
        prefix + clause, filename, facts=("Maya Lee inspected the roof.",)
    )
    assert prompt["line"] == 2
    assert prompt["column"] == len(prefix) + 1
    assert prompt["end_column"] == len(prefix + "inspection") + 1
    assert prompt["evidence"] == clause
    assert prompt["actor"] == "Maya Lee"
    assert "Maya Lee inspected the roof" in prompt["message"]
