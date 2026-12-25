"""Private source evidence for local edits. Spans are half-open character offsets."""

from __future__ import annotations

import hashlib
import re
from collections import Counter
from html import escape

from benchmarks.local_editing import Record, brief_text, digest, require

_ANNOTATIONS = frozenset(
    [
        "actor",
        "action",
        "deadline",
        "condition",
        "certainty",
        "attribution",
        "comparison",
        "negation",
        "scope",
        "referent",
        "unit",
        "time",
        "quantity",
        "denominator",
        "status",
    ]
)


def _text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _strings(items: object) -> bool:
    return isinstance(items, list) and all(_text(x) for x in items)


def _bounds(item: Record, low: str, high: str, minimum: int) -> None:
    a = item.get(low)
    b = item.get(high, a)
    require(type(a) is int and type(b) is int and minimum <= a <= b, "invalid bounds")


def validate_contract(brief: Record, contract: Record) -> None:
    """Require a complete mapping to the writer's ordered facts and protected text."""
    require(
        isinstance(contract, dict)
        and contract.keys()
        <= {
            "version",
            "brief_id",
            "words",
            "paragraphs",
            "headings",
            "literals",
            "facts",
        }
        and type(contract.get("version")) is int
        and contract["version"] == 1
        and _text(brief.get("id"))
        and contract.get("brief_id") == brief["id"],
        "invalid contract version, field or brief ID",
    )
    require(
        _strings(brief.get("facts")) and _strings(brief.get("protected")),
        "invalid source facts or protected text",
    )
    for name in ("words", "paragraphs"):
        if name in contract:
            limits = contract[name]
            require(
                isinstance(limits, dict)
                and limits.keys() <= {"min", "max", "required"}
                and type(limits.get("required")) is bool
                and (name == "paragraphs" or "max" in limits),
                f"invalid {name} requirement",
            )
            _bounds(limits, "min", "max", 1)
    headings = contract.get("headings", [])
    require(
        _strings(headings)
        and len(headings) == len(set(headings))
        and all(len(h.splitlines()) == 1 and h == h.strip() for h in headings),
        "invalid headings",
    )
    protected: Counter[str] = Counter(brief["protected"])
    require(isinstance(contract.get("literals"), list), "missing literals")
    for item in contract["literals"]:
        require(
            isinstance(item, dict)
            and item.keys() <= {"text", "min_count", "max_count"}
            and _text(item.get("text"))
            and item["text"] in protected,
            "invalid or repeated literal",
        )
        _bounds(item, "min_count", "max_count", protected.pop(item["text"]))
    require(not protected, "missing protected text")
    require(isinstance(contract.get("facts"), list), "missing facts")
    indices = set(range(len(brief["facts"])))
    ids: set[str] = set()
    for fact in contract["facts"]:
        require(
            isinstance(fact, dict)
            and _text(fact.get("id"))
            and fact["id"] not in ids
            and type(fact.get("index")) is int
            and fact["index"] in indices
            and type(fact.get("required")) is bool,
            "invalid or repeated fact ID or index",
        )
        ids.add(fact["id"])
        indices.remove(fact["index"])
        values = fact.get("values", [])
        source = brief["facts"][fact["index"]]
        require(
            _strings(values)
            and len(set(values)) == len(values)
            and all(v in source for v in values),
            "undeclared or repeated fact value",
        )
        for key in fact.keys() - {"id", "index", "required", "values"}:
            require(key in _ANNOTATIONS and _text(fact[key]), "invalid fact annotation")
    require(not indices, "missing fact index")


def _spans(pattern: str, text: str) -> list[list[int]]:
    return [list(m.span()) for m in re.finditer(pattern, text)]


def _value_pattern(value: str) -> str:
    # Only extend numeric groups to plausible comma variants. All need review.
    parts = re.split(r"([0-9]+(?:,[0-9]{3})*)", value)
    pattern = re.escape(parts[0])
    for i in range(1, len(parts), 2):
        digits = parts[i].replace(",", "")
        grouped = re.sub(r"(?<=\d)(?=(?:\d{3})+$)", ",", digits)
        pattern += digits if grouped == digits else f"(?:{digits}|{grouped})"
        pattern += re.escape(parts[i + 1])
    if value[0].isdigit():
        pattern = r"(?<!\d[.,])" + pattern
    if value[-1].isdigit():
        pattern += r"(?![.,]\d)"
    return r"(?<!\w)" + pattern + r"(?!\w)"


def _terms(text: str) -> set[str]:
    return set(re.findall(r"\w+", text.casefold())) - {
        "a",
        "an",
        "and",
        "at",
        "by",
        "for",
        "from",
        "in",
        "is",
        "of",
        "on",
        "the",
        "to",
    }


_QUALIFIERS = {
    "no",
    "not",
    "never",
    "only",
    "if",
    "unless",
    "until",
    "before",
    "after",
    "may",
    "might",
    "must",
    "could",
    "will",
    "unknown",
    "decided",
    "approved",
    "median",
    "average",
    "per",
    "all",
    "each",
    "every",
}


def _checks(brief: Record, contract: Record, text: str) -> list[Record]:
    rows: list[Record] = []

    def count(
        kind: str,
        key: str,
        expected: Record,
        spans: list[list[int]],
        minimum: int,
        maximum: int | None,
        actual: int | None = None,
    ) -> None:
        if actual is None:
            actual = len(spans)
        deficit = max(0, minimum - actual)
        excess = 0 if maximum is None else max(0, actual - maximum)
        reason = (
            f"{deficit} short"
            if deficit
            else f"{excess} over"
            if excess
            else "within bounds"
        )
        rows.append(
            {
                "kind": kind,
                "id": key,
                "required": expected.get("required", True),
                "expected": expected,
                "observed": actual,
                "spans": spans,
                "reason": reason,
                "deficit": deficit,
                "excess": excess,
                "status": "violated" if deficit or excess else "met",
            }
        )

    if limits := contract.get("words"):
        count(
            "words",
            "words",
            limits,
            [[0, len(text)]],
            limits["min"],
            limits["max"],
            len(text.split()),
        )
    if limits := contract.get("paragraphs"):
        # A paragraph is a nonblank block separated by one or more blank lines.
        blocks = _spans(r"[^\s][^\r\n]*(?:\r?\n[ \t]*[^\s][^\r\n]*)*", text)
        count(
            "paragraphs", "paragraphs", limits, blocks, limits["min"], limits.get("max")
        )
    for i, heading in enumerate(contract.get("headings", [])):
        pattern = rf"(?m)^[ \t]*(?:#{{1,6}}[ \t]+)?{re.escape(heading)}[ \t]*(?=\r?$)"
        count(
            "heading", f"heading/{i}", {"text": heading}, _spans(pattern, text), 1, None
        )
    for i, literal in enumerate(contract["literals"]):
        hits = _spans(re.escape(literal["text"]), text)
        count(
            "literal",
            f"literal/{i}",
            literal,
            hits,
            literal["min_count"],
            literal.get("max_count"),
        )

    # These are reading aids, never evidence of semantic preservation or absence.
    spans = _spans(r"\S.*?(?:(?<=[.!?])(?=\s)|(?=\r|\n|$))", text)
    excerpts = [text[a:b] for a, b in spans]
    tokens = [_terms(line) for line in excerpts]
    for fact in contract["facts"]:
        index = fact["index"]
        source = brief["facts"][index]
        common = {"required": fact["required"], "index": index, "status": "review"}
        terms = _terms(source)
        overlap = [len(terms & words) for words in tokens]
        best = max(overlap, default=0)
        selected = [j for j, score in enumerate(overlap) if score == best and best][:2]
        nearby = set[str]().union(*(tokens[j] for j in selected))
        qualifiers = sorted((nearby ^ terms) & _QUALIFIERS)
        rows.append(
            dict(
                **common,
                kind="fact",
                id=fact["id"],
                expected=source,
                observed=[excerpts[j] for j in selected],
                spans=[spans[j] for j in selected],
                annotations={k: v for k, v in fact.items() if k in _ANNOTATIONS},
                differing_terms=qualifiers,
                reason="check meaning in context"
                if selected
                else "no shared terms found",
            )
        )
        for i, value in enumerate(fact.get("values", [])):
            matches = _spans(_value_pattern(value), text)
            raw = [text[a:b] for a, b in matches]
            rows.append(
                dict(
                    **common,
                    kind="value",
                    id=f"{fact['id']}/value/{i}",
                    fact_id=fact["id"],
                    expected=value,
                    observed=raw,
                    spans=matches,
                    reason="check referent"
                    if value in raw
                    else "check spelling and referent"
                    if raw
                    else "value not located",
                )
            )

    # Point to possible additions, including ones outside the best fact excerpts.
    def ungroup(line: str) -> str:
        return re.sub(r"(?<=\d),(?=\d{3}\b)", "", line)

    known = _terms(ungroup(brief_text(brief)))
    claims: list[Record] = []
    locations = []
    cues = r"\b(?:will|promise[sd]?|guarantee[sd]?|because|therefore|due|deadline|decided|approved|monday|tuesday|wednesday|thursday|friday|saturday|sunday|\d+)\b"
    for line, span in zip(excerpts, spans, strict=True):
        new = [
            m[0]
            for m in re.finditer(cues, ungroup(line), re.I)
            if m[0].casefold() not in known
        ]
        if new:
            claims.append({"id": f"claim/{span[0]}", "quote": line, "cues": new})
            locations.append(span)
    rows.append(
        {
            "kind": "additions",
            "id": "additions",
            "required": True,
            "expected": "source support",
            "observed": claims,
            "spans": locations,
            "reason": "check all additional claims",
            "status": "review",
        }
    )
    return rows


def compare(brief: Record, contract: Record, versions: dict[str, str | None]) -> Record:
    """Compare each version to the common brief before comparing outcomes to D."""
    validate_contract(brief, contract)
    require("D" in versions and _text(brief.get("case_id")), "missing D or case ID")
    identity = {
        "case_id": brief["case_id"],
        "source_sha256": hashlib.sha256(brief_text(brief).encode()).hexdigest(),
    }
    observations: list[Record] = []
    draft: dict[tuple[str, str], str] = {}
    for version in ["D", *sorted(versions.keys() - {"D"})]:
        text = versions[version]
        require(text is None or isinstance(text, str), "invalid output")
        sha = hashlib.sha256(text.encode()).hexdigest() if text is not None else None
        for row in _checks(brief, contract, text or ""):
            row.update(identity, version=version, output_sha256=sha)
            if text is None:
                row.pop("differing_terms", None)
                row.update(
                    status="unknown",
                    reason="output unavailable",
                    observed=None,
                    spans=[],
                )
                row.pop("deficit", None)
                row.pop("excess", None)
            key = row["kind"], row["id"]
            status = row["status"]
            if version == "D":
                draft[key] = status
            if status in {"unknown", "review"} or draft[key] == "unknown":
                change = "unresolved"
            elif version == "D":
                change = "baseline"
            elif status == "violated":
                change = "inherited" if draft[key] == "violated" else "introduced"
            else:
                change = "repaired" if draft[key] == "violated" else "unchanged"
            observations.append({**row, "change": change})
    return {
        **identity,
        "contract_sha256": digest(contract),
        "observations": observations,
    }


def hard_failures(report: Record, version: str) -> list[str]:
    """Return precisely the mandatory failed mechanical checks."""
    rows = [row for row in report["observations"] if row["version"] == version]
    require(rows, "unknown version")
    return [
        row["id"] for row in rows if row["required"] and row["status"] == "violated"
    ]


def _quote(text: str) -> str:
    return (
        "<code>"
        + escape(text).replace("\n", "&#10;").replace("\r", "&#13;")
        + "</code>"
    )


def _label(row: Record) -> str:
    kind, expected = row["kind"], row["expected"]
    if kind in {"words", "paragraphs"}:
        bounds = (
            f"{expected['min']} to {expected['max']}"
            if "max" in expected
            else f"at least {expected['min']}"
        )
        return f"{bounds} {kind}"
    if kind == "literal":
        maximum = (
            f" to {expected['max_count']}" if "max_count" in expected else " or more"
        )
        return f"{_quote(expected['text'])}, {expected['min_count']}{maximum}"
    if kind == "heading":
        return f"Heading {_quote(expected['text'])}"
    if kind == "additions":
        return "Check all new promises, causes, quantities and conclusions, including unmarked ones."
    if kind == "value":
        return f"Verify what {_quote(expected)} refers to."
    return f"Fact {row['index']} · {_quote(expected)}"


def _reading(row: Record) -> str:
    observed = row["observed"]
    if observed is None:
        return "unavailable"
    if row["kind"] == "additions":
        return " ".join(_quote(c["quote"]) for c in observed) or "no cues found"
    if row["kind"] in {"fact", "value"}:
        reading = " ".join(map(_quote, observed)) or row["reason"]
        if terms := row.get("differing_terms"):
            reading += f" (check {', '.join(terms)})"
        return reading
    return f"{observed} ({row['reason']})"


def checklist(report: Record) -> str:
    """Render the F aid without annotations, hidden identities or adjudications."""
    lines = [
        "## Source checklist",
        "",
        "Check who does what, when and under what conditions. Verify certainty, "
        "attribution, comparisons, negation, scope and missing actions. "
        "Excerpts are search hints. Check the whole passage.",
        "",
    ]
    groups: dict[tuple[str, str], list[Record]] = {}
    for row in report["observations"]:
        if row["version"] in {"D", "P"}:
            groups.setdefault((row["kind"], row["id"]), []).append(row)
    for group in groups.values():
        first = group[0]
        optional = "" if first["required"] else " (optional)"
        lines.append(f"- {_label(first)}{optional}")
        for row in group:
            lines.append(f"  - {row['version']} · {_reading(row)}")
    return "\n".join(lines) + "\n"
