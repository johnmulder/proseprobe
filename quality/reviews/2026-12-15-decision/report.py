"""Replay the step 9 decision from locked, private development runs."""

from __future__ import annotations

import argparse
import copy
import hashlib
from collections import Counter
from pathlib import Path

from benchmarks.local_editing import (
    Record,
    digest,
    manifest,
    read,
    report,
    require,
    unlock,
    write,
)
from benchmarks.local_readings import _contrasts

HERE = Path(__file__).resolve().parent


def adjudicate(cases: list[Record], safety: Record, rulings: list[Record]) -> Record:
    """Resolve only disputed texts. Keep the initial readings intact."""
    pending = {
        (case_id, method)
        for methods in safety.values()
        for method, row in methods.items()
        for case_id in row["unresolved"]
    }
    decisions: dict[tuple[str, str], str] = {}
    by_id = {case["id"]: case for case in cases}
    texts: dict[tuple[str, str], str] = {}
    for ruling in rulings:
        key = (ruling["id"], ruling["method"])
        require(
            key in pending and key not in decisions, "unexpected or duplicate ruling"
        )
        case_id, method = key
        text = by_id[case_id]["outputs"][method]
        require(text and ruling["sha256"] == digest(text), "ruling text mismatch")
        verdict = ruling["verdict"]
        require(verdict in ("ok", "error", "unresolved"), "unknown verdict")
        require(
            texts.setdefault((case_id, text), verdict) == verdict, "conflicting rulings"
        )
        decisions[key] = verdict
    require(decisions.keys() == pending, "missing ruling")

    result = copy.deepcopy(safety)
    for methods in result.values():
        for method, row in methods.items():
            disputed = row["unresolved"]
            row["material_errors"].extend(
                key for key in disputed if decisions[key, method] == "error"
            )
            row["unresolved"] = [
                key for key in disputed if decisions[key, method] == "unresolved"
            ]
            row["error_rate"] = (
                len(row["material_errors"]) / row["completed"]
                if row["completed"] and not row["unresolved"]
                else None
            )
    return result


def transitions(safety: Record) -> Record:
    """Compare known, completed factual outcomes on the same draft."""
    result = {}
    for model, methods in safety.items():
        contrasts = {}
        for pair in ("C-P", "C-B", "C-D", "P-D"):
            left, right = (methods[m] for m in pair.split("-"))
            excluded = set(
                left["failed"]
                + right["failed"]
                + left["unresolved"]
                + right["unresolved"]
            )
            a, b = set(left["material_errors"]), set(right["material_errors"])
            contrasts[pair] = {
                "new": sorted(a - b - excluded),
                "repaired": sorted(b - a - excluded),
                "unknown": sorted(excluded),
            }
        result[model] = contrasts
    return result


def summarize(root: Path, rulings: list[Record], frozen: Record) -> Record:
    """Verify the exact frozen run before computing supplementary comparisons."""
    study = manifest(root)
    name = study["spec"]["study"]
    binding = frozen["inputs"][name]
    require(
        digest(study) == binding["manifest"]
        and digest(study["spec"]) == binding["spec"]
        and study["jobs"] == binding["draft_requests"],
        "wrong step 9 manifest",
    )
    scores = report(root, read(root / "ratings.json"))
    require(not scores["missing"], "missing review packets")
    drafts = unlock(root, "drafts")
    edits = unlock(root, "edits")
    cases = edits["cases"]
    scores["after_review"] = adjudicate(cases, scores["safety"], rulings)
    scores["material_changes"] = transitions(scores["after_review"])
    scores["adjudication_digest"] = digest(rulings)
    scores["edit_requests"] = drafts["jobs"]
    profiles = {case["id"]: case["profile"] for case in cases}
    scores["by_profile"] = {
        name: _contrasts([r for r in scores["cases"] if profiles[r["id"]] == name])
        for name in sorted(set(profiles.values()))
    }
    comparisons = {}
    for pair in ("C-P", "C-B", "P-D", "C-D"):
        x, y = pair.split("-")
        comparisons[pair] = sum(
            c["outputs"][x] is not None and c["outputs"][x] == c["outputs"][y]
            for c in cases
        )
    scores["identical_texts"] = comparisons
    scores["feedback"] = {
        "drafts": sum(c["outputs"]["D"] is not None for c in cases),
        "flagged": sum(c["flagged"] for c in cases),
        "different_notes": [c["id"] for c in cases if c["changed"]],
        "sent": {
            m: [
                r["case"]["id"]
                for r in drafts["rows"]
                if r["requests"] and r["requests"][m] != r["requests"]["P"]
            ]
            for m in "BC"
        },
        "groups": {
            m: Counter(
                i.get("excluded", "shown")
                for r in drafts["rows"]
                for i in r["feedback"].get(m, [])
            )
            for m in "BC"
        },
    }
    counts = {}
    for build in "BC":
        counts[build] = {
            "D": sum(
                len(r["scans"][build]["hashes"]) for r in drafts["rows"] if r["scans"]
            )
        }
        for method in "PBC":
            counts[build][method] = sum(
                len(edits["checks"][key]["scans"][build]["hashes"])
                for r in drafts["rows"]
                if (key := r["requests"].get(method)) in edits["checks"]
            )
    scores["diagnostic_counts"] = counts
    scores["status"] = {
        "generation": Counter(
            a["status"]
            for r in drafts["rows"]
            if "generation" in r
            for a in r["generation"]["attempts"]
        ),
        "editing": Counter(
            a["status"] for r in edits["responses"].values() for a in r["attempts"]
        ),
    }
    return scores


def main() -> None:
    """Keep text, evidence excerpts and method mappings out of the public file."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    frozen = read(HERE / "freeze.json")
    require(
        hashlib.sha256((HERE / "protocol.md").read_bytes()).hexdigest()
        == frozen["protocol_sha256"],
        "protocol changed",
    )
    rulings = read(HERE / "adjudication.json")
    write(
        args.output,
        {
            name: summarize(args.root / name, rulings[name], frozen)
            for name in ("pilot", "challenges")
        },
    )


if __name__ == "__main__":
    main()
