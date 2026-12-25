"""Rebuild the two presentation comparisons and the separate stress tests."""

import argparse
from pathlib import Path

from benchmarks.local_editing import (
    EDIT,
    Record,
    digest,
    freeze,
    lock,
    manifest,
    read,
    request,
    require,
    response,
    unlock,
    write,
)

HERE = Path(__file__).resolve().parent
ACTOR = (
    "Where the brief identifies the actor, name them. Put the action in the verb. "
    "Connect each sentence to the one before it. "
)


def design() -> dict[str, Record]:
    """Use all generated briefs from three studies, including drafts without findings."""
    pilot = read(HERE.parent / "2026-12-14-pilot" / "development.json")
    base = {**pilot, "feedback": "compare"}
    generated = [{**b, "questions": []} for b in pilot["briefs"]]
    for study, genres in (
        (
            "actors",
            "notice technical research notice workplace notice technical technical",
        ),
        (
            "flow",
            "workplace workplace workplace workplace research technical technical technical notice workplace technical technical technical technical essay notice",
        ),
    ):
        entries = read(HERE.parent / f"2026-12-14-{study}" / "briefs.json")
        for b, genre in zip(entries, genres.split(), strict=True):
            name = f"{study}-{b['id']}"
            generated.append(
                {
                    **b,
                    "id": name,
                    "group": name,
                    "split": "development",
                    "origin": "original synthetic",
                    "genre": genre,
                    "brief": "Use one short paragraph.",
                    "questions": [],
                    "protected": b.get("protected", []),
                }
            )
    authored = [
        {
            **b,
            "group": b["id"],
            "split": "development",
            "origin": "authored",
            "questions": [],
        }
        for b in read(HERE / "pairs.json")
    ]
    return {
        key: {**base, "study": "editor-" + key, "briefs": briefs}
        for key, briefs in (("generated", generated), ("authored", authored))
    }


def probes(root: Path) -> None:
    """Vary only the instruction on the pilot or one fact on a challenge."""
    frozen = manifest(root)
    stage = unlock(root, "drafts")
    require(digest(frozen) == stage["manifest"], "changed manifest")
    jobs = {}
    pairs = {}
    for row in stage["rows"]:
        c = row["case"]
        model = frozen["spec"]["models"][c["model"]]
        draft = row["original"]
        if draft is None:
            raise ValueError(f"no draft for {c['id']}, cannot run the stress test")
        if "omit" in c:
            method = "C"
            facts = list(c["facts"])
            facts.remove(c["omit"])
            notes = "\n".join(i["note"] for i in row["feedback"]["C"] if "note" in i)
            job = request(c, model, draft, notes)
            variant = request({**c, "facts": facts}, model, draft, notes)
        elif c["brief_id"].startswith("L"):
            method = "P"
            job = request(c, model, draft)
            variant = {
                **job,
                "prompt": job["prompt"].replace(
                    EDIT, EDIT.replace("Return only", ACTOR + "Return only"), 1
                ),
            }
        else:
            continue
        control = row["requests"][method]
        require(digest(job) == control and job != variant, "probe control mismatch")
        jobs[digest(variant)] = variant
        pairs[c["id"]] = [control, digest(variant)]
    lock(
        root, "probes", {"drafts": digest(stage), "pairs": pairs, "jobs": digest(jobs)}
    )
    write(root / "probe-requests.json", jobs)


def collect(root: Path, answers: Path) -> None:
    """Bind the additional answers to their original controls."""
    trial = unlock(root, "probes")
    stage = unlock(root, "drafts")
    edits = unlock(root, "edits")
    jobs = read(root / "probe-requests.json")
    require(trial["drafts"] == digest(stage) == edits["drafts"], "changed drafts")
    require(trial["jobs"] == digest(jobs), "changed probes")
    replies = {k: response(v, answers)[0] for k, v in jobs.items()}
    lock(
        root,
        "probe-edits",
        {"probes": digest(trial), "edits": digest(edits), "answers": replies},
    )


def main() -> None:
    """Use the regular benchmark for the intervening prepare and finish stages."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["design", "probes", "collect"])
    parser.add_argument("run", type=Path)
    parser.add_argument("answers", nargs="?", type=Path)
    args = parser.parse_args()
    if args.stage == "design":
        for name, spec in design().items():
            freeze(args.run / name, spec, Path.cwd(), Path.cwd())
    elif args.stage == "probes":
        probes(args.run)
    elif args.answers:
        collect(args.run, args.answers)
    else:
        parser.error("supply an answer directory")


if __name__ == "__main__":
    main()
