"""Compare local reference questions and a narrow exception for topic chains."""

from __future__ import annotations

import re
from bisect import bisect_right
from itertools import groupby
from typing import Any

from benchmarks.buried_actions import methods_lines
from proseprobe.parsers.markdown import is_example_line
from proseprobe.parsers.prose import ProseSentence, iter_prose_sentences
from proseprobe.rules._phrases import (
    _QUOTATION,
    _quoted_word_positions,
    iter_contiguous_matches,
    original_prose_slice,
)

Record = dict[str, Any]

# Restrict the exception to short sentences with a plausible one-word
# subject and inflected verb. A shared word alone is weak evidence.
_SIMPLE = re.compile(
    r"^The\s+[a-z]+\s+[a-z]{2,}(?<!u)(?<!s)(?:s|ed)"
    r"(?:\s+(?:a|an|the|in|into|on|onto|to|from|for|through)(?:\s+[a-z]+){1,6}|\s+[a-z]+)?\.$"
)
_COMPLEX = re.compile(
    r"[,;:!?]|\b(?:and|or|but|so|because|if|when|while|although|that|which|who)\b",
    re.IGNORECASE,
)
_ADJECTIVE = re.compile(
    r"the\s+(?:former\s+(?:director|manager|president|mayor|chair|owner|coach|"
    r"editor|teacher|employee|officer|member|colleague)|"
    r"latter\s+(?:half|part|portion|stage|day|years))\b",
    re.IGNORECASE,
)
_TWO_NAMES = re.compile(
    r"^(?P<first>[A-Z][a-z]+)\s+(?:told|informed|emailed|called|warned|reminded|"
    r"assured|notified|texted)\s+(?P<second>[A-Z][a-z]+)\s+(?:that\s+)?"
    r"(?P<pronoun>she|he|they)\s+(?P<action>[a-z]+(?:\s+[a-z]+){0,8})\.$"
)
_PRONOUNS = {"She", "He", "They", "It", "We", "You", "Someone"}


def _adjacent(gap: str, filename: str) -> bool:
    """A masked code span or a hard line break interrupts local context."""
    if filename.lower().endswith(".py"):
        gap = re.sub(r"\n[ \t]*#[ \t]?", "\n", gap)
    return not gap.strip() and gap.count("\n") <= 1 and not re.search(r" {2}\r?\n", gap)


def _topic(
    text: str,
    filename: str,
    sentences: list[ProseSentence],
    findings: list[Record],
    locked: list[tuple[int, int]],
) -> list[Record]:
    selected = {(f["line"], f["column"]) for f in findings if f["rule_id"] == "S010"}
    if not selected:
        return []
    result = []
    quoted = _quoted_word_positions(text, filename)
    examples = methods_lines(text, filename, examples_only=True)
    offsets = [0, *(m.end() for m in re.finditer("\n", text))]
    body = (s for s in sentences if s.context in {"body", "blockquote"})
    for (scope, opening), group in groupby(
        body, key=lambda s: (s.scope_id, s.text.split()[0].casefold())
    ):
        run = list(group)
        first, last = run[0], run[-1]
        line, column = first.source_position()
        if (line, column) not in selected:
            continue
        trace: list[Record] = []
        linked = len(run) >= 3 and opening == "the" and first.context == "body"
        start = offsets[line - 1] + column - 1
        end = offsets[last.end_line - 1] + last.end_column - 1
        editable = not any(a < end and start < b for a, b in locked)
        previous_end = start
        subjects = set()
        for sentence in run:
            words = sentence.text.split()
            subject = words[1] if len(words) > 1 else ""
            source = sentence.source_text(text)
            current = offsets[sentence.start_line - 1] + sentence.start_column - 1
            if (
                sentence.context != "body"
                or sentence.start_line in examples
                or sentence.source_position() in quoted
                or _QUOTATION.search(source)
                or original_prose_slice(
                    sentence, source, filename, 0, len(source)
                ).split()
                != sentence.text.split()
                or is_example_line(text, filename, sentence.start_line)
                or not _adjacent(text[previous_end:current], filename)
            ):
                editable = False
            previous_end = offsets[sentence.end_line - 1] + sentence.end_column - 1
            if (
                not editable
                or _COMPLEX.search(sentence.text)
                or subject in subjects
                or (trace and trace[-1]["ending"] != subject)
                or not next(
                    iter_contiguous_matches(sentence, source, filename, _SIMPLE), None
                )
            ):
                linked = False
            subjects.add(subject)
            trace.append(
                {
                    "line": sentence.start_line,
                    "column": sentence.start_column,
                    "opening": " ".join(words[:2]),
                    "ending": words[-1].rstrip(".!?"),
                }
            )
        result.append(
            {
                "rule_id": "trial.topic",
                "source_rule": "S010",
                "line": line,
                "column": column,
                "end_line": None,
                "end_column": column + len(first.text.split()[0]),
                "message": "",
                "suggestion": None,
                "reason": "each ending matches the next opening noun"
                if linked
                else "no complete topic chain",
                "keep": not linked,
                "editable": editable,
                "scope": scope,
                "trace": trace,
                "evidence": text[start:end],
            }
        )
    return result


def _reference(rule: str, phrase: str, prior: str) -> tuple[str, str]:
    if rule == "G019":
        if (
            re.match(r"This\s+means\b", phrase, re.IGNORECASE)
            and prior.endswith(".")
            and 2 <= len(prior.split()) <= 9
            and not _COMPLEX.search(prior)
        ):
            return "", "short, single preceding statement"
        return (
            "What does “This” refer to? Name it only if clear.",
            "check demonstrative",
        )
    if _ADJECTIVE.match(phrase):
        return "", "adjective modifying a noun"
    term = "former" if phrase.split()[1].lower().startswith("former") else "latter"
    return f"Which item is “the {term}”? Check the brief.", "check ordered reference"


def discourse_questions(
    text: str,
    findings: list[Record],
    trial: str,
    filename: str = "draft.md",
    *,
    protected: tuple[str, ...] = (),
) -> list[Record]:
    """Retain each source decision and its evidence without resolving a referent."""
    sentences = iter_prose_sentences(text, filename)
    locked = [
        m.span() for literal in protected for m in re.finditer(re.escape(literal), text)
    ]
    if trial == "trial.topic":
        return _topic(text, filename, sentences, findings, locked)
    if trial != "trial.reference":
        raise ValueError("unknown discourse trial")

    offsets = [0, *(m.end() for m in re.finditer("\n", text))]
    starts = [offsets[s.start_line - 1] + s.start_column - 1 for s in sentences]
    by_sentence: dict[int, list[Record]] = {}
    for f in findings:
        if f["rule_id"] in {"G019", "G022"}:
            start = offsets[f["line"] - 1] + f["column"] - 1
            index = bisect_right(starts, start) - 1
            if index >= 0 and start < starts[index] + len(sentences[index].text):
                by_sentence.setdefault(index, []).append(f)
    quoted = _quoted_word_positions(text, filename)
    examples = methods_lines(text, filename, examples_only=True)
    result = []
    previous = ""
    previous_end = 0
    for index, sentence in enumerate(sentences):
        gap = text[previous_end : starts[index]]
        prior = (
            previous if not sentence.break_before and _adjacent(gap, filename) else ""
        )
        previous_end = offsets[sentence.end_line - 1] + sentence.end_column - 1
        source = sentence.source_text(text)
        original = original_prose_slice(sentence, source, filename, 0, len(source))
        editable = (
            sentence.context in {"body", "list_item"}
            and sentence.start_line not in examples
            and sentence.source_position() not in quoted
            and not is_example_line(text, filename, sentence.start_line)
        )
        clean = (
            editable
            and original.split() == sentence.text.split()
            and not re.search(r"(?: {2}|\\)\r?\n", original)
            and not any(a < previous_end and starts[index] < b for a, b in locked)
        )
        previous = (
            " ".join(sentence.text.split())
            if clean and not _QUOTATION.search(sentence.text)
            else ""
        )
        events = []
        for f in by_sentence.get(index, []):
            start = offsets[f["line"] - 1] + f["column"] - 1 - starts[index]
            if not editable or (f["line"], f["column"]) in quoted:
                message, reason = "", "protected or masked source"
            elif not clean:
                # Keep the original diagnostic if the rest of the clause
                # cannot safely provide context for a replacement question.
                continue
            else:
                message, reason = _reference(f["rule_id"], sentence.text[start:], prior)
            span = {k: f[k] for k in ("line", "column", "end_line", "end_column")}
            events.append((span, f["rule_id"], message, reason))
        match = _TWO_NAMES.fullmatch(sentence.text) if clean else None
        if (
            match
            and match["first"] != match["second"]
            and match["first"] not in _PRONOUNS
            and match["second"] not in _PRONOUNS
            and sentence.source_position(match.start("pronoun")) not in quoted
        ):
            line, column = sentence.source_position(match.start("pronoun"))
            span = {
                "line": line,
                "column": column,
                "end_line": None,
                "end_column": column + len(match["pronoun"]),
            }
            action = " ".join(match["action"].split())
            question = f"Who {action}? Check the brief before naming anyone."
            if _COMPLEX.search(action) or len(question.encode()) > 104:
                question = f"Who does “{match['pronoun']}” refer to? Check the brief."
            events.append((span, None, question, "two names before a pronoun"))
        for span, rule, message, reason in events:
            if message and prior and len((prior + message).encode()) <= 110:
                message = f"“{prior}” {message}"
            result.append(
                {
                    **span,
                    "rule_id": trial,
                    "source_rule": rule,
                    "message": message,
                    "suggestion": None,
                    "reason": reason,
                    "evidence": source,
                    "previous_sentence": prior,
                }
            )
    return result
