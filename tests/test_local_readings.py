"""Offline reader packets, comparisons and uncertainty for the local edit study."""

import json
from copy import deepcopy

import pytest
from benchmarks.local_readings import blind, score


def _case(index=0, model="small", seed=681):
    return {
        "id": f"trial-{model}-{index}-{seed}",
        "brief_id": f"brief-{index}",
        "group": f"group-{index}",
        "split": "development",
        "genre": "notes",
        "model": model,
        "seed": seed,
        "changed": True,
        "flagged": True,
        "audience": "parents",
        "purpose": "notice",
        "brief": "Keep the quoted phrase intact.",
        "protected": ["red bus"],
        "facts": ["bus color"],
        "questions": [{"question": "Which bus?", "answer": "the red one"}],
        "outputs": {
            "D": "You'll need the red bus.",
            "P": "Take the red bus.",
            "B": "Ride on the red bus.",
            "C": "Catch the red bus.",
        },
    }


def _ratings(data, preference=None):
    ratings = []
    for packet in data["packets"]:
        assignment = data["mapping"][packet["hash"]]
        slot, labels = assignment["slot"], assignment["labels"]
        task = packet["task"]
        row = {
            "packet": packet["hash"],
            "reader": f"{'quiz' if task == 'comprehension' else 'rank'}-{slot}",
            "type": "agent",
            "exposure": "first read, test fixture",
            "seconds": None,
            "reason": "test",
        }
        if task == "ranking":
            order = preference(assignment) if preference else ["C", "PB", "D"]
            ranking = []
            seen = set()
            for tier in order:
                group = {labels[m] for m in tier if m in labels} - seen
                if group:
                    ranking.append(sorted(group))
                    seen.update(group)
            row["ranking"] = ranking
        elif task == "fidelity":
            row["fidelity"] = {
                label: {"material": False, "facts": ["preserved"], "evidence": [text]}
                for label, text in packet["versions"].items()
            }
        else:
            row["answers"] = ["red" if "C" in labels else "blue"]
            row["correct"] = ["C" in labels]
        ratings.append(row)
    return ratings


def test_exports_are_blind_separate_and_replayable():
    case = _case()
    case["outputs"]["B"] = case["outputs"]["C"]
    case["changed"] = False
    data = blind([case])
    assert len(data["packets"]) == len(data["mapping"]) == 6
    orders = []
    for packet in data["packets"]:
        assert not set(packet) & {
            "case",
            "model",
            "slot",
            "method",
            "labels",
            "answer",
            "facts_sha256",
        }
        assert case["id"] not in json.dumps(packet)
        assert case["questions"][0]["answer"] not in json.dumps(packet)
        if packet["task"] == "comprehension":
            assert len(packet["versions"]) == 1
            assert "brief" not in packet
            continue
        assert set(packet["versions"]) == {"1", "2", "3"}
        assignment = data["mapping"][packet["hash"]]
        for method, label in assignment["labels"].items():
            assert packet["versions"][label] == case["outputs"][method]
        if packet["task"] == "ranking":
            assert not set(packet) & {"brief", "facts", "protected", "questions"}
            orders.append(list(packet["versions"].values()))
        else:
            assert packet["brief"] == case["brief"]
    assert orders[0] != orders[1]
    ratings = _ratings(data)
    result = score([case], data, ratings)
    assert score(*json.loads(json.dumps([[case], data, ratings]))) == result
    assert result["overall"]["C-B"]["ties"] == 2
    assert result["overall"]["C-P"]["net"] == 1
    assert result["overall"]["C-P"]["interval_95"] is None
    assert result["changed"]["C-P"]["net"] is None
    assert result["comprehension"]["C-P"] == 1
    assert result["safety"]["small"]["C"]["error_rate"] == 0
    assert result["missing"] == []


def test_balance_comprehension_and_enforce_first_exposure():
    cases = [_case(i, model) for i in range(4) for model in ("small", "large")]
    data = blind(cases)
    selected = [c for c in cases if c["id"] in data["comprehension_cases"]]
    assert len({c["brief_id"] for c in selected}) == len(selected) == 4
    assert sum(c["model"] == "small" for c in selected) == 2
    with pytest.raises(ValueError, match="exposed"):
        score(cases, data, _ratings(data))


def test_group_weight_repeated_seeds_and_percentile_replay():
    cases = [_case(i) for i in range(60)]
    orders = {
        c["id"]: (["C", "PBD"] if i < 24 else ["DPBC"] if i < 48 else ["PBD", "C"])
        for i, c in enumerate(cases)
    }

    def evaluate():
        data = blind(cases)
        ratings = _ratings(data, lambda a: orders[a["case"]])
        # Distinct readers per seed for a repeated brief.
        for row in ratings:
            if data["mapping"][row["packet"]]["case"].endswith("-777"):
                row["reader"] += "-alt"
        return score(cases, data, ratings)["overall"]["C-P"]

    comparison = evaluate()
    assert comparison == {
        "wins": 48,
        "losses": 24,
        "ties": 48,
        "missing": 0,
        "net": 0.2,
        "groups": 60,
        "interval_95": comparison["interval_95"],
    }
    lower, upper = comparison["interval_95"]
    assert -1 < lower < 0.2 < upper < 1
    cases.append(_case(seed=777))
    orders[cases[-1]["id"]] = orders[cases[0]["id"]]
    assert evaluate() == {**comparison, "wins": 50}


def test_keep_contradictory_opinions_and_ambiguous_fidelity():
    case = _case()
    case["outputs"]["C"] = "Catch the bus."
    data = blind([case])
    ratings = _ratings(data, lambda a: ["C", "DPB"] if a["slot"] else ["DPB", "C"])
    for row in ratings:
        if "fidelity" in row:
            assignment = data["mapping"][row["packet"]]
            c = row["fidelity"][assignment["labels"]["C"]]
            c.update(material=bool(assignment["slot"]), facts=["missing"])
    result = score([case], data, ratings)
    assert result["overall"]["C-P"]["net"] == 0
    assert result["overall"]["C-P"]["ties"] == 0
    assert result["by_reader"]["rank-0"]["C-P"]["net"] == -1
    assert result["by_model"]["small"] == result["by_genre"]["notes"]
    safety = result["safety"]["small"]["C"]
    assert safety["protected_missing"] == safety["unresolved"] == [case["id"]]
    assert safety["error_rate"] is None


def test_missing_votes_and_double_failure_stay_unknown():
    case = _case()
    data = blind([case])
    single = [r for r in _ratings(data) if r["reader"] == "rank-0"]
    report = score([case], data, single)
    assert len(report["missing"]) == 4
    assert report["overall"]["C-P"]["missing"] == 1
    assert report["overall"]["C-P"]["ties"] == 0
    assert report["conservative"]["C-P"]["net"] == 0
    assert report["comprehension"]["C-P"] is None
    case["outputs"].update(P=None, C=None)
    data = blind([case])
    report = score([case], data, _ratings(data))
    assert report["overall"]["C-P"]["net"] is None
    assert report["overall"]["C-B"]["net"] == -1
    assert report["conservative"]["C-P"]["net"] == -1
    assert report["completed"]["C-B"]["net"] is None
    case["outputs"].update(D=None, B=None)
    data = blind([case])
    assert data["packets"] == []
    result = score([case], data, [])
    assert result["safety"]["small"]["C"]["failed"] == [case["id"]]
    assert result["overall"]["C-D"]["net"] is None
    assert result["conservative"]["C-D"]["net"] == -1


def test_reject_changed_source_policy_order_and_mapping():
    case = _case()
    data = blind([case])
    for update in ({"brief": "changed"}, {"policy": {"new": True}}):
        with pytest.raises(ValueError, match="changed"):
            score([{**case, **update}], data, [])
    altered = deepcopy(data)
    altered["packets"].reverse()
    with pytest.raises(ValueError, match="changed"):
        score([case], altered, [])
    labels = next(v["labels"] for v in data["mapping"].values() if "B" in v["labels"])
    labels["B"], labels["C"] = labels["C"], labels["B"]
    with pytest.raises(ValueError, match="changed"):
        score([case], data, [])


@pytest.mark.parametrize(
    ("bad", "message"),
    [
        ({"packet": "?"}, "unknown packet"),
        ({"reason": ""}, "reason"),
        ({"ranking": [["1", "2"], ["2", "4"]]}, "label"),
        ({"ranking": [["1", "2"], ["3", "unknown"]]}, "label"),
        ({"ranking": [[], ["1", "2", "3", "4"]]}, "tier"),
        ({"seconds": float("nan")}, "seconds"),
        ({"seconds": True}, "seconds"),
    ],
)
def test_malformed_rankings(bad, message):
    case = _case()
    data = blind([case])
    rating = next(r for r in _ratings(data) if "ranking" in r)
    with pytest.raises(ValueError, match=message):
        score([case], data, [{**rating, **bad}])


def test_duplicate_ratings_wrong_answers_and_unbound_evidence():
    case = _case()
    data = blind([case])
    ratings = _ratings(data)
    with pytest.raises(ValueError, match="duplicate rating"):
        score([case], data, [*ratings, ratings[0]])
    quiz = next(r for r in ratings if "answers" in r)
    with pytest.raises(ValueError, match="correct"):
        score([case], data, [{**quiz, "correct": [1]}])
    fidelity = next(r for r in ratings if "fidelity" in r)
    with pytest.raises(ValueError, match="locked ranking"):
        score([case], data, [fidelity])
    fidelity["fidelity"]["1"]["evidence"] = ["wrong quote"]
    with pytest.raises(ValueError, match="quote"):
        score([case], data, ratings)


def test_confirmation_reserves_human_readings():
    case = {**_case(), "split": "confirmation"}
    data = blind([case])
    with pytest.raises(ValueError, match="human confirmation"):
        score([case], data, _ratings(data))
