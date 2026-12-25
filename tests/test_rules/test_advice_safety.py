"""Exercise advice in full sentences, including cases where detection still matters."""

import json
from dataclasses import replace
from pathlib import Path

import pytest

from proseprobe.config import Config
from proseprobe.core.baseline import Baseline
from proseprobe.core.policy import prepare_scan
from proseprobe.core.reporter import format_results
from proseprobe.rules.base import Rule
from proseprobe.rules.grammar import DoubleNegativeRule
from proseprobe.rules.vocab import (
    AIVocabularyRule,
    RedundantModifierRule,
    RedundantPairRule,
    VerboseVerbPhraseRule,
    WordyPhraseRule,
)


@pytest.mark.parametrize(
    ("source", "filename", "term"),
    [
        ("Use underscores to separate words in file names.", "guide.md", "underscores"),
        ("Replace spaces with underscores.", "guide.mdx", "underscores"),
        ("Use underscores that are visible.", "guide.md", "underscores"),
        ('"""Use underscores here."""', "guide.py", "underscores"),
        ("The dog\u2019s harness slipped.", "guide.md", "harness"),
        ("Check the wiring harness.", "guide.md", "harness"),
        ("The harness power cable failed.", "guide.md", "harness"),
        ("The harness fits.", "guide.md", "harness"),
        ("# The cloth is unraveling at the seam.", "guide.py", "unraveling"),
        ("Our plan is unraveling.", "guide.mdx", "unraveling"),
        ("A groundbreaking new calendar.", "guide.md", "groundbreaking"),
        ("> A groundbreaking\n> new calendar.", "guide.md", "groundbreaking"),
        ("A **groundbreaking** new calendar.", "guide.md", "groundbreaking"),
        ("A new, innovative calendar.", "guide.md", "innovative"),
    ],
)
def test_ambiguous_or_duplicate_vocabulary_keeps_only_the_finding(
    source: str, filename: str, term: str
) -> None:
    [issue] = AIVocabularyRule().check(source, filename)
    assert issue.message == f"Overused word: '{term}'"
    assert issue.suggestion is None
    assert (issue.line, issue.column, issue.end_column) == (
        1,
        source.index(term) + 1,
        source.index(term) + len(term) + 1,
    )


@pytest.mark.parametrize(
    ("rule", "source", "revised"),
    [
        (
            AIVocabularyRule(),
            "The report underscores the risk.",
            "The report shows the risk.",
        ),
        (AIVocabularyRule(), "We harness solar energy.", "We use solar energy."),
        (
            AIVocabularyRule(),
            "We are unraveling the mystery.",
            "We are explaining the mystery.",
        ),
        (AIVocabularyRule(), "A groundbreaking calendar.", "A new calendar."),
        (WordyPhraseRule(), "We have the ability to retry.", "We can retry."),
        (
            WordyPhraseRule(),
            "The system has the ability to retry.",
            "The system can retry.",
        ),
        (
            VerboseVerbPhraseRule(),
            "We made a decision to leave.",
            "We decided to leave.",
        ),
        (VerboseVerbPhraseRule(), "They provided an explanation.", "They explained."),
        (RedundantPairRule(), "Check each and every file.", "Check each file."),
        (
            RedundantModifierRule(),
            "They planned a joint collaboration.",
            "They planned a collaboration.",
        ),
        (
            DoubleNegativeRule(),
            "> A delay is not impossible.",
            "> A delay is possible.",
        ),
    ],
)
def test_usable_advice_fits_the_whole_sentence(
    rule: Rule, source: str, revised: str
) -> None:
    [issue] = rule.check(source, "guide.md")
    assert issue.suggestion
    assert issue.end_column
    assert (
        source[: issue.column - 1] + issue.suggestion + source[issue.end_column - 1 :]
        == revised
    )
    assert not rule.check(revised, "guide.md")


@pytest.mark.parametrize(
    ("source", "filename"),
    [
        ("We do not have the ability to retry.", "guide.md"),
        ("We do not yet have the ability to retry.", "guide.md"),
        ("We do not now have the ability to retry.", "guide.md"),
        ("We don't often have the ability to retry.", "guide.md"),
        ("We don't currently have the ability to retry.", "guide.mdx"),
        ("It doesn\u2019t have the ability to retry.", "guide.md"),
        ("We won\u2019t have the ability to retry.", "guide.md"),
        ("They did not always have the ability to retry.", "guide.md"),
        ("They may still have the ability to retry.", "guide.md"),
        ("Do you have the ability to retry?", "guide.md"),
        ("Do users have the ability to retry?", "guide.md"),
        ("Do your parents have the ability to retry?", "guide.md"),
        ("We do **not** have the ability to retry.", "guide.md"),
        ("> We do not\n> have the ability to retry.", "guide.md"),
        ("# We do not\n# yet have the ability to retry.", "guide.py"),
        ('"""You will not have the ability to retry."""', "guide.py"),
    ],
)
def test_can_would_leave_an_auxiliary(source: str, filename: str) -> None:
    [issue] = WordyPhraseRule().check(source, filename)
    assert issue.suggestion is None
    assert issue.message == "Wordy phrase: 'have the ability to'"
    assert (
        source.splitlines()[issue.line - 1][issue.column - 1 : issue.end_column - 1]
        == "have the ability to"
    )


@pytest.mark.parametrize(
    ("rule", "source"),
    [
        (VerboseVerbPhraseRule(), "We provided an explanation for the delay."),
        (VerboseVerbPhraseRule(), "Please provide an explanation\nabout your role."),
        (VerboseVerbPhraseRule(), "She conducted an analysis of the samples."),
        (VerboseVerbPhraseRule(), "She conducted an analysis **of** the samples."),
        (VerboseVerbPhraseRule(), "They conduct an analysis into the causes."),
        (RedundantPairRule(), 'The notice reads "each and every record".'),
        (RedundantModifierRule(), "It was an unexpected surprise."),
    ],
)
def test_advice_would_change_a_quote_or_leave_a_stray_word(
    rule: Rule, source: str
) -> None:
    [issue] = rule.check(source, "guide.md")
    assert issue.suggestion is None


@pytest.mark.parametrize(
    ("source", "filename"),
    [
        (
            'He said, "Wait. A delay is not impossible." A delay is not impossible.',
            "guide.md",
        ),
        ("> “A delay is not\n> impossible.” A delay is not impossible.", "guide.mdx"),
        ("# 'A delay is not impossible.' A delay is not impossible.", "guide.py"),
    ],
)
def test_double_negative_protects_only_quoted_words(source: str, filename: str) -> None:
    quoted, free = DoubleNegativeRule().check(source, filename)
    assert quoted.message == free.message == "Double negative: 'not impossible'"
    assert quoted.suggestion is None
    assert free.suggestion == "possible"


@pytest.mark.parametrize(
    "source",
    [
        "A delay is not impossible, but the risk is small.",
        "A delay may be not uncommon.",
        "A delay is not unlikely, though the estimate is uncertain.",
    ],
)
def test_qualified_double_negative_invites_review(source: str) -> None:
    [issue] = DoubleNegativeRule().check(source, "guide.md")
    assert issue.suggestion
    assert issue.suggestion.endswith("?")
    assert "certainty" in issue.suggestion


@pytest.mark.parametrize("output", ["text", "json", "jsonl", "sarif"])
def test_unsafe_advice_is_absent_in_every_reporter(output: str) -> None:
    path = Path("guide.md")
    content = "Use underscores.\n<!-- proseprobe-ignore-next-line V001 -->\nWe harness energy."
    _, linter, _ = prepare_scan(Config(), select="V001")
    [issue] = linter.check_content(content, path)
    report = format_results({path: [issue]}, output)
    if output == "sarif":
        report = json.dumps(json.loads(report)["runs"][0]["results"])
    assert "underscores" in report
    assert "shows" not in report
    assert "harness" not in report


@pytest.mark.parametrize("version", [1, 2])
def test_advice_change_only_invalidates_message_based_baseline(
    tmp_path: Path, version: int
) -> None:
    source = "Use underscores."
    path = tmp_path / "guide.md"
    path.write_text(source)
    [current] = AIVocabularyRule().check(source, path.name)
    old = replace(
        current,
        message="Overused word: 'underscores' → consider 'shows'",
        suggestion="shows",
    )
    baseline = Baseline(tmp_path / "baseline.json")
    if version == 1:
        fingerprint = baseline._compute_legacy_fingerprint(old, path, source, tmp_path)
        baseline.baseline_path.write_text(
            json.dumps({"version": "1.0", "fingerprints": [fingerprint]})
        )
    else:
        baseline.add_issue(old, path, source, tmp_path)
        baseline.save()
    before = baseline.baseline_path.read_bytes()
    assert baseline.load()
    counts = baseline.compare({path: [current]}, tmp_path)
    assert (counts.active_count, counts.stale_count, counts.new_count) == (
        (0, 1, 1) if version == 1 else (1, 0, 0)
    )
    assert baseline.baseline_path.read_bytes() == before
