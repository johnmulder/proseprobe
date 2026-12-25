"""Development pairs for mechanical findings and their source boundaries."""

import pytest

from proseprobe.rules.base import Rule
from proseprobe.rules.grammar import (
    ExcessiveHedgingRule,
    FalseSuspenseTransitionRule,
    NominalizationOverloadRule,
    ParticipleChainsRule,
    PassiveVoiceOveruseRule,
    PedagogicalVoiceRule,
)
from proseprobe.rules.struct import NegativeParallelismRule, SignpostedConclusionRule
from proseprobe.rules.vocab import CollaborativePhrasesRule


def spans(
    rule: Rule, source: str, filename: str = "case.md"
) -> list[tuple[int, int, int | None, int | None]]:
    return [
        (issue.line, issue.column, issue.end_line, issue.end_column)
        for issue in rule.check(source, filename)
    ]


@pytest.mark.parametrize("filename", ["case.md", "case.mdx", "case.py"])
def test_hedges_are_whole_words_and_preserve_the_modal(filename: str) -> None:
    text = "It was impossibly cold. It may possibly thaw."
    if filename.endswith(".py"):
        text = "# " + text
    [issue] = ExcessiveHedgingRule().check(text, filename)
    assert text[issue.column - 1 : issue.end_column - 1] == "may possibly"
    assert issue.suggestion == "may"
    assert (
        ExcessiveHedgingRule().check("Possibly2, xperhaps, inarguably.", "d.md") == []
    )


@pytest.mark.parametrize(
    "text",
    [
        "The credit is worth noting.",
        "Someone might argue the reverse.",
        "It is worth noting2.",
    ],
)
def test_hedging_phrases_need_whole_words(text: str) -> None:
    assert ExcessiveHedgingRule().check(text, "guide.md") == []


@pytest.mark.parametrize("comma", ["", ","])
@pytest.mark.parametrize(
    "series",
    [
        "My job involves writing reports, reviewing invoices{} and training interns.",
        "The job includes writing reports,\nreviewing invoices{} and training interns.",
        "I spent three weekends measuring, sawing{} and sanding the wood.",
        "The role requires filing claims, answering mail{} and booking trips.",
        "Training involves writing reports, reviewing invoices{} and training interns.",
    ],
)
def test_shared_verb_governs_the_whole_series(series: str, comma: str) -> None:
    assert ParticipleChainsRule().check(series.format(comma), "case.md") == []


def test_suppressed_list_does_not_hide_a_later_chain() -> None:
    lead = "The job includes writing reports, reviewing invoices and training interns. "
    text = lead + "The team, working diligently while maintaining focus, delivered."
    assert spans(ParticipleChainsRule(), text) == [
        (1, len(lead) + 11, None, len(lead) + 47)
    ]


def test_independent_participle_heads_keep_their_positions() -> None:
    rule = ParticipleChainsRule()
    assert spans(
        rule, "The team, working diligently while maintaining focus, delivered."
    ) == [(1, 11, None, 47)]
    assert spans(
        rule, "Leveraging modern techniques, enhancing performance, fostering adoption."
    ) == [(1, 1, None, 63)]
    assert spans(
        rule, "The team, working diligently and maintaining focus, delivered."
    ) == [(1, 11, None, 45)]
    assert (
        spans(
            rule,
            "Running without a profile preserves selection, warning\nminimum severity.",
        )
        == []
    )


@pytest.mark.parametrize(
    ("filename", "source", "expected"),
    [
        ("case.md", "Not only tea but also coffee.", (1, 1, None, 22)),
        ("case.md", "Not only tea, but it also adds coffee.", (1, 1, None, 26)),
        ("case.mdx", "☕ Not only tea\r\nbut also coffee.", (1, 3, 2, 9)),
        ("case.md", "> Not only tea\n> but also coffee.", (1, 3, 2, 11)),
        ("case.md", "- Not only tea\n  but also coffee.", (1, 3, 2, 11)),
        ("case.md", "Not only **tea** but also coffee.", (1, 1, None, 26)),
        ("case.md", "Though it rained, we still left.", (1, 1, None, 27)),
        ("case.md", "It\u2019s not about tea, it\u2019s about time.", (1, 1, None, 31)),
        ("case.py", "# Not only tea\n# but also coffee.", (1, 3, 2, 11)),
        ("case.py", '"""Not only tea\nbut also coffee."""', (1, 4, 2, 9)),
    ],
)
def test_parallelism_uses_the_source_span(
    filename: str, source: str, expected: tuple
) -> None:
    assert spans(NegativeParallelismRule(), source, filename) == [expected]


@pytest.mark.parametrize(
    "source",
    [
        "Though it rained, we left. The door was still open.",
        "Not only tea. We sell bread but also coffee.",
        "Not only tea **today.**\nWe sell bread but also coffee.",
        "Not only tea _today!_ We sell bread but also coffee.",
        "Not only tea `masked` but also coffee.",
        "Not only tea <code>masked</code> but also coffee.",
        "Not only tea <br /> but also coffee.",
        "Not only `masked` but also coffee.",
        "Though `x` works, we still wait.",
        "Not only [tea](url) but also coffee.",
        "Not only tea  \nbut also coffee.",
        "Not only tea\\\nbut also coffee.",
        "- Not only tea\n- but also coffee.",
        "Not only tea\n\nbut also coffee.",
        "```\nNot only tea but also coffee.\n```",
        "Cannot only buy tea but also coffee.",
    ],
)
def test_parallelism_does_not_cross_a_boundary_or_a_mask(source: str) -> None:
    assert NegativeParallelismRule().check(source, "case.md") == []


@pytest.mark.parametrize("gap", ["  \n", "\\\n", " `code` ", " <br /> "])
def test_parallelism_recovers_after_a_gap(gap: str) -> None:
    prefix = "Not only tea" + gap
    source = prefix + "Not only rice but also beans."
    line, column = (2, 1) if "\n" in gap else (1, len(prefix) + 1)
    assert spans(NegativeParallelismRule(), source) == [
        (line, column, None, column + 22)
    ]


def test_parallelism_ends_at_the_first_matching_pair() -> None:
    source = "Not only tea but also coffee. Not only rice but also beans."
    assert spans(NegativeParallelismRule(), source) == [
        (1, 1, None, 22),
        (1, 31, None, 53),
    ]


@pytest.mark.parametrize(
    ("rule", "first", "last", "count"),
    [
        (NominalizationOverloadRule, "The establishment", "of", 3),
        (PassiveVoiceOveruseRule, "It has", "been shown that", 5),
        (PassiveVoiceOveruseRule, "Was considered to", "be", 5),
    ],
)
def test_wrapping_preserves_threshold_across_sentences(
    rule: type[NominalizationOverloadRule | PassiveVoiceOveruseRule],
    first: str,
    last: str,
    count: int,
) -> None:
    rest = f"{first} {last} X.\n\n" * (count - 1)
    wrapped = f"> {first}\r\n> {last} X.\r\n\r\n" + rest
    hits = rule().check(wrapped, "case.mdx")
    assert len(hits) == count
    assert hits[0].message.endswith(f"'{first} {last}'")
    assert spans(rule(), wrapped, "case.mdx")[0] == (1, 3, 2, len(last) + 3)
    assert rule().check(rest, "case.md") == []
    for boundary in ("  \n", "\n\n", " `x` ", ". ", "\n- "):
        assert rule().check(f"{first}{boundary}{last} X.\n\n" + rest, "case.md") == []
    assert rule(count + 1).check(wrapped, "case.mdx") == []


def test_python_thresholds_belong_to_the_original_prose_block() -> None:
    rule = NominalizationOverloadRule(2)
    phrase = "The evaluation of X."
    assert spans(rule, f'"""{phrase}"""; x = 1  # {phrase}', "case.py") == []
    assert spans(rule, f'"""{phrase}\n\nThe evaluation\nof X."""', "case.py") == [
        (1, 4, None, 21),
        (3, 1, 4, 3),
    ]
    assert spans(rule, f"# {phrase}\n# The evaluation\n# of X.", "case.py") == [
        (1, 3, None, 20),
        (2, 3, 3, 5),
    ]


@pytest.mark.parametrize("apostrophe", ["'", "\u2019"])
@pytest.mark.parametrize(
    ("rule", "literal"),
    [
        (PedagogicalVoiceRule(), "Let's dive into"),
        (CollaborativePhrasesRule(), "Let's dive into"),
        (FalseSuspenseTransitionRule(), "Here's the kicker"),
        (SignpostedConclusionRule(), "As we've seen"),
    ],
)
def test_literal_contractions_preserve_quotes_and_boundaries(
    rule: Rule, literal: str, apostrophe: str
) -> None:
    phrase = literal.replace("'", apostrophe)
    source = f"\u201c{phrase}\u201d"
    assert spans(rule, source) == [(1, 2, None, len(phrase) + 2)]
    assert rule.check("x" + phrase, "case.md") == []
    assert rule.check(phrase + "x", "case.md") == []
    assert rule.check(phrase.replace(" ", " `x` ", 1), "case.md") == []
    assert rule.check(f"`{phrase}`", "case.md") == []
    first, rest = phrase.split(" ", 1)
    assert spans(rule, f"# {first}\n# {rest}.", "case.py") == [(1, 3, 2, 3 + len(rest))]
