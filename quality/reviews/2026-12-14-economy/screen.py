"""Review all 67 matched pairs, including clean controls and disputed calls."""

from __future__ import annotations

import argparse
from pathlib import Path

from benchmarks.economy_trial import TARGETS, run
from benchmarks.feedback_trial import feedback
from benchmarks.local_editing import Record, read, require, write

HERE = Path(__file__).resolve().parent


def screen() -> Record:
    """Keep reader disagreements separate from accepted opportunities."""
    pairs = read(HERE / "pairs.json")
    labels = read(HERE / "reader.json")
    passages = []
    extras = {}
    for rule, examples in pairs.items():
        for index, (pair, ratings) in enumerate(
            zip(examples, labels[rule], strict=True), 1
        ):
            for side, (text, mark) in enumerate(zip(pair, ratings, strict=True)):
                key = f"{rule}-{index}-{side}"
                opportunities = []
                if side == 0 and rule in TARGETS:
                    opportunities = [rule]
                if side == 0 and rule == "combined":
                    opportunities = ["V009", "V011", "V010"]
                disputed = bool(opportunities) != (mark == "economy")
                require(not disputed or opportunities, "unassigned opportunity")
                passages.append(
                    {
                        "id": key,
                        "text": text,
                        "expected": [] if disputed else opportunities,
                        "disputed": opportunities if disputed else [],
                    }
                )
                if rule not in TARGETS and rule != "combined":
                    run_data = feedback(text, "general", rule, [])
                    extras[key] = {
                        "reader": mark,
                        "intended": side == 0,
                        "signaled": bool(
                            run_data["withheld"] or run_data["trial_findings"]
                        ),
                        "feedback": run_data,
                    }
    return {"profiles": run(passages), "additional": extras}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    write(parser.parse_args().output, screen())
