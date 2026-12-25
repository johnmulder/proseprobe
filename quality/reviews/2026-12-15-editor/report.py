"""Summarize the paired study and its separate probes without exporting prose."""

import argparse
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
from benchmarks.local_readings import _summary


def raw_preferences(root: Path, ratings: list[Record], votes: list[Record]) -> Record:
    """Add raw diagnostics versus prompt alone to the standard contrasts."""
    mapping = read(root / "private.json")["mapping"]
    rows = {(r["id"], r["slot"]): r for r in votes}
    for vote in votes:
        vote["votes"]["B-P"] = None
    for rating in ratings:
        if "ranking" not in rating:
            continue
        assignment = mapping[rating["packet"]]
        row = rows[assignment["case"], assignment["slot"]]
        ranks = {
            label: index
            for index, tier in enumerate(rating["ranking"])
            for label in tier
        }
        order = {m: ranks[lbl] for m, lbl in assignment["labels"].items()}
        value: int | None
        if "B" in order and "P" in order:
            value = int(order["B"] < order["P"]) - int(order["B"] > order["P"])
        else:
            value = int("B" in order) - int("P" in order) or None
        row["votes"]["B-P"] = value
    return _summary(votes, "B-P", "workflow")


def summarize(root: Path) -> Record:
    """Verify the rating export and retain separate denominators and costs."""
    ratings = read(root / "ratings.json")
    data = report(root, ratings)
    require(not data["missing"], "incomplete ratings")
    frozen = manifest(root)
    stage = unlock(root, "drafts")
    edits = unlock(root, "edits")
    probes = unlock(root, "probes")
    extra = unlock(root, "probe-edits")
    require(
        extra["probes"] == digest(probes)
        and extra["edits"] == digest(edits)
        and probes["drafts"] == digest(stage),
        "changed probes",
    )
    data["overall"]["B-P"] = raw_preferences(root, ratings, data["cases"])
    data["identity"] = {
        "manifest": digest(frozen),
        "study_script": hashlib.sha256(
            Path(__file__).with_name("study.py").read_bytes()
        ).hexdigest(),
        "prompt": digest(frozen["edit"]),
        "renderer": frozen["evaluator"]["editor_notes"],
        "head": frozen["builds"]["B"]["identity"]["git"]["head"],
        "scanner_and_benchmarks": frozen["builds"]["B"]["identity"]["source_sha256"],
        "profiles": digest(frozen["builds"]["B"]["policies"]),
        "requests": stage["jobs"],
        "models": {k: v["sha256"] for k, v in frozen["spec"]["models"].items()},
        "probes": digest(extra),
    }
    attempts = [a for r in extra["answers"].values() for a in r["attempts"]]
    data["probe_usage"] = {
        "requests": len(extra["answers"]),
        "status": Counter(a["status"] for a in attempts),
        **{
            k: round(sum(a[k] for a in attempts), 3)
            for k in ("seconds", "input_tokens", "output_tokens")
        },
    }
    data["groups"] = Counter(
        i.get("excluded", "shown") for r in stage["rows"] for i in r["feedback"]["C"]
    )
    data["identical_outputs"] = {}
    for pair in ("C-P", "C-B", "B-P", "P-D"):
        left, right = pair.split("-")
        data["identical_outputs"][pair] = sum(
            c["outputs"][left] is not None and c["outputs"][left] == c["outputs"][right]
            for c in edits["cases"]
        )
    data["diagnostic_counts"] = {
        "D": sum(len(r["scans"]["B"]["hashes"]) for r in stage["rows"] if r["scans"]),
        **{
            m: sum(
                len(edits["checks"][r["requests"][m]]["scans"]["B"]["hashes"])
                for r in stage["rows"]
                if r["requests"].get(m) in edits["checks"]
            )
            for m in "PBC"
        },
    }
    data["protected_changes"] = {
        m: [
            r["case"]["id"]
            for r in stage["rows"]
            if r["requests"]
            and edits["checks"].get(r["requests"][m], {}).get("protected_changes")
        ]
        for m in "PBC"
    }
    data["cases"] = [
        {
            k: v
            for k, v in r.items()
            if k in ("id", "brief_id", "model", "slot", "votes", "changed")
        }
        for r in data["cases"]
    ]
    return data


def main() -> None:
    """Export only aggregate results and anonymous case votes."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    write(
        args.output,
        {name: summarize(args.run / name) for name in ("generated", "authored")},
    )


if __name__ == "__main__":
    main()
