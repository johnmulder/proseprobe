"""Development pairs for the two independent style experiments."""

import pytest
from benchmarks.style_advisories import advisories

from proseprobe.rules.grammar import ParticipleChainsRule

SERIES_PAIRS = [
    (
        "The job involves writing reports, reviewing invoices, and to train interns.",
        "The job involves writing reports, reviewing invoices, and training interns.",
    ),
    (
        "The role includes packing boxes, printing labels and to load trucks.",
        "The role includes packing boxes, printing labels and loading trucks.",
    ),
    (
        "My shift means sorting letters, weighing parcels, and to answer calls.",
        "My shift means sorting letters, weighing parcels, and answering calls.",
    ),
    (
        "Setup requires creating folders, copying files, and to install plugins.",
        "Setup requires creating folders, copying files, and installing plugins.",
    ),
    (
        "The workshop covers testing links, checking images and to fix headings.",
        "The workshop covers testing links, checking images and fixing headings.",
    ),
    (
        "The survey involved counting birds, recording calls, and to map nests.",
        "The survey involved counting birds, recording calls, and mapping nests.",
    ),
]

OUTCOME_PAIRS = [
    (
        "The panel achieved a positive outcome in a timely manner.",
        "The panel awarded six grants by noon.",
    ),
    (
        "Our migration delivered a successful result in a timely manner.",
        "We moved every account before the site reopened.",
    ),
    (
        "The appeal produced a favorable outcome in a timely manner.",
        "The school reinstated my scholarship on Monday.",
    ),
    (
        "The street repairs yielded a positive result in a timely manner.",
        "Both lanes reopened before rush hour.",
    ),
    (
        "The test run produced a successful outcome in a timely manner.",
        "The test run finished in 18 seconds with no failures.",
    ),
    (
        "The cleanup achieved a favorable result in a timely manner.",
        "We cleared the trail by the end of the day.",
    ),
]


@pytest.mark.parametrize(("problem", "control"), SERIES_PAIRS)
def test_only_the_mismatched_item_gets_a_question(problem: str, control: str) -> None:
    [note] = advisories(problem)
    assert note["rule_id"] == "trial.series"
    assert note["line"] == 1
    assert note["column"] == problem.rindex("to ") + 1
    assert note["end_line"] is None
    assert note["end_column"] == len(problem)
    assert note["message"].endswith("?")
    assert note["suggestion"] is None
    assert not advisories(control)
    assert not ParticipleChainsRule().check(control, "draft.md")


@pytest.mark.parametrize(("problem", "control"), OUTCOME_PAIRS)
def test_outcome_never_supplies_an_unsupported_fact(problem: str, control: str) -> None:
    [note] = advisories(problem)
    assert note["rule_id"] == "trial.outcome"
    assert note["line"] == 1
    assert note["column"] == problem.index(" a ") + 2
    assert note["end_line"] is None
    assert note["end_column"] == len(problem)
    assert "What happened?" in note["message"]
    assert "brief" in note["message"]
    assert "grants" not in note["message"]
    assert note["suggestion"] is None
    assert not advisories(control)


def test_bare_examples_and_multiple_sentences() -> None:
    source = "writing reports, reviewing invoices, and to train interns. A positive outcome in a timely manner."
    first, second = advisories(source)
    assert first["rule_id"] == "trial.series"
    assert second["rule_id"] == "trial.outcome"
    assert first["column"] == source.index("to train") + 1
    assert second["column"] == source.index("A positive") + 1


@pytest.mark.parametrize(
    "source",
    [
        "I came to discuss writing reports, reviewing invoices, and to train interns.",
        "Writing reports, reviewing invoices, and to train interns we need a coach.",
        "The plan involves hiring Jones, training Webb, and to help Adams.",
        "The titles include Writing Reports, Reviewing Invoices, and To Train Interns.",
        "The job involves writing reports, reviewing invoices, and to train Pat.",
        "The report describes a positive outcome in a timely manner.",
        "Our goal is a positive outcome in a timely manner.",
        "We have not achieved a positive outcome in a timely manner.",
        "They haven\u2019t yet achieved a positive outcome in a timely manner.",
        "The program might have produced a positive result in a timely manner.",
        "Have we achieved a positive outcome in a timely manner?",
        "Did the program achieve a positive outcome in a timely manner?",
        "The panel achieved a positive outcome in a timely manner by funding all six grants.",
        "A positive outcome is defined as a change in status.",
        "A positive result on this test calls for another sample.",
    ],
)
def test_uncertain_structures_get_no_prompt(source: str) -> None:
    assert not advisories(source)


@pytest.mark.parametrize(
    "source",
    [
        "The job involves writing reports, `STOP` reviewing invoices, and to train interns.",
        "We achieved a positive `status` outcome in a timely manner.",
        "We achieved a positive  \noutcome in a timely manner.",
        "The job involves writing reports,\n\nreviewing invoices, and to train interns.",
        "- Writing reports, reviewing invoices,\n- and to train interns.",
        "# A positive outcome in a timely manner",
        "```\nThe panel achieved a positive outcome in a timely manner.\n```",
        "“The panel achieved a positive outcome in a timely manner. We agree.”",
        'He said, "Listen. The job involves writing reports, reviewing invoices, and to train interns."',
    ],
)
def test_boundaries_and_protected_prose(source: str) -> None:
    assert not advisories(source)


@pytest.mark.parametrize(
    ("filename", "prefix"), [("test.md", "> "), ("test.mdx", ""), ("test.py", "# ")]
)
def test_wrapped_coordinates(filename: str, prefix: str) -> None:
    source = (
        f"{prefix}The job involves writing reports, reviewing invoices, and to\r\n"
        f"{prefix}train interns. The panel achieved a positive\r\n"
        f"{prefix}outcome in a timely manner."
    )
    series, outcome = advisories(source, filename)
    for note, line, start, end in (
        (series, 1, "to", "train interns"),
        (outcome, 2, "a positive", "outcome in a timely manner"),
    ):
        assert note["line"] == line
        assert note["column"] == source.splitlines()[line - 1].index(start) + 1
        assert note["end_line"] == line + 1
        assert note["end_column"] == len(prefix + end) + 1
