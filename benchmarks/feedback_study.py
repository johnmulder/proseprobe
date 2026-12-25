"""Run paired, single-intervention editing studies on private development data."""

from __future__ import annotations

import argparse
import hashlib
import random
from pathlib import Path

from benchmarks.evaluation_identity import runtime_identity
from benchmarks.feedback_trial import feedback
from benchmarks.local_editing import (
    SEED,
    Record,
    digest,
    lock,
    read,
    request,
    require,
    response,
    unlock,
    write,
)
from benchmarks.local_readings import blind, score


def prepare_edits(
    root: Path, models: Record, tasks: list[Record], provenance: Record
) -> None:
    """Freeze feedback and distinct requests for each model's source drafts."""
    cases = []
    jobs = {}
    rng = random.Random(SEED)  # noqa: S311 - fixed within-case order
    for c in tasks:
        source = c["draft"]
        runs = {
            k: feedback(
                source,
                c["profile"],
                trial,
                c["protected"],
                facts=tuple(c["facts"]),
                known=tuple(c.get("known", ())),
            )
            for k, trial in (
                ("B", "topic.baseline" if c["trial"] == "trial.topic" else "baseline"),
                ("C", c["trial"]),
            )
        }
        keys = {}
        for method in rng.sample("PBC", 3):
            job = request(
                c,
                models[c["model"]],
                source,
                runs[method]["notes"] if method != "P" else "",
            )
            key = digest(job)
            keys[method] = key
            jobs[key] = job
        cases.append({"case": c, "runs": runs, "keys": keys})
    require(len({v["case"]["id"] for v in cases}) == len(cases), "duplicate case")
    lock(
        root,
        "trial",
        {
            **provenance,
            "models": models,
            "cases": cases,
            "requests": digest(jobs),
            "order": list(jobs),
            "runtime": runtime_identity(),
        },
    )
    write(root / "requests.json", jobs)


def _tasks(data: Record) -> list[str]:
    return sorted({p["task"] for p in data["packets"]})


def collect(root: Path, answers: Path) -> None:
    """Verify worker responses and separate blinded packets from method names."""
    trial = unlock(root, "trial")
    jobs = read(root / "requests.json")
    require(
        digest(jobs) == trial["requests"]
        and list(jobs) == trial["order"]
        and all(k == digest(v) for k, v in jobs.items()),
        "changed requests",
    )
    receipts = {k: response(v, answers) for k, v in jobs.items()}
    cases = []
    for row in trial["cases"]:
        keys = row["keys"]
        c = row["case"]
        outputs = {"D": c["draft"], **{m: receipts[key][1] for m, key in keys.items()}}
        cases.append(
            {
                **c,
                "outputs": outputs,
                "flagged": any(r["notes"] for r in row["runs"].values()),
                "changed": keys["C"] != keys["B"],
            }
        )
    packets = blind(cases, SEED)
    lock(
        root,
        "evidence",
        {
            "trial": digest(trial),
            "cases": cases,
            "answers": {k: v[0] for k, v in receipts.items()},
            "packets": digest(packets),
        },
    )
    write(root / "private.json", packets["mapping"])
    for task in _tasks(packets):
        write(
            root / (task + ".json"),
            [p for p in packets["packets"] if p["task"] == task],
        )


def evaluate(root: Path, ratings: list[Record]) -> Record:
    """Verify the evidence and score paired ratings."""
    result = unlock(root, "evidence")
    require(digest(unlock(root, "trial")) == result["trial"], "changed trial")
    data = blind(result["cases"], SEED)
    require(
        result["packets"] == digest(data)
        and read(root / "private.json") == data["mapping"],
        "changed labels",
    )
    for task in _tasks(data):
        expected = [p for p in data["packets"] if p["task"] == task]
        require(read(root / (task + ".json")) == expected, "changed reading packet")
    return score(result["cases"], data, ratings)


def design_study(root: Path, here: Path) -> None:
    """Assign each brief to both models before seeing the generated prose."""
    models = read(here.parent / "2026-12-14-pilot" / "development.json")["models"]
    jobs = {}
    tasks = []
    sources = read(here / "pairs.json") + read(here / "briefs.json")
    for entry in sources:
        authored = "draft" in entry
        for model, settings in models.items():
            task = {
                **entry,
                "id": f"{model}-{entry['id']}",
                "brief_id": entry["id"],
                "model": model,
                "seed": SEED,
                "split": "development",
                "origin": "authored" if authored else "generated",
                "group": entry.get("group", entry["id"]),
                "genre": entry.get("genre", entry["id"][0]),
                "brief": entry.get(
                    "brief", "Keep the original viewpoint and any section headings."
                )
                if authored
                else "Use one short paragraph.",
                "protected": entry.get("protected", []),
                "questions": entry.get("questions", []),
            }
            if not authored:
                job = request(task, settings)
                task["draft_key"] = digest(job)
                jobs[digest(job)] = job
            tasks.append(task)
    require(len({task["id"] for task in tasks}) == len(tasks), "duplicate task")
    require(
        set(read(here / "opportunities.json"))
        == {c["brief_id"] for c in tasks if c["origin"] == "authored"},
        "missing prior review",
    )
    root.mkdir(mode=0o700, parents=True, exist_ok=False)
    lock(
        root,
        "design",
        {
            "models": models,
            "tasks": tasks,
            "requests": digest(jobs),
            "prior_review": digest(read(here / "opportunities.json")),
        },
    )
    write(root / "drafts.json", jobs)


def prepare_study(root: Path, answers: Path, here: Path) -> None:
    """Verify draft receipts before preparing the edit requests."""
    design_data = unlock(root, "design")
    jobs = read(root / "drafts.json")
    require(digest(jobs) == design_data["requests"], "changed draft requests")
    receipts = {}
    tasks = []
    for task in design_data["tasks"]:
        if "draft_key" in task:
            key = task["draft_key"]
            require(key == digest(jobs[key]), "changed draft")
            receipts[key], draft = response(jobs[key], answers)
            require(draft, "failed draft, do not omit or replace")
            task = {**task, "draft": draft}
        tasks.append(task)
    prepare_edits(
        root,
        design_data["models"],
        tasks,
        {
            "driver": hashlib.sha256((here / "study.py").read_bytes()).hexdigest(),
            "design": digest(design_data),
            "drafts": receipts,
        },
    )


def study_cli(here: Path) -> None:
    """Run a single stage, keeping source materials and private exports separate."""
    parser = argparse.ArgumentParser(description="Compare paired local edits")
    parser.add_argument("action", choices=["design", "prepare", "collect", "score"])
    parser.add_argument("root", type=Path)
    parser.add_argument("source", type=Path, nargs="?")
    args = parser.parse_args()
    if args.action == "design":
        design_study(args.root, here)
    elif args.source is None:
        parser.error("supply an answer directory or ratings file")
    elif args.action == "prepare":
        prepare_study(args.root, args.source, here)
    elif args.action == "collect":
        collect(args.root, args.source)
    else:
        write(args.root / "score.json", evaluate(args.root, read(args.source)))
