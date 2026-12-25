"""Report the development screen, private evidence digests and paired votes."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from pathlib import Path

from benchmarks.feedback_report import screen_questions, summarize
from benchmarks.local_editing import Record, unlock, write

HERE = Path(__file__).resolve().parent
BASELINE = {
    "trial.terms": set(),
    "trial.reference": {"G019", "G022"},
    "trial.nested": {"G031", "T008"},
    "trial.modifiers": {"G031", "T008"},
    "trial.interruption": {"G031", "T008"},
    "trial.pairs": {"G031"},
    "trial.topic": {"S010"},
    "trial.emphasis": set(),
}


def screen(cases: list[Record]) -> Record:
    """Count editorial questions about the target of each trial."""
    return screen_questions(cases, HERE, BASELINE)


def report(root: Path) -> Record:
    """Separate the challenge edits from drafts written by the models."""
    result = summarize(root, HERE, BASELINE)
    cases = unlock(root, "evidence")["cases"]
    subsets: Record = {}
    for origin in ("authored", "generated"):
        subsets[origin] = {}
        for trial in BASELINE:
            rows = [c for c in cases if c["origin"] == origin and c["trial"] == trial]
            votes: Counter[int] = Counter()
            passages: dict[str, int] = defaultdict(int)
            changed_input = changed_output = 0
            for c in rows:
                case = result["cases"][c["id"]]
                changed_input += case["changed_input"]
                changed_output += case["changed_output"]
                paired = case["votes"]["C-B"]
                votes.update(paired)
                passages[c["brief_id"]] += sum(paired)
            subsets[origin][trial] = {
                "edits": len(rows),
                "changed_input": changed_input,
                "changed_output": changed_output,
                "wins": votes[1],
                "ties": votes[0],
                "losses": votes[-1],
                "helped_briefs": sorted(k for k, v in passages.items() if v > 0),
                "hurt_briefs": sorted(k for k, v in passages.items() if v < 0),
            }
    result["by_origin"] = subsets
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    write(args.destination, report(args.root))
