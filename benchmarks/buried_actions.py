"""Try a single-sentence actor and action question on development prose."""

from __future__ import annotations

import re
from typing import Any

from proseprobe.parsers.markdown import (
    _get_cached_parser,
    is_example_line,
    is_markdown_file,
)
from proseprobe.parsers.prose import iter_prose_sentences
from proseprobe.rules._phrases import _quoted_word_positions, iter_contiguous_matches

# Only simple past clauses. The mapping depends on the support verb as
# well as the noun. Someone who requested an inspection need not inspect.
_ACTIONS = {
    "inspection": "inspected",
    "review": "reviewed",
    "evaluation": "evaluated",
    "analysis": "analyzed",
    "examination": "examined",
}
_ACTOR = (
    r"(?P<actor>(?i:the\s+(?:(?:city|county|school|review|safety)\s+)?"
    r"(?:board|council|committee|panel|team|inspector|auditor|manager|director))"
    r"|(?!The\b)[A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2})"
)
_SUPPORT = r"(?:carried\s+out|performed|conducted)"
_OBJECT = r"[a-z]+(?:\s+[a-z]+){0,4}"
_STUDY = (
    rf"(?:[Aa]n?|[Tt]he)\s+(?P<noun>{'|'.join(_ACTIONS)})"
    rf"\s+of\s+(?P<detail>{_OBJECT})"
)
_DECISION = r"(?:[Aa]|[Tt]he)\s+(?P<noun>decision)"
_PURPOSE = rf"(?:\s+(?P<detail>to\s+{_OBJECT}))?"
_CLAUSES = [
    re.compile(rf"^{clause}(?=\.?$)")
    for clause in (
        rf"{_STUDY}\s+was\s+{_SUPPORT}\s+by\s+{_ACTOR}",
        rf"{_ACTOR}\s+{_SUPPORT}\s+{_STUDY}",
        rf"{_DECISION}\s+was\s+(?:made|reached)\s+by\s+{_ACTOR}{_PURPOSE}",
        rf"{_ACTOR}\s+(?:made|reached)\s+{_DECISION}{_PURPOSE}",
    )
]
# A deadline or a method can occupy the same position as a name after "by".
_UNSURE_ACTOR = re.compile(
    r"\b(?:someone|somebody|unknown|anonymous|unidentified|unnamed|"
    r"we|he|she|they|us|you|her|him|them|it|hand|phone|email|mail|"
    r"monday|tuesday|wednesday|thursday|friday|saturday|sunday|today|"
    r"tomorrow|noon|midnight|january|february|march|april|may|june|july|"
    r"august|september|october|november|december|christmas|easter|"
    r"spring|summer|autumn|fall|winter)\b",
    re.IGNORECASE,
)
_QUALIFIER = re.compile(
    r"\b(?:no|not|never|nobody|nothing|neither|without|unless|if|and|or|"
    r"maybe|perhaps)\b",
    re.IGNORECASE,
)
_PROTECTED = re.compile(r"\b(?:methods?|methodology|examples?)\b", re.IGNORECASE)


def methods_lines(text: str, filename: str, *, examples_only: bool = False) -> set[int]:
    """Protect a section until the next peer or parent heading."""
    lines: set[int] = set()
    if is_markdown_file(filename):
        level = None
        pattern = (
            re.compile(r"\bexamples?\b", re.IGNORECASE) if examples_only else _PROTECTED
        )
        for section in _get_cached_parser(text).get_headings():
            if level is None or section.level <= level:
                level = section.level if pattern.search(section.title) else None
            if level is not None:
                lines.update(range(section.start_line, section.end_line + 1))
    return lines


def action_prompts(
    text: str, filename: str = "draft.md", *, facts: tuple[str, ...] = ()
) -> list[dict[str, Any]]:
    """Ask about the verb while preserving the explicit actor and evidence."""
    quoted = _quoted_word_positions(text, filename)
    prompts = []
    methods = methods_lines(text, filename)
    previous = ""
    for sentence in iter_prose_sentences(text, filename):
        prior = "" if sentence.break_before else previous
        previous = sentence.text
        if (
            sentence.context not in {"body", "list_item"}
            or sentence.start_line in methods
            or is_example_line(text, filename, sentence.start_line)
            or _QUALIFIER.search(sentence.text)
        ):
            continue
        source = sentence.source_text(text)
        match = next(
            (
                candidate
                for pattern in _CLAUSES
                for candidate in iter_contiguous_matches(
                    sentence, source, filename, pattern
                )
            ),
            None,
        )
        if match is None or _UNSURE_ACTOR.search(match["actor"]):
            continue
        line, column = sentence.source_position(match.start("noun"))
        if (line, column) in quoted:
            continue
        noun = match["noun"]
        # A repeated subject can connect a passive to the preceding sentence.
        passive = match.start("noun") < match.start("actor")
        if passive and re.search(rf"\b{noun}\b", prior, re.IGNORECASE):
            continue
        actor = " ".join(match["actor"].split())
        action = "decided" if noun == "decision" else _ACTIONS[noun]
        detail = " ".join((match["detail"] or "").split())
        subject = actor[0].upper() + actor[1:]
        example = f"{subject} {action} {detail}".rstrip()
        # Capitalization after "by" cannot distinguish a person's name
        # from a holiday or a platform. Require independent attribution in
        # the editor's facts before turning a bare name into the subject.
        support = None
        if passive and not actor.casefold().startswith("the "):
            claims = {example}
            if noun == "decision":
                claims.update(
                    f"{actor} {verb} a decision {detail}".rstrip()
                    for verb in ("made", "reached")
                )
            else:
                article = match[0].split()[0].lower()
                claims.update(
                    f"{actor} {verb} {article} {noun} of {detail}"
                    for verb in ("performed", "carried out", "conducted")
                )
            support = next(
                (f for f in facts if f.strip().removesuffix(".") in claims), None
            )
            if support is None:
                continue
        _, end_column = sentence.source_position(match.end("noun"))
        prompts.append(
            {
                "rule_id": "trial.action",
                "line": line,
                "column": column,
                "end_line": None,
                "end_column": end_column,
                "message": f"Consider whether “{example}” fits here",
                "suggestion": None,
                "actor": actor,
                "action": action,
                "evidence": source[match.start() : match.end()],
                "support": support,
            }
        )
    return prompts
