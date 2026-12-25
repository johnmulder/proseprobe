"""Compare existing economy rules on development passages under each profile."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any

from benchmarks.quality_scoring import scanner_text
from benchmarks.regression_gate import policy_identity
from benchmarks.rule_quality import prepare_evaluation_scan
from proseprobe.config import Config
from proseprobe.core.policy import filter_by_confidence
from proseprobe.core.reporter import format_results
from proseprobe.profiles import PROFILES

Record = dict[str, Any]
ECONOMY = frozenset({"V009", "V010", "V011", "V013"})
TARGETS = ECONOMY | {"G016", "G017", "G025", "S014"}


def _trial(profile: str, selection: frozenset[str], samples: list[Record]) -> Record:
    config, linter, _ = prepare_evaluation_scan(
        mode="production",
        config=Config(),
        profile=profile,
        select=",".join(sorted(selection)),
    )
    cases = {}
    path = Path("draft.md")
    for sample in samples:
        text = scanner_text(sample["text"].encode())
        issues = linter.check_content(text, path)
        visible = filter_by_confidence(
            {path: [issue for issue in issues if issue.rule_id in TARGETS]},
            config.min_confidence,
        )
        findings = [
            json.loads(line) for line in format_results(visible, "jsonl").splitlines()
        ]
        findings.sort(key=lambda f: (f["line"], f["column"], f["rule_id"]))

        actual = Counter(f["rule_id"] for f in findings)
        expected: Counter[str] = Counter(sample["expected"])
        disputed = actual & Counter(sample.get("disputed", []))
        cases[sample["id"]] = {
            "findings": findings,
            "correct": sorted((actual & expected).elements()),
            "missed": sorted((expected - actual).elements()),
            "spurious": sorted((actual - expected - disputed).elements()),
            "disputed": sorted(disputed.elements()),
        }

    counts = {
        key: sum(len(case[key]) for case in cases.values())
        for key in ("correct", "missed", "spurious", "disputed")
    }
    counts["documents"] = len(cases)
    counts["clean"] = sum(not case["findings"] for case in cases.values())
    return {
        "policy": policy_identity(config, Path.cwd()),
        "counts": counts,
        "cases": cases,
    }


def run(samples: list[Record]) -> dict[str, dict[str, Record]]:
    """Compare one-rule toggles and the four vocabulary rules enabled together.

    Each Markdown sample has id, text and a list of expected target IDs.
    Repeat an ID for each opportunity. Use disputed for unresolved labels.
    Scoring compares multiplicities within a passage. Inspect the saved spans
    and suggestions separately for location accuracy and editorial safety.
    A missed opportunity includes one absent through profile selection.
    Clean means no visible target findings, even if other rules fired.
    """
    if not samples:
        raise ValueError("provide development passages")
    ids = set()
    for sample in samples:
        key = sample["id"]
        if not isinstance(key, str) or not key.strip() or key in ids:
            raise ValueError("require unique nonempty sample IDs")
        ids.add(key)
        expected, disputed = sample["expected"], sample.get("disputed", [])
        for labels in (expected, disputed):
            if not isinstance(labels, list) or any(r not in TARGETS for r in labels):
                raise ValueError(f"{key}: require a list of target rule IDs")
        if set(expected).intersection(disputed):
            raise ValueError(f"{key}: separate expected and disputed uses of one rule")

    report = {}
    for name, profile in PROFILES.items():
        selections = {
            "baseline": profile.rules,
            **{rule: profile.rules ^ {rule} for rule in sorted(TARGETS)},
            "combined": profile.rules | ECONOMY,
        }
        report[name] = {
            trial: _trial(name, selection, samples)
            for trial, selection in selections.items()
        }
    return report
