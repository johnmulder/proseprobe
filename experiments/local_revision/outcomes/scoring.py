"""Score paired local edits with independent eligibility policies."""

from benchmarks.local_editing import Record, require

from ..selective.statistics import _comparison, _method

_VERDICTS = ("ok", "error", "unresolved")


def _validate(row: Record, methods: str, families: set[str]) -> None:
    require(
        row["eligible"].keys() == families
        and all(type(flag) is bool for flag in row["eligible"].values()),
        "inconsistent eligibility",
    )
    require(row["methods"].keys() == set(methods), "inconsistent method labels")
    seen: dict[str, tuple[object, ...]] = {}
    facts: set[str] | None = None
    for result in row["methods"].values():
        require(
            {"sha256", "verdict", "hard_failures", "ranks"} <= result.keys()
            and isinstance(result["hard_failures"], list),
            "incomplete method outcome",
        )
        sha, verdict, ranks = result["sha256"], result["verdict"], result["ranks"]
        length, claims = result.get("length"), result.get("claims")
        if sha is None:
            require(
                verdict == "absent"
                and ranks == []
                and not result["hard_failures"]
                and length is None
                and claims in (None, {}),
                "rated failure",
            )
            continue
        require(
            isinstance(sha, str)
            and sha.strip()
            and verdict in _VERDICTS
            and isinstance(ranks, list)
            and len(ranks) == 2
            and all(type(rank) is int and rank >= 0 for rank in ranks)
            and length in (None, "short", "met", "long"),
            "incomplete reading",
        )
        if claims is not None:
            require(
                isinstance(claims, dict)
                and all(
                    isinstance(key, str)
                    and key.startswith(("fact:", "added:"))
                    and key.partition(":")[2].strip()
                    and status in _VERDICTS
                    for key, status in claims.items()
                ),
                "invalid claim assessment",
            )
            keys = {key for key in claims if key.startswith("fact:")}
            require(facts is None or facts == keys, "inconsistent source facts")
            facts = keys
        rating = (verdict, result["hard_failures"], ranks, length, claims)
        require(seen.setdefault(sha, rating) == rating, "inconsistent duplicate text")


def _outcomes(rows: list[Record], method: str) -> Record:
    """Compare individual facts and added claims with D, even on erroneous edits."""
    counts = _method(rows, method)
    changes: Record = {
        family: dict.fromkeys(("introduced", "inherited", "repaired", "unresolved"), 0)
        for family in ("fact", "added")
    }
    changes["paired"] = 0
    counts.update(under=0, over=0, claims=changes)
    for row in rows:
        draft, edit = row["methods"]["D"], row["methods"][method]
        counts["under"] += int(edit.get("length") == "short")
        counts["over"] += int(edit.get("length") == "long")
        if any(x["sha256"] is None or x.get("claims") is None for x in (draft, edit)):
            continue
        before, after = draft["claims"], edit["claims"]
        changes["paired"] += 1
        for key in before.keys() | after.keys():
            old, new = before.get(key, "ok"), after.get(key, "ok")
            if "unresolved" in (old, new):
                change = "unresolved"
            elif new == "error":
                change = "inherited" if old == "error" else "introduced"
            elif old == "error":
                change = "repaired"
            else:
                continue
            changes[key.partition(":")[0]][change] += 1
    return counts


def summarize(rows: list[Record], methods: str, contrasts: tuple[str, ...]) -> Record:
    """Aggregate a single population using the assigned cases as denominators.

    Each row contains its id, group, model, seed, genre, band, kind, eligibility
    flags by policy and a result per method. A result supplies sha256, verdict,
    hard_failures and two ranks. Mark a missing passage with a null hash, an
    absent verdict and empty lists. Optional length is short, met or long.

    For claim counts, supply a claims mapping on each paired passage. Use the
    same fact:<id> keys and stable added:<id> keys with ok, error or unresolved
    values. An omitted added claim is absent from that passage. Uncertainty on
    either side stays unresolved. On D, inherited counts the original errors.
    """
    require(
        methods.isascii()
        and methods.isalpha()
        and len(methods) == len(set(methods))
        and {"D", "P"} <= set(methods),
        "invalid method labels",
    )
    require(
        len(set(contrasts)) == len(contrasts)
        and all(
            len(pair) == 3
            and pair[1] == "-"
            and pair[0] != pair[2]
            and pair[0] in methods
            and pair[2] in methods
            for pair in contrasts
        ),
        "invalid contrast",
    )
    require(len({row["kind"] for row in rows}) <= 1, "mixed source populations")
    require(len({row["id"] for row in rows}) == len(rows), "duplicate assignment")
    families = set(rows[0]["eligible"]) if rows else set()
    for row in rows:
        _validate(row, methods, families)

    def block(cases: list[Record], *, intervals: bool = False) -> Record:
        return {
            "assigned": len(cases),
            "groups": len({row["group"] for row in cases}),
            "eligible": {
                name: sum(row["eligible"][name] for row in cases)
                for name in sorted(families)
            },
            "methods": {m: _outcomes(cases, m) for m in methods},
            "comparisons": {
                pair: _comparison(cases, pair, intervals) for pair in contrasts
            },
        }

    report = {
        "all": block(rows, intervals=True),
        "eligible": {
            name: block([row for row in rows if row["eligible"][name]], intervals=True)
            for name in sorted(families)
        },
    }
    for field in ("model", "genre", "band"):
        report["by_" + field] = {
            value: block([row for row in rows if row[field] == value])
            for value in sorted({row[field] for row in rows})
        }
    return report
