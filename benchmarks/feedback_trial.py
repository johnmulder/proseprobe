"""Compose one isolated development intervention with the pilot's fixed renderer."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from benchmarks.actor_questions import actor_questions
from benchmarks.buried_actions import action_prompts
from benchmarks.discourse_trial import discourse_questions
from benchmarks.economy_trial import ECONOMY, TARGETS
from benchmarks.editor_notes import NOTE_BUDGET
from benchmarks.evaluation_identity import diagnostic_sha256
from benchmarks.first_use import term_questions
from benchmarks.local_editing import render
from benchmarks.reading_effort import effort_questions
from benchmarks.rule_quality import prepare_evaluation_scan
from benchmarks.style_advisories import advisories
from proseprobe.config import Config
from proseprobe.core.policy import filter_by_confidence
from proseprobe.core.reporter import format_results
from proseprobe.parsers.prose import iter_prose_sentences
from proseprobe.profiles import PROFILES
from proseprobe.rules._phrases import iter_contiguous_matches

Record = dict[str, Any]
EFFORT = {"trial.nested", "trial.modifiers", "trial.interruption", "trial.pairs"}
EMPHASIS = (
    "What does the reader know? What does the paragraph establish? "
    "What deserves the last position? Read for rhythm. Keep deliberate repetition, shifts and punch lines."
)

# Evidence of a physical object or punctuation is required. Absence of a
# suggested replacement alone also describes uncertain and quoted language.
_LITERAL = tuple(
    re.compile(pattern, re.IGNORECASE)
    for pattern in (
        r"\b(?:use|with|insert|remove|replace|type|two)\s+(?P<term>underscores)\b",
        r"\b(?:dog['\u2019]s|her|his|its|current|wiring|safety|the|a)\s+(?P<term>harness)\b",
        r"\b(?P<term>harness)\s+(?:strap|buckle|clip|leash)\b",
        r"\b(?:strap|scarf|stitching|fabric|sleeve|cloth|yarn|thread|seam)\b"
        r"(?:\s+[\w'\u2019-]+){0,6}\s+(?:is|was|started|kept)\s+(?P<term>unraveling)\b",
    )
)


def literal_positions(text: str, filename: str = "draft.md") -> set[tuple[int, int]]:
    """Locate only the candidate word, using the scanner's mapped prose."""
    return {
        sentence.source_position(match.start("term"))
        for sentence in iter_prose_sentences(text, filename)
        for pattern in _LITERAL
        for match in iter_contiguous_matches(
            sentence, sentence.source_text(text), filename, pattern
        )
    }


def _overlaps(a: Record, b: Record) -> bool:
    """Intersect half-open source spans, leaving threshold summaries alone."""
    if not a["end_column"] or not b["end_column"]:
        return False
    return (a["line"], a["column"]) < (
        b["end_line"] or b["line"],
        b["end_column"],
    ) and (b["line"], b["column"]) < (a["end_line"] or a["line"], a["end_column"])


def feedback(
    text: str,
    profile: str,
    trial: str,
    protected: list[str],
    *,
    facts: tuple[str, ...] = (),
    known: tuple[str, ...] = (),
) -> Record:
    """Compare the profile with exactly one toggle, retaining raw evidence."""
    selected = PROFILES[profile].rules
    if trial == "combined":
        selected = selected | ECONOMY
    elif trial in TARGETS:
        selected = selected ^ {trial}
    elif trial not in {
        "baseline",
        "literal",
        "trial.series",
        "trial.outcome",
        "trial.action",
        "trial.actor",
        "trial.terms",
        "trial.reference",
        "topic.baseline",
        "trial.topic",
        "trial.emphasis",
        *EFFORT,
    }:
        raise ValueError("unknown intervention")

    config, linter, _ = prepare_evaluation_scan(
        mode="production",
        config=Config(),
        profile=profile,
        select=",".join(sorted(selected)),
    )
    path = Path("draft.md")
    issues = filter_by_confidence(
        {path: linter.check_content(text, path)}, config.min_confidence
    )
    raw = [json.loads(line) for line in format_results(issues, "jsonl").splitlines()]
    extra = []
    if trial == "trial.action":
        extra = action_prompts(text, facts=facts)
    elif trial == "trial.actor":
        extra = actor_questions(text, raw)
    elif trial == "trial.terms":
        extra = term_questions(text, known, protected=tuple(protected))
    elif trial in EFFORT:
        extra = effort_questions(text, trial)
    elif trial == "trial.reference":
        extra = discourse_questions(text, raw, trial, protected=tuple(protected))
    elif trial in {"trial.topic", "topic.baseline"}:
        extra = discourse_questions(
            text, raw, "trial.topic", protected=tuple(protected)
        )
    elif trial in {"trial.series", "trial.outcome"}:
        extra = [a for a in advisories(text) if a["rule_id"] == trial]
    positions = literal_positions(text) if trial == "literal" else set()
    suppressed = [
        f
        for f in raw
        if f["rule_id"] == "V001"
        and f["suggestion"] is None
        and (f["line"], f["column"]) in positions
    ]
    # Keep the precise noun or requirement span for the editor. Preserve
    # original coordinates and hashes even for longer production matches.
    merged: dict[str, list[Record]] = {}
    if trial in {"trial.action", "trial.actor", "trial.reference", "trial.pairs"}:
        for prompt in extra:
            for finding in raw:
                if (
                    trial in {"trial.reference", "trial.pairs"}
                    and finding["rule_id"] != prompt["source_rule"]
                ):
                    continue
                if not _overlaps(prompt, finding):
                    continue
                if prompt["message"]:
                    merged.setdefault(diagnostic_sha256(prompt), []).append(finding)
                elif finding["rule_id"] != prompt["source_rule"]:
                    continue
                suppressed.append(finding)
    visible = []
    hashes = []
    # S010 is normally omitted as a summary. Anchor both sides of this
    # comparison on its opening word, retaining the original summary hash.
    topics = {
        (r["line"], r["column"]): r for r in extra if r["rule_id"] == "trial.topic"
    }
    for f in raw:
        if f in suppressed:
            continue
        row = f
        topic = topics.get((f["line"], f["column"]))
        if f["rule_id"] == "S010" and topic and topic["editable"]:
            if trial == "trial.topic" and not topic["keep"]:
                suppressed.append(f)
                continue
            row = {
                **f,
                "end_column": topic["end_column"],
                "message": "Do the repeated openings help readers follow the topic?",
            }
        visible.append(row)
        hashes.append(diagnostic_sha256(f))
    for prompt in extra:
        if prompt["message"]:
            visible.append(prompt)
            hashes.append(diagnostic_sha256(prompt))
    notes, history = render(
        {
            "stdout": "\n".join(json.dumps(f) for f in visible),
            "hashes": hashes,
        },
        text,
        protected,
    )
    # Trial prompts already end in punctuation. The common renderer expects
    # a fragment and supplies its own period.
    for item in history:
        for key in list(item["hashes"]):
            for original in merged.get(key, []):
                item["rules"].append(original["rule_id"])
                item["hashes"].append(diagnostic_sha256(original))
        if (
            extra
            and "note" in item
            and (trial in item["rules"] or (topics and "S010" in item["rules"]))
        ):
            old = item["note"]
            item["note"] = old.replace("?. Does", "? Does").replace(".. Does", ". Does")
            notes = notes.replace(old, item["note"])
    # This is a general invitation to read the draft, never a diagnosis.
    if trial == "trial.emphasis":
        combined = (notes + "\n" + EMPHASIS).lstrip()
        if len(combined.encode()) <= NOTE_BUDGET:
            notes = combined
            history.append(
                {"guide": trial, "note": EMPHASIS, "rules": [], "hashes": []}
            )
        else:
            history.append(
                {"guide": trial, "excluded": "budget", "rules": [], "hashes": []}
            )
    return {
        "trial": trial,
        "profile": profile,
        "selection": sorted(selected),
        "raw": raw,
        "trial_findings": extra,
        "withheld": [diagnostic_sha256(f) for f in suppressed],
        "history": history,
        "notes": notes,
    }
