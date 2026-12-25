"""Reproduce the step 5 controlled comparisons from local model answers."""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path

from benchmarks.feedback_study import collect, evaluate, prepare_edits
from benchmarks.local_editing import SEED, read, require, write

HERE = Path(__file__).resolve().parent
MODELS = HERE.parent / "2026-12-14-pilot" / "development.json"


def prepare(root: Path) -> None:
    """Freeze case assignments, scanner feedback and distinct model requests."""
    models = read(MODELS)["models"]
    tasks = read(HERE / "tasks.json")
    pairs = read(HERE / "pairs.json")
    cases = []
    for t in tasks:
        require(
            any(t["draft"] == pair[0] for pair in pairs[t["trial"]]), "pair mismatch"
        )
        for name in models:
            cases.append(
                {
                    **t,
                    "brief_id": t["id"],
                    "id": f"{name}-{t['id']}",
                    "model": name,
                    "seed": SEED,
                }
            )
    root.mkdir(mode=0o700, parents=True, exist_ok=False)
    prepare_edits(
        root,
        models,
        cases,
        {"driver": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["prepare", "collect", "score"])
    parser.add_argument("root", type=Path)
    parser.add_argument("source", type=Path, nargs="?")
    args = parser.parse_args()
    if args.action == "prepare":
        prepare(args.root)
    elif args.source is None:
        parser.error("supply an answer directory or ratings file")
    elif args.action == "collect":
        collect(args.root, args.source)
    else:
        write(args.root / "score.json", evaluate(args.root, read(args.source)))
