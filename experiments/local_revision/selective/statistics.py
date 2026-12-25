"""Paired estimates for one selective editing policy and one source population."""

from collections import defaultdict
from statistics import fmean

from benchmarks.local_editing import Record, require
from benchmarks.local_readings import _interval

METHODS = "DPGWL"
CONTRASTS = ("L-P", "L-D", "L-W", "W-G", "G-P", "P-D")


def _usable(result: Record) -> bool:
    return result["verdict"] == "ok" and not result["hard_failures"]


def _votes(left: Record, right: Record) -> tuple[int, ...]:
    """A single failure loses both votes. Two failures supply no comparison."""
    if left["sha256"] is None:
        return () if right["sha256"] is None else (-1, -1)
    if right["sha256"] is None:
        return (1, 1)
    return tuple(
        int(a < b) - int(a > b)
        for a, b in zip(left["ranks"], right["ranks"], strict=True)
    )


def _method(rows: list[Record], method: str) -> Record:
    outcomes = [(r["methods"][method], r["methods"]["D"]) for r in rows]
    completed = [(x, d) for x, d in outcomes if x["sha256"] is not None]
    unchanged = [x for x, d in completed if x["sha256"] == d["sha256"]]
    return {
        "assigned": len(rows),
        "completed": len(completed),
        "failed": len(rows) - len(completed),
        "material": sum(x["verdict"] == "error" for x, _ in completed),
        "unresolved": sum(x["verdict"] == "unresolved" for x, _ in completed),
        "newly_harmed": sum(
            d["verdict"] == "ok" and x["verdict"] == "error" for x, d in completed
        ),
        "repaired": sum(
            d["verdict"] == "error" and x["verdict"] == "ok" for x, d in completed
        ),
        "hard_failures": sum(bool(x["hard_failures"]) for x, _ in completed),
        "usable": sum(_usable(x) for x, _ in completed),
        "joint": sum(
            _usable(x) and d["sha256"] is not None and _votes(x, d) == (1, 1)
            for x, d in completed
        ),
        "accurate_unchanged": sum(x["verdict"] == "ok" for x in unchanged),
        "usable_unchanged": sum(_usable(x) for x in unchanged),
    }


def _sources(rows: list[Record], scores: list[float | None]) -> tuple[float, ...]:
    """Average seeds within models, then models within each independent brief."""
    seeds: dict[tuple[str, str], list[float]] = defaultdict(list)
    for row, score in zip(rows, scores, strict=True):
        if score is not None:
            seeds[row["group"], row["model"]].append(score)
    models: dict[str, list[float]] = defaultdict(list)
    for (group, _), values in seeds.items():
        models[group].append(fmean(values))
    # Each contrast uses the same source order and seeded bootstrap draws.
    return tuple(fmean(models[group]) for group in sorted(models))


def _mean(values: tuple[float, ...]) -> float | None:
    return fmean(values) if values else None


def _bounds(values: tuple[float, ...], intervals: bool) -> list[float] | None:
    bounds = _interval(values) if intervals else None
    return list(bounds) if bounds else None


def _comparison(rows: list[Record], pair: str, intervals: bool) -> Record:
    a, b = pair.split("-")
    votes: list[int] = []
    paired: list[int] = []
    scores: list[float | None] = []
    completed: list[float | None] = []
    differences: list[float | None] = []
    for row in rows:
        left, right = row["methods"][a], row["methods"][b]
        case = _votes(left, right)
        votes.extend(case)
        scores.append(fmean(case) if case else None)
        both = left["sha256"] is not None and right["sha256"] is not None
        if both:
            paired.extend(case)
        completed.append(fmean(case) if both else None)
        differences.append(int(_usable(left)) - int(_usable(right)))
    net = _sources(rows, scores)
    conservative = _sources(rows, [s if s is not None else -1 for s in scores])
    usable = _sources(rows, differences)
    return {
        "wins": votes.count(1),
        "ties": votes.count(0),
        "losses": votes.count(-1),
        "no_votes": 2 * len(rows) - len(votes),
        "groups": len(net),
        "net": _mean(net),
        "interval_95": _bounds(net, intervals),
        "conservative_net": _mean(conservative),
        "both_completed": len(paired) // 2,
        "completed_wins": paired.count(1),
        "completed_ties": paired.count(0),
        "completed_losses": paired.count(-1),
        "completed_net": _mean(_sources(rows, completed)),
        "usable_gain": differences.count(1),
        "usable_loss": differences.count(-1),
        "usable_difference": _mean(usable),
        "usable_interval_95": _bounds(usable, intervals),
    }


def _block(rows: list[Record], *, intervals: bool = False) -> Record:
    return {
        "assigned": len(rows),
        "groups": len({r["group"] for r in rows}),
        "eligible": sum(r["eligible"] for r in rows),
        "methods": {m: _method(rows, m) for m in METHODS},
        "comparisons": {p: _comparison(rows, p, intervals) for p in CONTRASTS},
    }


def summarize(rows: list[Record]) -> Record:
    """Report assignment counts and paired effects without exporting case records."""
    require(len({r["kind"] for r in rows}) <= 1, "mixed source populations")
    require(len({r["id"] for r in rows}) == len(rows), "duplicate assignment")
    for row in rows:
        seen: dict[str, tuple[str, list[str], list[int]]] = {}
        for method in METHODS:
            result = row["methods"][method]
            sha = result["sha256"]
            if sha is None:
                require(
                    result["verdict"] == "absent" and result["ranks"] == [],
                    "rated failure",
                )
                continue
            require(
                result["verdict"] in ("ok", "error", "unresolved")
                and len(result["ranks"]) == 2
                and all(type(rank) is int and rank >= 0 for rank in result["ranks"]),
                "incomplete reading",
            )
            rating = (result["verdict"], result["hard_failures"], result["ranks"])
            require(seen.setdefault(sha, rating) == rating, "inconsistent duplicate")

    report = {
        "all": _block(rows, intervals=True),
        "eligible": _block([r for r in rows if r["eligible"]], intervals=True),
    }
    for field in ("model", "genre", "band"):
        report["by_" + field] = {
            value: _block([r for r in rows if r[field] == value])
            for value in sorted({r[field] for r in rows})
        }
    return report
