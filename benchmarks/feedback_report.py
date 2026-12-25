"""Summarize the development trial without exporting private drafts or mappings."""

from __future__ import annotations

from collections import Counter
from pathlib import Path

from benchmarks.feedback_study import evaluate
from benchmarks.local_editing import Record, digest, read, require, unlock


def screen_questions(
    cases: list[Record], here: Path, baseline_rules: dict[str, set[str]]
) -> Record:
    """Count questions by intent, once per authored source across both models."""
    reviews = read(here / "opportunities.json")
    decisions: Record = {}
    for row in cases:
        case = row["case"]
        if case["origin"] != "authored":
            continue
        key = case["brief_id"]
        trial = case["trial"]
        eligible = baseline_rules[trial]
        shown = {}
        for method, run in row["runs"].items():
            rules = eligible if method == "B" else eligible | {trial}
            shown[method] = any(
                "note" in item
                and (rules.intersection(item["rules"]) or item.get("guide") == trial)
                for item in run["history"]
            )
        require(
            decisions.setdefault(key, shown) == shown,
            "model-dependent authored prompts",
        )
    require(set(reviews) == set(decisions), "missing prior review")
    totals: Record = {}
    for group in sorted({key[0] for key in decisions}):
        totals[group] = {}
        for method in ("B", "C"):
            counts = Counter(correct=0, missed=0, spurious=0, disputed=0, quiet=0)
            for key, shown in decisions.items():
                if key[0] != group:
                    continue
                verdict = reviews[key]["verdict"]
                if verdict == "disputed":
                    counts["disputed"] += 1
                elif verdict == "ask":
                    counts["correct" if shown[method] else "missed"] += 1
                else:
                    require(verdict == "skip", "unknown verdict")
                    counts["spurious" if shown[method] else "quiet"] += 1
            totals[group][method] = dict(counts)
    return {"counts": totals, "questions": decisions}


def summarize(root: Path, here: Path, baseline_rules: dict[str, set[str]]) -> Record:
    """Count different edits separately from different prompts and reader votes."""
    trial = unlock(root, "trial")
    design = unlock(root, "design")
    require(trial["design"] == digest(design), "changed design")
    require(
        design["prior_review"] == digest(read(here / "opportunities.json")),
        "changed prior review",
    )
    evidence = unlock(root, "evidence")
    ratings = read(root / "ratings.json")
    scores = evaluate(root, ratings)
    require(not scores["missing"], "incomplete reading")
    output = {
        k: scores[k]
        for k in ("overall", "by_genre", "by_model", "safety", "bootstrap", "readers")
    }
    if scores["comprehension"]["cases"]:
        output["comprehension"] = scores["comprehension"]
        output["by_reader"] = scores["by_reader"]
    output["screen"] = screen_questions(trial["cases"], here, baseline_rules)
    output["digests"] = {
        "runtime": trial["runtime"]["source_sha256"],
        "driver": trial["driver"],
        "requests": trial["requests"],
        "design": trial["design"],
        "prior_review": design["prior_review"],
        "evidence": digest(evidence),
        "ratings": digest(ratings),
    }
    output["models"] = {m: c["sha256"] for m, c in trial["models"].items()}
    output["draft_requests"] = len(trial["drafts"])
    output["edit_requests"] = len(evidence["answers"])
    usage: Record = {}
    for row in trial["cases"]:
        model = row["case"]["model"]
        for method, key in row["keys"].items():
            attempts = evidence["answers"][key]["attempts"]
            counters = usage.setdefault(model, {}).setdefault(method, Counter())
            for attempt in attempts:
                for k in ("input_tokens", "output_tokens", "seconds"):
                    counters[k] += attempt[k]
            counters["seconds"] = round(counters["seconds"], 3)
    output["usage"] = usage
    output["cases"] = {}
    for case in evidence["cases"]:
        votes = [r["votes"] for r in scores["cases"] if r["id"] == case["id"]]
        output["cases"][case["id"]] = {
            "changed_input": case["changed"],
            "changed_output": case["outputs"]["C"] != case["outputs"]["B"],
            "votes": {k: [v[k] for v in votes] for k in votes[0]},
        }
    return output
