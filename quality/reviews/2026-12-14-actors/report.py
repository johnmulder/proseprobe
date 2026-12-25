"""Report the development screen, private evidence digests and paired votes."""

from __future__ import annotations

import argparse
from pathlib import Path

from benchmarks.feedback_report import screen_questions, summarize
from benchmarks.local_editing import Record, write

HERE = Path(__file__).resolve().parent
BASELINE = {
    "trial.action": {"G011", "V011"},
    "trial.actor": {"G014", "G024"},
}


def screen(cases: list[Record]) -> Record:
    """Count editorial questions about the target of each trial."""
    return screen_questions(cases, HERE, BASELINE)


def report(root: Path) -> Record:
    """Check the full set of readings before summarizing votes."""
    return summarize(root, HERE, BASELINE)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    write(args.destination, report(args.root))
