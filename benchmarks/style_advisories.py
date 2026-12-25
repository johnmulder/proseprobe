"""Source-mapped editorial questions for the development study only."""

from __future__ import annotations

import re
from typing import Any

from proseprobe.parsers.prose import iter_prose_sentences
from proseprobe.rules._phrases import _quoted_word_positions, iter_contiguous_matches

# Require a bare list or a shared verb, two simple gerunds with plural
# objects and a final infinitive. A trailing clause could express purpose.
_SERIES = re.compile(
    r"(?:^|\b(?:involves?|involved|includes?|included|requires?|required|"
    r"means?|covers?|covered|entails?|entailed|consists?\s+of)\s+)"
    r"[A-Za-z][a-z]+ing\s+[a-z]+s,\s+[a-z]+ing\s+[a-z]+s,?\s+and\s+"
    r"(?P<target>to\s+[a-z]+\s+[a-z]+s)(?=[.!?]?$)"
)

# Limit the question to a claimed result. A goal or defined technical term
# can look like empty praise when read out of context.
_OUTCOME = re.compile(
    r"(?:^|\b(?:achieved|delivered|produced|yielded)\s+)"
    r"(?P<target>[Aa]\s+(?:favorable|positive|successful)\s+(?:outcome|result)"
    r"\s+in\s+a\s+timely\s+manner)(?=[.!]?$)"
)
_QUALIFIED = re.compile(
    r"\b(?:not|never|no|nobody|nothing|if|unless|would|could|might|may)\b|n['\u2019]t\b",
    re.IGNORECASE,
)


def advisories(text: str, filename: str = "draft.md") -> list[dict[str, Any]]:
    """Keep trial identifiers and editorial questions outside the public registry."""
    quoted = _quoted_word_positions(text, filename)
    prompts = []
    for sentence in iter_prose_sentences(text, filename):
        if sentence.context == "heading":
            continue
        source = sentence.source_text(text)
        for rule_id, pattern, message in (
            (
                "trial.series",
                _SERIES,
                "Could the last item use the same verb form as the first two?",
            ),
            (
                "trial.outcome",
                _OUTCOME,
                "What happened? Use only a result and timing supported by the brief.",
            ),
        ):
            if rule_id == "trial.outcome" and _QUALIFIED.search(sentence.text):
                continue
            for match in iter_contiguous_matches(sentence, source, filename, pattern):
                line, column = sentence.source_position(match.start("target"))
                if (line, column) in quoted:
                    continue
                end_line, end_column = sentence.source_position(match.end("target"))
                prompts.append(
                    {
                        "rule_id": rule_id,
                        "line": line,
                        "column": column,
                        "end_line": end_line if end_line != line else None,
                        "end_column": end_column,
                        "message": message,
                        "suggestion": None,
                    }
                )
    return prompts
