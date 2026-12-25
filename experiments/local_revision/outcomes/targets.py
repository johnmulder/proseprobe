"""Review one unsupported claim or screen one candidate modifier phrase."""

import re

from benchmarks.local_editing import Record, digest, require

from ..archive import raw
from ..fidelity import compare, hard_failures
from ..selective import patch, selection


def _prepare(case: Record) -> tuple[Record, list[Record]]:
    brief, contract, text = case["brief"], case["contract"], case["D"]
    selection.validate_anchors(
        brief, contract, case.get("anchors", []), case.get("repetition", [])
    )
    plan: Record = {"target": None, "excluded": [], "findings": [], "hard_failures": []}
    if not text:
        plan["excluded"].append({"reason": "missing-draft"})
        return plan, []
    failures = hard_failures(compare(brief, contract, {"D": text}), "D")
    plan["hard_failures"] = failures
    # A length miss remains a failed check, even with a locally accurate repair.
    if set(failures) - {"words"}:
        plan["excluded"].append({"reason": "hard-constraint", "checks": failures})
        return plan, []
    try:
        windows = selection.windows(case, text)
    except ValueError as exc:
        plan["excluded"].append({"reason": "invalid-source", "detail": str(exc)})
        return plan, []
    if not windows:
        plan["excluded"].append({"reason": "no-sentence"})
    return plan, windows


def _sentences(case: Record) -> tuple[Record, dict[str, Record]]:
    plan, rows = _prepare(case)
    identity = digest(
        [case["brief"], case["contract"], case["D"], case.get("repetition", [])]
    )
    choices = {}
    for row in rows:
        if row["reason"]:
            plan["excluded"].append(
                {"reason": row["reason"], "span": [row["start"], row["end"]]}
            )
            continue
        key = digest([identity, row["start"], row["end"]])[:16]
        require(key not in choices, "duplicate sentence ID")
        choices[key] = row
    return plan, choices


def options(case: Record) -> dict[str, str]:
    """Provide opaque, draft-bound choices for a reviewer, including duplicates."""
    _, rows = _sentences(case)
    return {key: row["sentence"] for key, row in rows.items()}


def _target(case: Record, policy: str, candidate: Record) -> Record:
    del candidate["reason"]
    candidate.update(
        policy=policy,
        parent_sha256=raw(case["D"].encode()),
        slice_sha256=raw(candidate["sentence"].encode()),
    )
    candidate["id"] = digest(candidate)
    return candidate


def claim(case: Record, choice: Record) -> Record:
    """Verify the reviewer's evidence and locate that occurrence on the host."""
    require(
        isinstance(choice, dict)
        and choice.get("action") in ("keep", "review", "repair")
        and all(isinstance(v, str) and v.strip() for v in choice.values()),
        "invalid claim decision",
    )
    fields = {"action", "reason"}
    if choice["action"] == "repair":
        fields.update(("sentence_id", "quote"))
    require(choice.keys() == fields, "invalid claim fields")
    plan, rows = _sentences(case)
    if choice["action"] != "repair":
        plan["excluded"].append({"reason": choice["action"]})
        return plan
    key, quote = choice["sentence_id"], choice["quote"]
    require(key in rows, "unknown or stale sentence ID")
    row = rows[key]
    sentence = row["sentence"]
    pos = sentence.find(quote)
    require(
        pos >= 0 and pos == sentence.rfind(quote) and any(c.isalnum() for c in quote),
        "claim quote must identify a single exact passage in the sentence",
    )
    plan["target"] = _target(
        case,
        "claim",
        {
            **row,
            "rules": ["claim"],
            "span": selection._bytes(sentence, pos, pos + len(quote), row["start"]),
            "objective": (
                f"Check whether the brief supports “{quote}”. "
                "Remove only the unsupported claim. Preserve supported details, "
                "conditions and uncertainty. Add no facts."
            ),
        },
    )
    return plan


# The existing word pattern misses some prepositions and participles. A gerund
# can also name an activity, so abstaining here can exclude genuine noun strings.
_BOUNDARY = re.compile(
    r"\b(?:above|across|against|along|among|around|behind|below|beneath|beside|"
    r"between|beyond|despite|during|except|inside|near|off|onto|opposite|outside|"
    r"past|since|throughout|towards?|underneath|until|upon|via|within|without|"
    r"[a-z]+ing)\b",
    re.I,
)


def modifiers(case: Record) -> Record:
    """Withhold doubtful groups and select the first remaining safe phrase."""
    plan, rows = _prepare(case)
    if not rows:
        return plan
    source = selection._Source(case["D"])
    findings = selection._findings("modifiers", case["profile"], source.scanned)
    plan["findings"] = findings
    excluded = plan["excluded"]
    if not findings:
        excluded.append({"reason": "no-finding"})
    for group in selection._groups(source, findings, excluded):
        start, end = group["span"]
        row = selection._window(rows, start, end)
        phrase = source.data[start:end].decode()
        reason = row["reason"] or group["reason"]
        if not reason and _BOUNDARY.search(phrase):
            reason = "doubtful-modifiers"
        if reason or plan["target"]:
            excluded.append({**group, "reason": reason or "later"})
            continue
        plan["target"] = _target(
            case,
            "modifiers",
            {
                **group,
                **row,
                "objective": f"Could you unpack “{phrase}” to show how these words fit together?",
            },
        )
    return plan


def _repeatable(name: str, draft: str, replacement: str) -> bool:
    """Allow a single new whole occurrence of an existing plain name."""
    if not name[0].isupper() or not re.fullmatch(r"[^\W\d_]+(?:[ -][^\W\d_]+)*", name):
        return False
    word = re.compile(r"(?<!\w)" + re.escape(name) + r"(?!\w)")
    return bool(
        word.search(draft) and replacement.count(name) == 1 and word.search(replacement)
    )


def apply(case: Record, target: Record, method: str, answer: str) -> Record:
    """Permit a new name only after the original protected ranges pass validation."""
    result = patch.apply(case, target, method, answer)
    if (
        method != "L"
        or result["reason"] != "changed sentence boundaries or protected span"
    ):
        return result
    replacement = patch._answer(answer)
    assert replacement is not None
    draft, brief = case["D"], case["brief"]
    protected = brief["protected"]
    retain = [n for n in protected if not _repeatable(n, draft, replacement)]
    if retain == protected:
        return result
    prefix, suffix, before, index = patch._source(case, target, method)
    text = (prefix + replacement.encode() + suffix).decode()
    # Only the reparse of the new sentence can relax name protection. Original
    # bytes, repetitions, quotations and all source requirements stay in force.
    adjusted = {**case, "brief": {**brief, "protected": retain}}
    try:
        after = selection.windows(adjusted, text)
        patch._verify_sentence(before, after, index, replacement, text, prefix, suffix)
    except ValueError:
        return result
    report = compare(brief, case["contract"], {"D": draft, method: text})
    failures = hard_failures(report, method)
    if any(key.startswith("literal/") for key in failures + hard_failures(report, "D")):
        return result
    return {
        "status": "replace",
        "reason": "valid proposal with repeated name",
        "text": text,
        "text_sha256": raw(text.encode()),
        "report": report,
        "hard_failures": failures,
        "references": patch._references(before, "D", index)
        + patch._references(after, method, index),
    }
