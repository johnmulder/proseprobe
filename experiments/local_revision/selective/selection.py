"""Select at most one plain Markdown sentence, using D and the brief alone."""

from __future__ import annotations

import re
from dataclasses import asdict
from decimal import Decimal
from pathlib import Path

from benchmarks.buried_actions import methods_lines
from benchmarks.editor_notes import protected_ranges
from benchmarks.evaluation_identity import diagnostic_sha256
from benchmarks.local_editing import Record, brief_text, digest, require
from benchmarks.quality_scoring import SourceSpan, scanner_text, source_lines
from benchmarks.reading_effort import effort_questions
from benchmarks.rule_quality import prepare_evaluation_scan

from proseprobe.core.policy import filter_by_confidence
from proseprobe.parsers.markdown import is_example_line
from proseprobe.parsers.prose import iter_inline_suppressions, iter_prose_sentences

from ..archive import raw
from ..fidelity import compare, hard_failures, validate_contract

_PATH = Path("draft.md")
MARKUP = re.compile(
    r"(?m)^[ \t]*(?:#{1,6}|>|[-+]|\d+[.)])[ \t]+|[\\`~*_\[\]<>|]"
    r"| {2,}\r?\n|https?://|^ *(?:-+|=+|#{1,6}) *\r?$|^(?: {4}|\t)\S",
    re.I,
)
_INT = r"(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)"
_NUM = _INT + r"(?:\.[0-9]+)?"
_VALUES = {
    "currency": rf"[$£€]{_NUM}",
    "percent": rf"{_NUM}%",
    "count": _INT,
}


def _value(kind: str) -> re.Pattern[str]:
    return re.compile(
        r"(?<![\w$£€%+\-/:.])(?<!\d,)" + _VALUES[kind] + r"(?![\w%/\-]|[.,:]\d)"
    )


def _mentions(anchor: str, text: str) -> list[re.Match[str]]:
    phrase = r"\s+".join(map(re.escape, anchor.split()))
    return list(re.finditer(r"(?<!\w)" + phrase + r"(?!\w)", text, re.I))


def validate_anchors(
    brief: Record, contract: Record, anchors: list[Record], repetition: list[str]
) -> None:
    """Bind each designated anchor and its typed value to one existing fact."""
    validate_contract(brief, contract)
    require(
        isinstance(repetition, list)
        and all(
            isinstance(r, str) and r.strip() and r in brief_text(brief)
            for r in repetition
        )
        and len(set(repetition)) == len(repetition),
        "invalid intentional repetition",
    )
    require(isinstance(anchors, list), "invalid anchors")
    remaining = {f["id"]: f for f in contract["facts"]}
    for row in anchors:
        require(
            isinstance(row, dict)
            and row.keys() == {"fact_id", "anchor", "value", "kind"}
            and all(isinstance(v, str) and v.strip() == v and v for v in row.values())
            and row["fact_id"] in remaining
            and row["kind"] in _VALUES,
            "invalid or duplicate anchor",
        )
        fact = remaining.pop(row["fact_id"])
        source = brief["facts"][fact["index"]]
        anchor, value = row["anchor"], row["value"]
        require(
            value in fact.get("values", [])
            and value in _value(row["kind"]).findall(source)
            and len(_mentions(anchor, source)) == 1
            and re.search(r"[^\W\d_]", anchor)
            and anchor.casefold() in source.casefold(),
            "anchor or typed value absent from source fact",
        )


class _Source:
    """Translate one-based, end-exclusive scanner coordinates to raw UTF-8."""

    def __init__(self, text: str) -> None:
        self.data = text.encode()
        self.scanned = scanner_text(self.data)
        self.lines = source_lines(self.scanned)
        self.starts = [0, *(m.end() for m in re.finditer(rb"\r\n?|\n", self.data))]

    def _offset(self, line: int, column: int) -> int:
        require(1 <= line <= len(self.lines), "invalid scanner line")
        row = self.lines[line - 1]
        require(1 <= column <= len(row) + 1, "invalid scanner column")
        return self.starts[line - 1] + len(row[: column - 1].encode())

    def bounds(self, span: SourceSpan) -> tuple[int, int]:
        start = self._offset(span.line, span.column)
        end = self._offset(span.end_line, span.end_column)
        require(start < end, "empty or reversed scanner span")
        return start, end


def _bytes(text: str, left: int, right: int, base: int = 0) -> list[int]:
    return [base + len(text[:i].encode()) for i in (left, right)]


def windows(case: Record, text: str) -> list[Record]:
    """Map full sentences in document order and retain reasons for abstaining."""
    source = _Source(text)
    scanned, name = source.scanned, str(_PATH)
    examples = methods_lines(scanned, name, examples_only=True)
    suppressed = {line for _, line, _ in iter_inline_suppressions(scanned, name)}
    literals = [
        *case["brief"]["protected"],
        *case.get("repetition", []),
        *case["contract"].get("headings", []),
    ]
    protected = [_bytes(text, a, b) for a, b in protected_ranges(text, literals)]
    result: list[Record] = []
    for s in iter_prose_sentences(scanned, name):
        span = SourceSpan(s.start_line, s.start_column, s.end_line, s.end_column)
        start, end = source.bounds(span)
        sentence = source.data[start:end].decode()
        # A masked first token can disappear when the parser trims whitespace.
        previous = result[-1]["end"] if result else 0
        left = max(source.starts[s.start_line - 1], previous)
        prefix = source.data[left:start].decode()
        reason = None
        if s.context != "body":
            reason = s.context
        elif suppressed.intersection(s.source_lines):
            reason = "suppressed"
        elif re.match(r"(?:examples?\s*:|for example\b)", sentence, re.I) or any(
            i in examples or is_example_line(scanned, name, i) for i in s.source_lines
        ):
            reason = "example"
        elif s.source_lines != tuple(range(s.start_line, s.end_line + 1)):
            reason = "noncontiguous"
        elif (
            prefix.strip()
            or scanner_text(source.data[start:end]) != s.text
            or s.source_text(scanned) != s.text
        ):
            reason = "masked"
        elif any(start < b and a < end for a, b in protected):
            reason = "protected"
        elif MARKUP.search(sentence):
            reason = "markup"
        elif not sentence.endswith((".", "!", "?")):
            reason = "incomplete"
        result.append(
            {"start": start, "end": end, "sentence": sentence, "reason": reason}
        )
    return result


def _window(rows: list[Record], start: int, end: int) -> Record:
    matches = [r for r in rows if r["start"] <= start < end <= r["end"]]
    return matches[0] if len(matches) == 1 else {"reason": "unmapped"}


def _amount(value: str) -> Decimal:
    return Decimal(value.strip("$£€%").replace(",", ""))


def _conflict(text: str, rows: list[Record], anchor: Record) -> Record:
    item: Record = {"fact_id": anchor["fact_id"], "expected": anchor["value"]}
    hits = _mentions(anchor["anchor"], text)
    if len(hits) != 1:
        return {**item, "reason": "ambiguous-anchor" if hits else "missing-anchor"}
    item["anchor_span"] = _bytes(text, *hits[0].span())
    row = _window(rows, *item["anchor_span"])
    if row["reason"]:
        return {**item, "reason": row["reason"]}
    sentence, kind = row["sentence"], anchor["kind"]
    values = list(_value(kind).finditer(sentence))
    if len(values) != 1 or re.search(r"\d", _value(kind).sub("", sentence)):
        return {**item, "reason": "ambiguous-value" if values else "missing-value"}
    observed, expected = values[0][0], item["expected"]
    item.update(
        observed=observed, value_span=_bytes(sentence, *values[0].span(), row["start"])
    )
    if kind == "currency" and expected[0] != observed[0]:
        return {**item, "reason": "different-unit"}
    if kind == "count" and (
        re.search(r"[$£€+\-]\s*$", sentence[: values[0].start()])
        or re.match(r"\s*(?:%|percent\b|per cent\b)", sentence[values[0].end() :], re.I)
    ):
        return {**item, "reason": "different-unit"}
    if _amount(observed) == _amount(expected):
        return {**item, "reason": "no-conflict"}
    if any(_amount(v) == _amount(expected) for v in _value(kind).findall(text)):
        return {**item, "reason": "value-elsewhere"}
    return {
        **item,
        **row,
        "rules": ["source"],
        "span": item["value_span"],
        "objective": f"Does {observed} agree with the brief's {expected} for {anchor['anchor']}?",
    }


def _findings(policy: str, profile: str, scanned: str) -> list[Record]:
    if policy == "modifiers":
        return effort_questions(scanned, "trial.modifiers")
    config, linter, _ = prepare_evaluation_scan(
        mode="production",
        profile=profile,
        select="V009,V010",
        severity="info",
        min_confidence="low",
    )
    issues = filter_by_confidence(
        {_PATH: linter.check_content(scanned, _PATH)}, config.min_confidence
    )
    return [
        {
            **asdict(issue),
            "severity": issue.severity.value,
            "confidence": issue.confidence.value,
        }
        for issue in issues.get(_PATH, [])
    ]


def _groups(
    source: _Source, findings: list[Record], excluded: list[Record]
) -> list[Record]:
    groups: list[Record] = []
    for f in sorted(findings, key=lambda r: (r["line"], r["column"], r["rule_id"])):
        key = diagnostic_sha256(f)
        if f["end_column"] is None:
            excluded.append({"reason": "summary", "hashes": [key]})
            continue
        span = SourceSpan(
            f["line"], f["column"], f["end_line"] or f["line"], f["end_column"]
        )
        try:
            a, b = source.bounds(span)
        except ValueError:
            excluded.append({"reason": "unmapped", "hashes": [key]})
            continue
        if not groups or groups[-1]["span"][1] <= a:
            groups.append({"span": [a, b], "rules": [], "hashes": [], "reason": None})
        group = groups[-1]
        group["span"][1] = max(b, group["span"][1])
        group["rules"].append(f["rule_id"])
        group["hashes"].append(key)
        if f["rule_id"] in ("V009", "V010") and f["suggestion"] is None:
            group["reason"] = "withheld"
    return groups


def select(case: Record, policy: str) -> Record:
    """Freeze one eligible objective or explain the unchanged-draft decision."""
    require(policy in ("source", "economy", "modifiers"), "unknown selection policy")
    anchors = case.get("anchors", [])
    brief, contract, text = case["brief"], case["contract"], case["D"]
    validate_anchors(brief, contract, anchors, case.get("repetition", []))
    excluded: list[Record] = []
    result: Record = {"target": None, "excluded": excluded, "findings": []}
    if not text:
        excluded.append({"reason": "missing-draft"})
        return result
    report = compare(brief, contract, {"D": text})
    failures = hard_failures(report, "D")
    if failures:
        excluded.append({"reason": "hard-constraint", "checks": failures})
        return result
    source = _Source(text)
    try:
        rows = windows(case, text)
        if policy != "source":
            result["findings"] = _findings(policy, case["profile"], source.scanned)
    except ValueError as exc:
        excluded.append({"reason": "invalid-source", "detail": str(exc)})
        return result

    target = None
    if policy == "source":
        designated = {(a["fact_id"], a["value"]) for a in anchors}
        for check in report["observations"]:
            if (
                check["required"]
                and not check["spans"]
                and (
                    check["kind"] == "fact"
                    or (
                        check["kind"] == "value"
                        and (check["fact_id"], check["expected"]) not in designated
                    )
                )
            ):
                excluded.append({"reason": "unlocated", "check": check["id"]})
        risks = []
        for anchor in anchors:
            candidate = _conflict(text, rows, anchor)
            if candidate["reason"]:
                excluded.append(candidate)
            else:
                risks.append(candidate)
        if not anchors:
            excluded.append({"reason": "no-anchor"})
        if len(risks) == 1 and all(r["reason"] == "no-conflict" for r in excluded):
            target = risks[0]
        else:
            excluded.extend({**r, "reason": "competing-risks"} for r in risks)
    else:
        for group in _groups(source, result["findings"], excluded):
            a, b = group["span"]
            row = _window(rows, a, b)
            reason = row["reason"] or group["reason"]
            if reason or target:
                excluded.append({**group, "reason": reason or "later"})
                continue
            phrase = source.data[a:b].decode()
            objective = (
                f"Could fewer words convey the same meaning and tone as “{phrase}”?"
                if policy == "economy"
                else f"Could you unpack “{phrase}” to show how these words fit together?"
            )
            target = {**group, **row, "objective": objective}
        if not result["findings"]:
            excluded.append({"reason": "no-finding"})
    if target:
        del target["reason"]
        target.update(
            policy=policy,
            parent_sha256=raw(source.data),
            slice_sha256=raw(target["sentence"].encode()),
        )
        target["id"] = digest(target)
        result["target"] = target
    return result
