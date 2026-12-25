"""Check initialism questions against scoped, source-mapped prose."""

import pytest
from benchmarks.first_use import term_questions


def test_ask_just_once_per_term_in_source_order() -> None:
    text = "Use the QBR to set the ARR target.\n\nARR depends on the next QBR."
    prompts = term_questions(text)
    assert [p["term"] for p in prompts] == ["QBR", "ARR"]
    assert [p["column"] for p in prompts] == [9, 24]
    for p in prompts:
        assert p["rule_id"] == "trial.terms"
        assert p["line"] == 1
        assert p["end_line"] is None
        assert text[p["column"] - 1 : p["end_column"] - 1] == p["term"]
        assert p["evidence"] == p["term"]
        assert p["message"] == f"Can the brief explain {p['term']}?"
        assert p["suggestion"] is None
    assert [p["term"] for p in term_questions(text, ("arr",))] == ["QBR"]
    assert not term_questions(text, ("QBR", "ARR"))


@pytest.mark.parametrize(
    ("definition", "term"),
    [
        ("Quarterly Business Review (QBR)", "QBR"),
        ("annual recurring revenue (ARR)", "ARR"),
        ("QBR (quarterly business review)", "QBR"),
        ("QBR stands for quarterly business review", "QBR"),
        ("RPL stands for the Reading Partners List", "RPL"),
        ("RPL means the reading partners list", "RPL"),
        ("ARR means annual recurring revenue", "ARR"),
        ("Total cost of ownership (TCO)", "TCO"),
        ("Service-level agreement (SLA)", "SLA"),
        ("The key performance indicators (KPIs)", "KPI"),
        ("## QUARTERLY BUSINESS REVIEW (QBR)", "QBR"),
        ("Quarterly business\r\nreview (QBR)", "QBR"),
        ("QBR (quarterly business\nreview)", "QBR"),
    ],
)
def test_definition_covers_later_paragraphs(definition: str, term: str) -> None:
    assert not term_questions(f"{definition}.\n\nSee the {term}.")


@pytest.mark.parametrize(
    "text",
    [
        "Check the ARR. Annual recurring revenue (ARR) rose.",
        "Annual\n\nrecurring revenue (ARR) rose.",
        "Annual  \nrecurring revenue (ARR) rose.",
        "Annual `one` recurring revenue (ARR) rose.",
        "Annual recurring revenue. (ARR) rose.",
        "Quarterly business review (ARR) ended.",
        "Use ARR (revised last year).",
        "Use ARR (annual recurring revenue was lower).",
    ],
)
def test_avoid_false_or_retroactive_definitions(text: str) -> None:
    [prompt] = term_questions(text)
    assert prompt["term"] == "ARR"
    assert prompt["line"] == text[: text.index("ARR")].count("\n") + 1
    assert prompt["column"] == len(text[: text.index("ARR")].split("\n")[-1]) + 1


@pytest.mark.parametrize(
    "protected",
    [
        "Read `QBR`.",
        "[QBR](https://example.org/ARR)",
        "https://example.org/QBR",
        "> Quarterly business review (QBR).",
        "“Quarterly business review (QBR).”",
        "He said, 'Read this. Check QBR.'",
        "~~~\nQBR = 1\n~~~",
        "## Examples\n\nUse QBR.\n\n## Report",
    ],
)
def test_protected_text_does_not_consume_first_use(protected: str) -> None:
    text = f"{protected}\n\nCheck QBR today."
    [prompt] = term_questions(text)
    assert prompt["term"] == "QBR"
    assert prompt["line"] == text.count("\n") + 1
    assert prompt["column"] == 7


def test_units_identifiers_and_established_terms() -> None:
    assert not term_questions(
        "Copy a 20 MB PDF to the USB drive. Check the URL at noon UTC. "
        "The gauge reads 45 PSI. Read ARR_RATE or QBR2025. KEEP THIS COPY."
    )


def test_plural_shares_a_first_use_with_the_singular() -> None:
    text = "Check the\n  KPIs and the final KPI."
    [prompt] = term_questions(text)
    assert prompt["term"] == "KPI"
    assert prompt["evidence"] == "KPIs"
    assert (prompt["line"], prompt["column"], prompt["end_column"]) == (2, 3, 7)


def test_python_prose_scopes_have_independent_terms() -> None:
    text = '''def first():
    """Quarterly business review (QBR).

    Open QBR.
    """
    QBR = 0

def second():
    """Open QBR. Check QBR."""
    # Quarterly business
    # review (QBR).
    # Use QBR.
    return QBR
'''
    [prompt] = term_questions(text, filename="report.py")
    assert prompt["term"] == "QBR"
    assert (prompt["line"], prompt["column"], prompt["end_column"]) == (9, 13, 16)
