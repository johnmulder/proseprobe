"""Aggregate the saved D/P comparisons and the independent editor pilot."""

from collections import Counter, defaultdict
from pathlib import Path

from benchmarks.local_editing import Record, cases, digest, read, require, unlock

from .archive import DECISION, baseline, raw
from .fidelity import hard_failures
from .study import persist, stage
from .trial import _export, _release, _responses, blind_stage, load_trial

Outcomes = dict[tuple[str, str], str]
Votes = dict[tuple[str, str], list[tuple[int, bool]]]


def historical(frozen: Record, comparisons: Record) -> Record:
    """Cross-check new observations against old adjudications on the same passages."""
    history = frozen["history"]
    path = DECISION / "results.json"
    require(
        history
        and raw(path.read_bytes()) == history["results"]
        and history["baseline"] == baseline(),
        "changed or absent step 9 results",
    )
    judgments = read(path)["pilot"]["after_review"]
    totals: dict[str, Counter[str]] = defaultdict(Counter)
    for case in cases(frozen["spec"]):
        key = case["id"]
        report = comparisons["results"][key]["report"]
        band = (
            "long"
            if frozen["contracts"][case["brief_id"]]["words"]["max"] > 100
            else "short"
        )
        for method in "DP":
            previous = judgments[case["model"]][method]
            checks = [r for r in report["observations"] if r["version"] == method]
            failed = key in previous["failed"]
            require(
                (checks[0]["output_sha256"] is None) == failed
                and key not in previous["unresolved"],
                "unmatched outcome",
            )
            counts = Counter(assigned=1, failed=int(failed))
            if not failed:
                bad = key in previous["material_errors"]
                violations = {
                    r["kind"]
                    for r in checks
                    if r["status"] == "violated" and r["required"]
                }
                literal_missing = any(
                    r["kind"] == "literal" and r["deficit"] for r in checks
                )
                require(
                    literal_missing == (key in previous["protected_missing"]),
                    "different protected-text result",
                )
                counts.update(
                    completed=1,
                    material=int(bad),
                    old_filter=int(literal_missing or "words" in violations),
                    old_pass_errors=int(
                        bad and not literal_missing and "words" not in violations
                    ),
                    hard_failures=int(bool(violations)),
                    errors_flagged=int(bool(violations) and bad),
                    pass_errors=int(not violations and bad),
                    clear_and_accurate=int(not violations and not bad),
                )
                counts.update(violations)
                if method == "P":
                    counts.update(
                        r["change"]
                        for r in checks
                        if r["required"]
                        and r["change"] in ("introduced", "repaired", "inherited")
                    )
            for group in ("all", case["model"], band):
                totals[f"{group}/{method}"].update(counts)
    expected = history["baseline"]
    actual = totals["all/P"]
    require(
        (
            actual["assigned"],
            actual["completed"],
            actual["material"],
            actual["old_filter"],
            actual["old_pass_errors"],
        )
        == tuple(
            expected[k]
            for k in (
                "assigned",
                "pairs",
                "P_errors",
                "would_revert",
                "errors_despite_passing",
            )
        ),
        "public table mismatch",
    )
    return {"baseline": expected, "counts": dict(totals)}


def _verdict(rating: Record, case: Record, text: str) -> str:
    brief = case["brief"]
    optional = {f["index"] for f in case["contract"]["facts"] if not f["required"]}
    facts = rating["facts"]
    require(
        isinstance(facts, list) and len(facts) == len(brief["facts"]),
        "missing fact rating",
    )
    for status, quote in facts:
        require(
            status
            in ("preserved", "missing", "contradicted", "unsupported", "unresolved")
            and (
                (quote is None and status in ("missing", "unresolved"))
                or (isinstance(quote, str) and quote.strip() and quote in text)
            ),
            "invalid fact evidence",
        )
    require(
        isinstance(rating["additions"], list)
        and all(q and q in text for q in rating["additions"]),
        "invalid claim evidence",
    )
    verdict = rating["verdict"]
    require(
        verdict in ("ok", "error", "unresolved")
        and isinstance(rating["reason"], str)
        and rating["reason"].strip(),
        "missing verdict or reason",
    )
    if verdict == "ok":
        require(
            all(
                s == "preserved" or (s == "missing" and i in optional)
                for i, (s, _) in enumerate(facts)
            )
            and not rating["additions"],
            "inconsistent clean rating",
        )
    return str(verdict)


def _adjudicate(
    root: Path,
    selected: Record,
    mapping: Record,
    rankings: Record,
    folder: Path,
    rulings: Path | None,
) -> tuple[Outcomes, Record]:
    reviews = _responses(folder, _release(root, selected, mapping, facts=True), mapping)
    by_text: dict[tuple[str, str], list[str]] = {}
    for reader, rows in reviews.items():
        for code, ratings in rows.items():
            row = mapping["readers"][reader][code]
            require(ratings.keys() == row["texts"].keys(), "incomplete fact checks")
            key = row["id"]
            for label, rating in ratings.items():
                text = row["texts"][label]
                verdict = _verdict(rating, selected[key], text)
                by_text.setdefault((key, text), []).append(verdict)
    locked = persist(root, "readings", {"parent": digest(rankings), "reviews": reviews})
    disputed = {}
    outcomes = {}
    for (key, text), votes in by_text.items():
        require(len(votes) == 2, "unpaired judgment")
        if votes[0] == votes[1]:
            outcomes[key, text] = votes[0]
        else:
            code = digest([key, text])[:16]
            disputed[code] = (key, text)
            outcomes[key, text] = "unresolved"
    tasks = {}
    for code, (key, text) in disputed.items():
        brief = selected[key]["brief"]
        tasks[code] = {
            "text": text,
            **{
                k: brief[k]
                for k in ("audience", "purpose", "brief", "protected", "facts")
            },
        }
    assignment = digest(tasks)
    _export(root / "disputes.json", {"assignment": assignment, "cases": tasks})
    if rulings is None and (root / "adjudication.json").exists():
        raise ValueError("include the sealed adjudication with --rulings")
    if rulings:
        record = read(rulings)
        require(
            record["assignment"] == assignment
            and record["cases"].keys() == tasks.keys(),
            "invalid dispute assignment",
        )
        for code, rating in record["cases"].items():
            key, text = disputed[code]
            outcomes[key, text] = _verdict(rating, selected[key], text)
        locked = persist(
            root, "adjudication", {"parent": digest(locked), "rulings": record}
        )
    return outcomes, {
        "unique_texts": len(by_text),
        "disputed": len(disputed),
        "adjudicated": len(disputed) if rulings else 0,
        "readings": digest(locked),
    }


def _preferences(mapping: Record, rankings: Record) -> Votes:
    scores: Votes = defaultdict(list)
    for reader, rows in mapping["readers"].items():
        for code, row in rows.items():
            order = rankings["votes"][reader][code]["order"]
            ranks = {label: i for i, tie in enumerate(order) for label in tie}
            for pair in ("F-A", "S-A", "F-P", "A-P", "S-P", "A-D", "F-D", "S-D", "P-D"):
                a, b = (row["methods"].get(m) for m in pair.split("-"))
                if a is None and b is None:
                    continue
                left, right = ranks.get(a, len(order)), ranks.get(b, len(order))
                scores[row["id"], pair].append(
                    (
                        int(left < right) - int(left > right),
                        a is not None and b is not None,
                    )
                )
    return scores


def _summary(
    selected: Record,
    choices: Record,
    comparisons: Record,
    outcomes: Outcomes,
    scores: Votes,
    replies: Record,
) -> Record:
    methods: dict[str, Counter[str]] = defaultdict(Counter)
    pairs: dict[str, Counter[str]] = defaultdict(Counter)
    for key, case in selected.items():
        usable = {}
        proposed = {}
        for m in "DPAFS":
            counts = methods[m]
            counts["assigned"] += 1
            if m in "DP":
                text = case[m]
                ready = compliant = not hard_failures(
                    comparisons["results"][key]["report"], m
                )
            elif result := choices["results"][key].get(m):
                text = None if result["disposition"] == "timeout" else result["text"]
                action = result["decision"]["action"]
                counts[action] += 1
                counts["final_" + result["disposition"]] += 1
                if action == "repair" and text is not None:
                    parent = case[result["decision"]["parent"]]
                    counts[
                        f"repair_{outcomes[key, parent]}_to_{outcomes[key, text]}"
                    ] += 1
                if m == "S":
                    counts["shown_findings"] += int(
                        bool(case["scan"] and case["scan"]["hashes"])
                    )
                ready = result["disposition"] == "ready"
                compliant = not result["hard_failures"]
            else:
                text = None
                ready = compliant = False
            verdict = outcomes.get((key, text), "absent")
            if replies and m in "AFS" and text is not None:
                result = choices["results"][key][m]
                answers = replies[result["reviewer"]]["cases"].get(key, {})
                resolved = ready or (
                    result["disposition"] == "open"
                    and all(answers.get(q) for q in result["unresolved"])
                )
                counts.update(
                    questions=len(answers),
                    unanswered=sum(v is None for v in answers.values()),
                    after_clarification_ready=int(resolved),
                    after_clarification_usable=int(resolved and verdict == "ok"),
                    after_clarification_errors=int(resolved and verdict == "error"),
                )
            proposed[m] = compliant and verdict == "ok"
            usable[m] = ready and proposed[m]
            preferred = m != "D" and scores.get((key, m + "-D")) == [
                (1, True),
                (1, True),
            ]
            counts.update(
                completed=int(text is not None),
                material=int(verdict == "error"),
                unknown=int(verdict == "unresolved"),
                blocked_errors=int(not ready and verdict == "error"),
                surviving_errors=int(ready and verdict == "error"),
                proposed_usable=int(proposed[m]),
                proposed_joint=int(proposed[m] and preferred),
                usable=int(usable[m]),
                usable_unchanged=int(usable[m] and text == case["D"]),
                joint=int(usable[m] and preferred),
            )
        for (case_id, pair), votes in scores.items():
            if case_id != key:
                continue
            a, b = pair.split("-")
            row = pairs[pair]
            row.update(
                proposed_gain=int(proposed[a] and not proposed[b]),
                proposed_loss=int(proposed[b] and not proposed[a]),
                usable_gain=int(usable[a] and not usable[b]),
                usable_loss=int(usable[b] and not usable[a]),
            )
            for vote, complete in votes:
                label = ("losses", "ties", "wins")[vote + 1]
                row[label] += 1
                if complete:
                    row["paired_" + label] += 1
    return {"methods": dict(methods), "comparisons": dict(pairs)}


def score(
    root: Path, folder: Path | None = None, rulings: Path | None = None
) -> Record:
    """Report aggregate counts only. Preserve missing judgments and referrals."""
    frozen, selected, comparisons = load_trial(root)
    result: Record = {
        "experiment": frozen["experiment"],
        "scanner": frozen["scanner"]["identity"]["source_sha256"],
        "requirements": digest(frozen["contracts"]),
        "recipe": digest(frozen["recipe"]),
    }
    if frozen["history"]:
        result["historical"] = historical(frozen, comparisons)
    if folder is not None:
        mapping = blind_stage(root, stage(root, "packets", comparisons))
        rankings = stage(root, "rankings", mapping)
        outcomes, receipt = _adjudicate(
            root, selected, mapping, rankings, folder, rulings
        )
        replies = {}
        if (root / "clarifications.json").exists():
            clarification = stage(root, "clarifications", rankings)
            receipt["clarifications"] = digest(clarification)
            replies = clarification["replies"]
        if frozen["history"]:
            # Retain both panels. The pilot asks readers to check every required fact.
            original = read(DECISION / "results.json")["pilot"]["after_review"]
            agreement: Counter[str] = Counter()
            for key, case in selected.items():
                for method in "DP":
                    if case[method] is not None:
                        panel = original[case["model"]][method]
                        old = "error" if key in panel["material_errors"] else "ok"
                        agreement[
                            f"{method}_{old}_to_{outcomes[key, case[method]]}"
                        ] += 1
            receipt["historical_to_pilot"] = agreement
        votes = _preferences(mapping, rankings)
        groups = {
            "all": selected,
            **{
                m: {k: v for k, v in selected.items() if v["model"] == m}
                for m in frozen["spec"]["models"]
            },
        }
        result["pilot"] = {
            **receipt,
            "groups": {
                k: _summary(
                    rows, unlock(root, "choices"), comparisons, outcomes, votes, replies
                )
                for k, rows in groups.items()
            },
        }
    else:
        require(rulings is None and frozen["history"], "supply independent ratings")
    return result
