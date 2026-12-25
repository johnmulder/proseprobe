"""Test whether a G014 or G024 finding merits a question about responsibility."""

from __future__ import annotations

import re
from bisect import bisect_right
from typing import Any

from benchmarks.buried_actions import methods_lines
from proseprobe.parsers.markdown import is_example_line
from proseprobe.parsers.prose import iter_prose_sentences
from proseprobe.rules._phrases import _quoted_word_positions, original_prose_slice

_ACTOR = (
    r"(?P<actor>(?i:(?:the\s+)?(?:(?:city|county|school|review|safety)\s+)?"
    r"(?:board|council|committee|panel|team|crew|staff|service|system|client|"
    r"clerks?|managers?|directors?|editors?|technicians?|inspectors?|auditors?|"
    r"engineers?|administrators?|operators?|reviewers?)|"
    r"we|you|they|he|she|us|them|him|her)"
    r"|(?!The\b)[A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2})"
)
_DEADLINE = re.compile(
    r"by\s+(?:\d|(?:the\s+deadline|noon|midnight|today|tomorrow|monday|tuesday|"
    r"wednesday|thursday|friday|saturday|sunday|january|february|march|april|may|"
    r"june|july|august|september|october|november|december|christmas|easter|"
    r"spring|summer|autumn|fall|winter|thanksgiving)\b)",
    re.IGNORECASE,
)
_BY = re.compile(rf"(?i:by)\s+{_ACTOR}(?=$|[.,;!?]|\s+(?:to|that|on|at|in|by)\b)")
_VERB = (
    r"(?P<verb>checks?|files?|signs?|reviews?|submits?|sends?|records?|"
    r"verif(?:y|ies)|approves?|tests?|locks?|updates?|backs?\s+up|"
    r"labels?|saves?|cop(?:y|ies)|restarts?|archives?)\b"
)
_ACTIVE = re.compile(rf"{_ACTOR}\s+(?:(?:must|will|shall)\s+)?{_VERB}")
_PASSIVE = re.compile(
    r"(?:[\w-]+\s+){1,4}(?:is|are|must\s+be|will\s+be)\s+"
    r"(?P<verb>\w+ed|sent|written|taken|done|made)\b"
)
_UNKNOWN = re.compile(
    r"\b(?:unknown|unidentified|unnamed|anonymous|irrelevant|immaterial|not\s+known|"
    r"not\s+(?:recorded|identified)|no\s+one\s+knows)\b",
    re.IGNORECASE,
)


def _assess(rule: str, action: str, tail: str) -> tuple[str | None, str, str, str]:
    # A subordinate actor may carry out a decision without having made it.
    # Only a requirement lets us consider the embedded action itself.
    who = "who is responsible"
    if rule == "G024" and action == "taken":
        who = "who should act"
        if infinitive := re.match(_VERB, tail):
            action = infinitive["verb"]
    elif rule == "G024":
        who = "who or what must act"
        if passive := _PASSIVE.match(tail):
            action = passive["verb"]
            tail = tail[passive.end() :].lstrip()
        elif active := _ACTIVE.match(tail):
            return active["actor"], active["verb"], "", "named subject of requirement"
        else:
            return None, action, "", "unresolved requirement clause"
    elif action in {"decided", "agreed"}:
        who = f"who {action}"
    if not _DEADLINE.match(tail):
        if agent := _BY.match(tail):
            return agent["actor"], action, "", "explicit by-phrase"
        if re.match(r"by\b", tail, re.IGNORECASE):
            return None, action, "", "ambiguous by-phrase"
    question = f"If the brief says {who}, would naming them help?"
    return None, action, question, "no explicit actor for this action"


def actor_questions(
    text: str, findings: list[dict[str, Any]], filename: str = "draft.md"
) -> list[dict[str, Any]]:
    """Retain one decision and its source evidence for each selected finding."""
    selected = [f for f in findings if f["rule_id"] in {"G014", "G024"}]
    if not selected:
        return []
    quoted = _quoted_word_positions(text, filename)
    offsets = [0, *(m.end() for m in re.finditer("\n", text))]
    sentences = iter_prose_sentences(text, filename)
    starts = [offsets[s.start_line - 1] + s.start_column - 1 for s in sentences]
    protected = methods_lines(text, filename)

    trials = []
    for finding in selected:
        span = {
            key: finding[key] for key in ("line", "column", "end_line", "end_column")
        }
        line = span["line"]
        start = offsets[line - 1] + span["column"] - 1
        end = offsets[(span["end_line"] or line) - 1] + span["end_column"] - 1
        phrase = text[start:end].casefold()
        rule = finding["rule_id"]
        action = "decided" if "decision" in phrase else phrase.split()[-1]
        if rule == "G024":
            action = "ensured" if phrase.startswith("it") else "taken"

        actor = None
        message = ""
        reason = "outside mapped prose"
        evidence = text[start:end]
        index = bisect_right(starts, start) - 1
        if index >= 0 and end <= starts[index] + len(sentences[index].text):
            sentence = sentences[index]
            evidence = sentence.source_text(text)
            original = original_prose_slice(
                sentence, evidence, filename, 0, len(evidence)
            )
            if (
                sentence.context not in {"body", "list_item"}
                or (line, span["column"]) in quoted
            ):
                reason = "quotation or non-body text"
            elif line in protected or is_example_line(text, filename, line):
                reason = "methods or example section"
            elif original.split() != sentence.text.split() or re.search(
                r"(?: {2}|\\)\r?\n", original
            ):
                reason = "masked source or hard break"
            elif _UNKNOWN.search(sentence.text):
                reason = "unknown or irrelevant responsibility"
            else:
                tail = " ".join(sentence.text[end - starts[index] :].split())
                actor, action, message, reason = _assess(rule, action, tail)
        trials.append(
            {
                **span,
                "rule_id": "trial.actor",
                "source_rule": rule,
                "message": message,
                "suggestion": None,
                "actor": actor,
                "action": action,
                "evidence": evidence,
                "reason": reason,
            }
        )
    return trials
