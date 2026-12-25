"""Prepare, validate and evaluate offline single-sentence editing trials."""

import argparse
import json
from pathlib import Path

from benchmarks.local_editing import Record

from .batch import finish, prepare
from .design import freeze
from .readings import packets
from .report import score


def main() -> None:
    """Print text-free receipts. All model and reader inputs stay in private files."""
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    start = commands.add_parser("freeze")
    start.add_argument("study", type=Path)
    start.add_argument("root", type=Path)
    start.add_argument("--sample", choices=("generated", "authored"), required=True)
    start.add_argument("--worker", type=Path, required=True)
    for action in ("prepare", "finish"):
        submit = commands.add_parser(action)
        submit.add_argument("root", type=Path)
        submit.add_argument("answers", type=Path)
    blind = commands.add_parser("review")
    blind.add_argument("root", type=Path)
    blind.add_argument("--rankings", type=Path)
    report = commands.add_parser("score")
    report.add_argument("root", type=Path)
    report.add_argument("--ratings", type=Path)
    report.add_argument("--rulings", type=Path)
    args = parser.parse_args()
    result: Record
    try:
        match args.command:
            case "freeze":
                result = freeze(args.study, args.root, args.worker, args.sample)
            case "prepare":
                result = prepare(args.root, args.answers)
            case "finish":
                result = finish(args.root, args.answers)
            case "review":
                result = packets(args.root, args.rankings)
            case "score":
                result = score(args.root, args.ratings, args.rulings)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
