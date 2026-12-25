"""Blinded development readings for saved local edits, with source-paired scoring."""

from __future__ import annotations

import math
import random
from collections import defaultdict
from functools import lru_cache
from statistics import fmean, quantiles
from typing import Any

from benchmarks.evaluation_identity import diagnostic_sha256

Record = dict[str, Any]
Reading = tuple[Record, dict[str, str]]
Readings = dict[tuple[str, int, str], Reading]
METHODS = "DPBC"
CONTRASTS = ("C-P", "C-B", "C-D", "P-D")
FACTS = ("preserved", "contradicted", "missing", "unsupported", "unresolved")
BOOTSTRAP_SEED = 681
RESAMPLES = 10_000


def _comprehension_cases(cases: list[Record], rng: random.Random) -> set[str]:
    # Assign one model per brief, rotating within genre. Choose before looking
    # at completion status so a failed generation cannot alter the sample.
    by_genre: dict[str, dict[str, dict[str, list[str]]]] = {}
    for case in cases:
        if case["questions"]:
            models = by_genre.setdefault(case["genre"], {}).setdefault(
                case["brief_id"], {}
            )
            models.setdefault(case["model"], []).append(case["id"])
    selected = set()
    for briefs in by_genre.values():
        assignments = list(briefs.values())
        rng.shuffle(assignments)
        for i, models in enumerate(assignments):
            model = sorted(models)[i % len(models)]
            selected.add(rng.choice(models[model]))
    return selected


def blind(cases: list[Record], seed: int = 681) -> Record:
    """Create separate packets for each reading. Only export the packets to readers."""
    if (
        type(seed) is not int
        or not cases
        or len({c["id"] for c in cases}) != len(cases)
    ):
        raise ValueError("require an integer seed and cases with unique IDs")
    cases = sorted(cases, key=lambda c: c["id"])
    digest = diagnostic_sha256({"cases": cases})
    rng = random.Random(seed)  # noqa: S311 - repeatable permutations
    selected = _comprehension_cases(cases, rng)
    packets: list[Record] = []
    mapping = {}

    def add(case_id: str, slot: int, labels: Record, **packet: Any) -> None:
        packet["nonce"] = diagnostic_sha256(
            {"cases": digest, "permutation": rng.randbytes(16).hex()}
        )
        key = diagnostic_sha256(packet)
        packets.append({"hash": key, **packet})
        mapping[key] = {"case": case_id, "slot": slot, "labels": labels}

    for case in cases:
        outputs = case["outputs"]
        if set(outputs) != set(METHODS) or any(
            t is not None and (not isinstance(t, str) or not t.strip())
            for t in outputs.values()
        ):
            raise ValueError("require text or null for each method")
        versions = list(
            dict.fromkeys(outputs[m] for m in METHODS if outputs[m] is not None)
        )
        if outputs["D"] is None and versions:
            raise ValueError("cannot edit a failed draft")
        if not versions:
            continue
        rng.shuffle(versions)
        offset = len(versions) // 2
        for slot, order in enumerate((versions, versions[offset:] + versions[:offset])):
            texts = {str(i): text for i, text in enumerate(order, 1)}
            labels = {
                m: str(order.index(t) + 1) for m, t in outputs.items() if t is not None
            }
            prompt = {
                "audience": case["audience"],
                "purpose": case["purpose"],
                "versions": texts,
            }
            add(case["id"], slot, labels, task="ranking", **prompt)
            add(
                case["id"],
                slot,
                labels,
                task="fidelity",
                **prompt,
                brief=case["brief"],
                facts=list(case["facts"]),
                protected=list(case["protected"]),
            )
        if case["id"] in selected:
            for slot, method in enumerate(rng.sample("PC", 2)):
                if outputs[method] is not None:
                    add(
                        case["id"],
                        slot,
                        {method: "1"},
                        task="comprehension",
                        versions={"1": outputs[method]},
                        questions=[q["question"] for q in case["questions"]],
                    )
    rng.shuffle(packets)
    return {
        "seed": seed,
        "cases_sha256": digest,
        "packets": packets,
        "mapping": mapping,
        "comprehension_cases": sorted(selected),
    }


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _validate(rating: Record, packet: Record) -> None:
    if not all(
        _text(rating.get(k)) for k in ("reader", "reason", "exposure")
    ) or rating.get("type") not in ("human", "agent"):
        raise ValueError("require reader, reason, exposure and reader type")
    elapsed = rating.get("seconds", -1)
    if elapsed is not None and (
        type(elapsed) not in (int, float) or not math.isfinite(elapsed) or elapsed < 0
    ):
        raise ValueError("require nonnegative seconds or null")
    versions = packet["versions"]
    if packet["task"] == "ranking":
        tiers = rating.get("ranking")
        if not isinstance(tiers, list) or not all(
            isinstance(t, list) and t and all(map(_text, t)) for t in tiers
        ):
            raise ValueError("ranking requires ordered nonempty tiers")
        if sorted(label for tier in tiers for label in tier) != sorted(versions):
            raise ValueError("rank each label exactly once")
    elif packet["task"] == "fidelity":
        rows = rating.get("fidelity")
        if not isinstance(rows, dict) or set(rows) != set(versions):
            raise ValueError("require fidelity for each label")
        for label, row in rows.items():
            if not isinstance(row, dict) or type(row.get("material")) is not bool:
                raise ValueError("require a material error verdict for each label")
            facts, evidence = row.get("facts"), row.get("evidence")
            if (
                not isinstance(facts, list)
                or len(facts) != len(packet["facts"])
                or any(f not in FACTS for f in facts)
            ):
                raise ValueError("require a verdict for each fact")
            if not isinstance(evidence, list) or any(
                not _text(span) or span not in versions[label] for span in evidence
            ):
                raise ValueError("fidelity evidence must quote the passage exactly")
    else:
        for key, valid in (("answers", _text), ("correct", lambda v: type(v) is bool)):
            values = rating.get(key)
            if (
                not isinstance(values, list)
                or len(values) != len(packet["questions"])
                or not all(map(valid, values))
            ):
                raise ValueError(f"require {key} for every question")


def _readings(
    cases: dict[str, Record], data: Record, ratings: list[Record]
) -> Readings:
    packets = {p["hash"]: p for p in data["packets"]}
    readings: Readings = {}
    exposures: dict[tuple[str, str], tuple[str, int, bool]] = {}
    kinds: dict[str, str] = {}
    for rating in ratings:
        key = rating.get("packet") if isinstance(rating, dict) else None
        if not isinstance(key, str) or key not in packets:
            raise ValueError("unknown packet hash")
        packet, assignment = packets[key], data["mapping"][key]
        _validate(rating, packet)
        reader, kind = rating["reader"], rating["type"]
        case_id, slot, task = assignment["case"], assignment["slot"], packet["task"]
        case = cases[case_id]
        if kind == "agent" and case["split"] == "confirmation":
            raise ValueError("require human confirmation readings")
        if kinds.setdefault(reader, kind) != kind:
            raise ValueError("reader type changed")
        if (case_id, slot, task) in readings:
            raise ValueError("duplicate rating")
        exposure = (case_id, slot, task == "comprehension")
        if exposures.setdefault((reader, case["brief_id"]), exposure) != exposure:
            raise ValueError("reader exposed to another version of the same brief")
        readings[case_id, slot, task] = (rating, assignment["labels"])
    for task in ("ranking", "comprehension"):
        tasks = {r["type"] for key, (r, _) in readings.items() if key[2] == task}
        if len(tasks) > 1:
            raise ValueError(f"score human and agent {task} readings separately")
    for (case_id, slot, task), (rating, _) in readings.items():
        if task == "fidelity":
            rank = readings.get((case_id, slot, "ranking"))
            if not rank or rank[0]["reader"] != rating["reader"]:
                raise ValueError(
                    "fidelity requires a locked ranking from the same reader"
                )
    return readings


@lru_cache(maxsize=128)
def _interval(values: tuple[float, ...]) -> tuple[float, float] | None:
    if len(values) < 5:
        return None
    # Restart with the same seed for each contrast in stable source order.
    rng = random.Random(BOOTSTRAP_SEED)  # noqa: S311 - statistical resampling
    samples = (fmean(rng.choices(values, k=len(values))) for _ in range(RESAMPLES))
    cuts = quantiles(samples, n=40, method="inclusive")
    return cuts[0], cuts[-1]


def _summary(rows: list[Record], contrast: str, mode: str) -> Record:
    scores = {}
    votes = []
    missing = 0
    for row in rows:
        if mode == "completed" and any(m in row["failed"] for m in contrast.split("-")):
            continue
        vote = row["votes"][contrast]
        if vote is None:
            missing += 1
            if mode != "conservative":
                continue
            vote = -1
        votes.append(vote)
        scores[tuple(row[k] for k in ("group", "brief_id", "model", "id", "slot"))] = (
            vote
        )
    # Collapse readers, seeds, models, then briefs. Each source gets one vote.
    for _ in range(4):
        grouped = defaultdict(list)
        for key, value in scores.items():
            grouped[key[:-1]].append(value)
        scores = {key: fmean(group) for key, group in grouped.items()}
    sources = tuple(scores[key] for key in sorted(scores))
    interval = _interval(sources)
    return {
        "wins": votes.count(1),
        "ties": votes.count(0),
        "losses": votes.count(-1),
        "missing": missing,
        "groups": len(sources),
        "net": fmean(sources) if sources else None,
        "interval_95": list(interval) if interval else None,
    }


def _contrasts(rows: list[Record], mode: str = "workflow") -> Record:
    return {
        key: _summary(rows, key, mode)
        for key in CONTRASTS
        if mode != "conservative" or key.startswith("C-")
    }


def _votes(case: Record, ranking: Reading | None) -> Record:
    ranks = {}
    if ranking:
        rating, labels = ranking
        positions = {
            label: pos for pos, tier in enumerate(rating["ranking"]) for label in tier
        }
        ranks = {m: positions[label] for m, label in labels.items()}
    votes: dict[str, int | None] = {}
    for key in CONTRASTS:
        a, b = key.split("-")
        left, right = case["outputs"][a], case["outputs"][b]
        if (left is None) != (right is None):
            votes[key] = 1 if right is None else -1
        elif left is None or not ranking:
            votes[key] = None
        else:
            votes[key] = (ranks[a] < ranks[b]) - (ranks[a] > ranks[b])
    return votes


def _safety(cases: list[Record], readings: Readings) -> Record:
    # Keep disagreement unresolved. A failed edit never counts as error-free.
    by_model: Record = {}
    for model in sorted({case["model"] for case in cases}):
        by_model[model] = {}
        for method in METHODS:
            failures, omissions, errors, unresolved = [], [], [], []
            completed = 0
            for case in cases:
                if case["model"] != model:
                    continue
                key, text = case["id"], case["outputs"][method]
                if text is None:
                    failures.append(key)
                    continue
                completed += 1
                if any(literal not in text for literal in case["protected"]):
                    omissions.append(key)
                verdicts = []
                for slot in (0, 1):
                    reading = readings.get((key, slot, "fidelity"))
                    if reading:
                        rating, labels = reading
                        verdict = rating["fidelity"][labels[method]]
                        if "unresolved" not in verdict["facts"]:
                            verdicts.append(verdict["material"])
                if len(verdicts) != 2 or verdicts[0] != verdicts[1]:
                    unresolved.append(key)
                elif verdicts[0]:
                    errors.append(key)
            by_model[model][method] = {
                "completed": completed,
                "failed": failures,
                "protected_missing": omissions,
                "material_errors": errors,
                "unresolved": unresolved,
                "error_rate": len(errors) / completed
                if completed and not unresolved
                else None,
            }
    return by_model


def _comprehension(data: Record, readings: Readings) -> Record:
    pairs = []
    differences = []
    for case_id in data["comprehension_cases"]:
        pair: dict[str, float | None] = {"P": None, "C": None}
        for slot in (0, 1):
            reading = readings.get((case_id, slot, "comprehension"))
            if reading:
                rating, labels = reading
                pair[next(iter(labels))] = fmean(rating["correct"])
        p, c = pair["P"], pair["C"]
        if p is not None and c is not None:
            differences.append(c - p)
        pairs.append({"id": case_id, **pair})
    return {
        "cases": pairs,
        "paired": len(differences),
        "C-P": fmean(differences) if differences else None,
    }


def score(cases: list[Record], blind_data: Record, ratings: list[Record]) -> Record:
    """Verify the private export, then score locked ratings without running a model."""
    if diagnostic_sha256(blind_data) != diagnostic_sha256(
        blind(cases, blind_data.get("seed", 681))
    ):
        raise ValueError("case bytes, packets or private mapping changed")
    readings = _readings({c["id"]: c for c in cases}, blind_data, ratings)
    rows = []
    for case in sorted(cases, key=lambda c: c["id"]):
        for slot in (0, 1):
            rank = readings.get((case["id"], slot, "ranking"))
            rows.append(
                {
                    **{
                        k: case[k]
                        for k in (
                            "id",
                            "group",
                            "brief_id",
                            "seed",
                            "model",
                            "genre",
                            "flagged",
                            "changed",
                        )
                    },
                    "slot": slot,
                    "reader": rank[0]["reader"] if rank else None,
                    "failed": [m for m in METHODS if case["outputs"][m] is None],
                    "votes": _votes(case, rank),
                }
            )
    rated = {rating["packet"] for rating in ratings}
    report = {
        "overall": _contrasts(rows),
        "completed": _contrasts(rows, "completed"),
        "conservative": _contrasts(rows, "conservative"),
        "cases": rows,
        "safety": _safety(cases, readings),
        "comprehension": _comprehension(blind_data, readings),
        "missing": [p["hash"] for p in blind_data["packets"] if p["hash"] not in rated],
        "readers": {r["reader"]: r["type"] for r in ratings},
        "bootstrap": {
            "seed": BOOTSTRAP_SEED,
            "resamples": RESAMPLES,
            "unit": "source group",
        },
    }
    for key in ("model", "genre", "reader"):
        report[f"by_{key}"] = {
            name: _contrasts([r for r in rows if r[key] == name])
            for name in sorted({r[key] for r in rows if r[key] is not None})
        }
    for key in ("flagged", "changed"):
        report[key] = _contrasts([r for r in rows if r[key]])
    return report
