"""Run an offline development review from the repository root."""

import argparse
import json
from pathlib import Path

from benchmarks.local_editing import Record

from .analysis import score
from .archive import baseline
from .study import collect, compare, freeze
from .trial import review


def main() -> None:
    """Keep worker requests, editor decisions and blind ratings in separate stages."""
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("baseline")
    init = commands.add_parser("freeze")
    init.add_argument("recipe", type=Path)
    init.add_argument("run", type=Path)
    source = init.add_mutually_exclusive_group(required=True)
    source.add_argument("--archive", type=Path)
    source.add_argument("--worker", type=Path)
    jobs = commands.add_parser("import")
    jobs.add_argument("run", type=Path)
    jobs.add_argument("answers", type=Path)
    commands.add_parser("compare").add_argument("run", type=Path)
    editors = commands.add_parser("review")
    editors.add_argument("run", type=Path)
    phase = editors.add_mutually_exclusive_group()
    phase.add_argument("--decisions", type=Path)
    phase.add_argument("--rankings", type=Path)
    phase.add_argument("--questions", action="store_true")
    phase.add_argument("--resolutions", type=Path)
    grade = commands.add_parser("score")
    grade.add_argument("run", type=Path)
    grade.add_argument("ratings", type=Path, nargs="?")
    grade.add_argument("--rulings", type=Path)
    args = parser.parse_args()
    result: Record
    try:
        match args.command:
            case "baseline":
                result = baseline()
            case "freeze":
                result = freeze(
                    args.recipe, args.run, evidence=args.archive, worker=args.worker
                )
            case "import":
                result = collect(args.run, args.answers)
            case "compare":
                result = compare(args.run)
            case "review":
                result = review(
                    args.run,
                    decisions=args.decisions,
                    rankings=args.rankings,
                    questions=args.questions,
                    resolutions=args.resolutions,
                )
            case "score":
                result = score(args.run, args.ratings, args.rulings)
    except (OSError, KeyError, TypeError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
