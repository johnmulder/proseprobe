"""Try a first-use question for short, unfamiliar initialisms."""

from __future__ import annotations

import re
from typing import Any

from benchmarks.buried_actions import methods_lines
from benchmarks.editor_notes import _MARKUP
from proseprobe.parsers.markdown import is_example_line
from proseprobe.parsers.prose import iter_sentence_scopes
from proseprobe.rules._phrases import _quoted_word_positions, original_prose_slice

# Keep two-letter words, identifiers and long runs of capitals out of this trial.
_TERM = re.compile(r"\b([A-Z]{3,6})s?\b")
_FAMILIAR = {"USA", "HDMI", "USB", "GPS", "PDF", "URL", "WWW", "USD", "EUR", "GBP"}
_TIME = {"UTC", "GMT", "EST", "EDT", "CST", "CDT", "MST", "MDT", "PST", "PDT"}
_UNITS = {"KWH", "MWH", "GWH", "KPA", "PSI", "MPH", "RPM", "BPM", "PPM"}
_RATES = {"KBPS", "MBPS", "GBPS"}
_GAP = r"(?:\s+|-)(?:(?:of|the|for|and|to|in)\s+)?"


def _defined(term: str, before: str, after: str) -> bool:
    """Require matching initials, with the full form in the same sentence."""
    words = _GAP.join(letter + r"[a-z]+" for letter in term)
    if after.lstrip().startswith(")") and re.search(
        rf"\b{words}\s*\(\s*$", before, re.IGNORECASE
    ):
        return True
    return bool(
        re.match(
            rf"\s*(?:\(\s*{words}\s*\)|(?:stands\s+for|means|:|—)\s+(?:the\s+)?{words}\b)",
            after,
            re.IGNORECASE,
        )
    )


def term_questions(
    text: str,
    known: tuple[str, ...] = (),
    filename: str = "draft.md",
    *,
    protected: tuple[str, ...] = (),
) -> list[dict[str, Any]]:
    """Ask once per document or Python prose block, in first-use order."""
    quoted = _quoted_word_positions(text, filename)
    offsets = [0, *(m.end() for m in re.finditer("\n", text))]
    # Quotation positions come from mapped prose. Raw triple quotes enclose
    # Python docstrings, whose contents are eligible for review.
    locked = [m.span() for m in _MARKUP.finditer(text)]
    for literal in protected:
        locked.extend(m.span() for m in re.finditer(re.escape(literal), text))
    examples = methods_lines(text, filename, examples_only=True)
    prompts = []
    for scope in iter_sentence_scopes(text, filename):
        seen = _FAMILIAR | _TIME | _UNITS | _RATES
        seen.update(word.upper() for word in known)
        for sentence in scope:
            if sentence.start_line in examples or sentence.context == "blockquote":
                continue
            source = sentence.source_text(text)
            capitals = sentence.text.isupper() and len(sentence.text.split()) > 1
            for match in _TERM.finditer(sentence.text):
                term = match[1]
                if term in seen:
                    continue
                line, column = sentence.source_position(match.start())
                start = offsets[line - 1] + column - 1
                if (
                    (line, column) in quoted
                    or any(a < start + len(match[0]) and start < b for a, b in locked)
                    or is_example_line(text, filename, line)
                ):
                    continue
                before = original_prose_slice(
                    sentence, source, filename, 0, match.start()
                )
                after = original_prose_slice(
                    sentence, source, filename, match.end(), len(source)
                )
                if not filename.lower().endswith(".py"):
                    before = re.split(r" {2}\r?\n", before)[-1]
                    after = re.split(r" {2}\r?\n", after, maxsplit=1)[0]
                if _defined(term, before, after):
                    seen.add(term)
                    continue
                if capitals:
                    continue
                seen.add(term)
                prompts.append(
                    {
                        "rule_id": "trial.terms",
                        "line": line,
                        "column": column,
                        "end_line": None,
                        "end_column": column + len(match[0]),
                        "message": f"Can the brief explain {term}?",
                        "suggestion": None,
                        "evidence": match[0],
                        "term": term,
                    }
                )
    return prompts
