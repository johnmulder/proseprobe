"""Compare complete diagnostics with optional questions on the same source spans."""

from __future__ import annotations

import json
import re
from collections import Counter
from typing import Any

from benchmarks.evaluation_identity import diagnostic_sha256
from proseprobe.rules._phrases import _QUOTATION

Record = dict[str, Any]
PARAGRAPH_LIMIT = 2
NOTE_BUDGET = 200

# Protect source examples as well as literals explicitly named in the brief.
_MARKUP = re.compile(
    r"(?s)(`+|~~~+).*?\1|!?\[[^\]]*\](?:\([^\n]*?\)|\[[^\]]*\])|https?://\S+"
)


def protected_ranges(source: str, literals: list[str]) -> list[tuple[int, int]]:
    ranges = {
        m.span() for pattern in (_QUOTATION, _MARKUP) for m in pattern.finditer(source)
    }
    for literal in literals:
        ranges.update(m.span() for m in re.finditer(re.escape(literal), source))
    return sorted(ranges)


def _question(rules: set[str]) -> str:
    if rules & {"G014", "G024", "G037"}:
        return "Does the brief say who must act and under what conditions?"
    if rules & {"G019", "G022"}:
        return "Is the reference clear without guessing what the author meant?"
    if rules & {"V004", "V005", "V006", "V008", "V014", "V016", "G002", "G029"}:
        return "What claim and level of certainty does the brief support?"
    if rules & {"G011", "G012", "G025", "V011"}:
        return "Would a direct verb make the action clearer?"
    if rules & {"V009", "V010", "V013", "V017"}:
        return "Could fewer words convey the same meaning and tone?"
    if rules & {"G003", "S006"}:
        return "Is the link between these actions clear and supported?"
    if "G031" in rules:
        return "Would a break help, or do these items belong together?"
    if "S003" in rules:
        return "Does this ending give the reader something useful?"
    if "S009" in rules:
        return "Is this a real request or a question the writer answers?"
    if rules & {"G009", "G015", "G016", "G017", "S014"}:
        return "Would the point be clearer without this lead-in?"
    if "V002" in rules:
        return "Does this conversational aside suit the reader and purpose?"
    if "V001" in rules:
        return "Is this the precise term, or would plainer words fit?"
    if rules & {"S001", "S002", "S010", "S011", "T007"}:
        return "Does this rhythm help the reader follow the point?"
    return "Would changing this help the reader without changing the meaning?"


def presentations(
    text: str, findings: list[Record], protected: list[str]
) -> tuple[str, str, list[Record]]:
    """Select once in source order, retaining all contributing hashes and exclusions."""
    starts = [0, *(m.end() for m in re.finditer("\n", text))]

    def offset(line: int, column: int) -> int:
        if 1 <= line <= len(starts):
            end = starts[line] - 1 if line < len(starts) else len(text)
            pos = starts[line - 1] + column - 1
            if starts[line - 1] <= pos <= end:
                return pos
        raise ValueError("diagnostic outside draft")

    groups: list[tuple[int, int | None, list[Record]]] = []
    summaries: list[tuple[int, int | None, list[Record]]] = []
    for row in sorted(findings, key=lambda f: (f["line"], f["column"])):
        start = offset(row["line"], row["column"])
        if row["end_column"] is None:
            summaries.append((start, None, [row]))
            continue
        end = offset(row["end_line"] or row["line"], row["end_column"])
        if end <= start:
            raise ValueError("empty or reversed diagnostic")
        # A summary has no extent and cannot bridge or break a chain of overlaps.
        if groups:
            left, right, rows = groups[-1]
            if right is not None and start < right:
                rows.append(row)
                groups[-1] = (left, max(right, end), rows)
                continue
        groups.append((start, end, [row]))

    history: list[Record] = []
    locked = protected_ranges(text, protected)
    counts: Counter[int] = Counter()
    lines = text.split("\n")
    raw: list[str] = []
    notes = ""
    for start, stop, rows in sorted(groups + summaries, key=lambda g: g[0]):
        item: Record = {
            "span": [start, stop],
            "rules": [r["rule_id"] for r in rows],
            "hashes": [diagnostic_sha256(r) for r in rows],
        }
        history.append(item)
        if stop is None:
            item["excluded"] = "summary"
            continue
        if any(start < b and a < stop for a, b in locked):
            item["excluded"] = "protected"
            continue
        paragraph = len(re.findall(r"\n\s*\n", text[:start]))
        if counts[paragraph] >= PARAGRAPH_LIMIT:
            item["excluded"] = "paragraph"
            continue

        first = rows[0]
        phrase = " ".join(text[start:stop].split())
        anchor = f"column {first['column']}"
        if phrase and len(phrase.encode()) <= 32:
            needs_column = (
                phrase != text[start:stop] or lines[first["line"] - 1].count(phrase) > 1
            )
            anchor = (anchor + " " if needs_column else "") + f'near "{phrase}"'
        note = f"- Line {first['line']} {anchor}. {_question(set(item['rules']))}"
        candidate = f"{notes}\n{note}" if notes else note
        if len(candidate.encode()) > NOTE_BUDGET:
            item["excluded"] = "budget"
            continue
        counts[paragraph] += 1
        notes = candidate
        item["note"] = note
        raw.extend(json.dumps(r) for r in rows)
    return "\n".join(raw), notes, history
