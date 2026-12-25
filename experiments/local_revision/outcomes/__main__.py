"""Run a source-grounded editing comparison from private offline receipts."""

import argparse
import json
from pathlib import Path

from benchmarks.local_editing import Record

from . import batch, comprehension, design, evaluate, report


def _run(args: argparse.Namespace) -> Record:
    root = args.root
    match args.command:
        case "freeze":
            return design.freeze(args.study, root, args.worker)
        case "select":
            return batch.select(root, args.answers)
        case "prepare":
            return batch.prepare(root, args.choices)
        case "finish":
            return evaluate.finish(root, args.answers)
        case "review":
            return evaluate.review(root, args.rankings)
        case "read":
            frozen, _, results = evaluate.evidence(root)
            if args.answers is not None:
                return comprehension.grade(root, frozen, results, args.answers)
            return comprehension.prepare(root, frozen, results)
        case "review-score":
            return report.reviewer_score(root, args.ratings, args.rulings)
        case "score":
            return report.score(
                root, args.ratings, args.rulings, args.answers, args.grades
            )
        case _:
            raise ValueError("unknown command")


def main() -> None:
    """Only emit counts and digests. Keep assigned texts and decisions private."""
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    start = commands.add_parser("freeze")
    start.add_argument("study", type=Path)
    start.add_argument("root", type=Path)
    start.add_argument("--worker", type=Path, required=True)
    for action, field in (
        ("select", "answers"),
        ("prepare", "choices"),
        ("finish", "answers"),
    ):
        sub = commands.add_parser(action)
        sub.add_argument("root", type=Path)
        sub.add_argument(field, type=Path)
    for action, fields in (
        ("review", ["rankings"]),
        ("read", ["answers"]),
        ("score", ["ratings", "rulings", "answers", "grades"]),
    ):
        sub = commands.add_parser(action)
        sub.add_argument("root", type=Path)
        for name in fields:
            sub.add_argument("--" + name, type=Path)
    pilot = commands.add_parser("review-score")
    pilot.add_argument("root", type=Path)
    pilot.add_argument("ratings", type=Path)
    pilot.add_argument("--rulings", type=Path)
    args = parser.parse_args()
    try:
        data = _run(args)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.error(str(error))
    print(json.dumps(data, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
