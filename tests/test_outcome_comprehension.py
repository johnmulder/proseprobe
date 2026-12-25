"""Check one-passage exposure and grading against a reference answer."""

import json
from pathlib import Path

import pytest
from benchmarks.local_editing import Record, read, write
from experiments.local_revision.outcomes.comprehension import grade, prepare, score


def _study(n: int = 4) -> tuple[Record, Record]:
    briefs = [
        {
            "id": f"task-{i}",
            "group": f"source-{i}",
            "questions": [
                {"question": f"Item {i}?", "answer": f"Key {i}"},
                {"question": "Other question?", "answer": "Other answer"},
            ],
        }
        for i in range(n)
    ]
    selection = {b["id"]: f"case-{i}" for i, b in enumerate(briefs)}
    frozen = {"spec": {"briefs": briefs}, "selection": selection}
    results = {
        "rows": {
            key: {
                "outputs": {"L": f"Local {i}", "P": f"Prompt {i}", "D": "Hidden draft"}
            }
            for i, key in enumerate(selection.values())
        }
    }
    return frozen, results


def _respond(root: Path, missing: str = "") -> Path:
    answers = root / "submitted"
    answers.mkdir()
    for reader in "ab":
        packet = read(root / f"read-{reader}.json")
        for key, item in packet["cases"].items():
            packet["cases"][key] = (
                None if item["text"] == missing else "Understood " + item["question"]
            )
        write(answers / f"{reader}.json", packet)
    return answers


def _graded(root: Path) -> Path:
    packet = read(root / "grader.json")
    for key, item in packet["cases"].items():
        packet["cases"][key] = item["expected"] != "Key 1"
    path = root / "grades.json"
    write(path, packet)
    return path


def test_one_exposure_per_source_and_separate_anonymous_grading(tmp_path: Path) -> None:
    frozen, results = _study()
    receipt = prepare(tmp_path, frozen, results)
    assert prepare(tmp_path, frozen, results) == receipt
    assert not (tmp_path / "grader.json").exists()
    seen: dict[str, list[str]] = {}
    codes: set[str] = set()
    for reader in "ab":
        rows = read(tmp_path / f"read-{reader}.json")["cases"]
        assert len(rows) == 4
        assert not codes.intersection(rows)
        codes.update(rows)
        assert sum(item["text"].startswith("Local") for item in rows.values()) == 2
        for item in rows.values():
            assert item.keys() == {"text", "question"}
            seen.setdefault(item["question"], []).append(item["text"])
    assert all(
        sorted(seen[f"Item {i}?"]) == [f"Local {i}", f"Prompt {i}"] for i in range(4)
    )
    answers = _respond(tmp_path)
    receipt = grade(tmp_path, frozen, results, answers)
    rows = read(tmp_path / "grader.json")["cases"]
    assert len(rows) == 8
    assert not codes.intersection(rows)
    for item in rows.values():
        assert item.keys() == {"question", "expected", "answer"}
        assert item["answer"] == "Understood " + item["question"]
        assert item["expected"] == "Key " + item["question"][-2]
    grades = _graded(tmp_path)
    report = score(tmp_path, frozen, results, answers, grades)
    assert score(tmp_path, frozen, results, answers, grades) == report
    assert report["all"] == report["different_pairs"]
    assert report["all"]["L"]["correct"] == report["all"]["P"]["correct"] == 3
    assert report["all"]["paired"] == 4
    for item in ("Key ", "case-", "task-", "Understood", "Item ", "Local", "Prompt"):
        assert item not in json.dumps([report, receipt])


def test_identical_missing_passages_and_unanswered_questions(tmp_path: Path) -> None:
    frozen, results = _study()
    rows = results["rows"]
    rows["case-1"]["outputs"]["P"] = "Local 1"
    rows["case-2"]["outputs"]["L"] = None
    rows["case-3"]["outputs"].update(L=None, P=None)
    prepare(tmp_path, frozen, results)
    answers = _respond(tmp_path, missing="Prompt 0")
    grade(tmp_path, frozen, results, answers)
    assert len(read(tmp_path / "grader.json")["cases"]) == 4
    report = score(tmp_path, frozen, results, answers, _graded(tmp_path))
    assert report["assigned"] == 4
    assert report["different"] == report["identical"] == 1
    assert report["incomplete"] == 2
    assert report["all"]["paired"] == 1
    assert report["all"]["L"]["missing_output"] == 2
    assert (
        report["all"]["P"]["missing_output"]
        == report["all"]["P"]["missing_answer"]
        == 1
    )
    assert report["all"]["L"]["answered"] == report["all"]["P"]["answered"] == 2
    assert report["different_pairs"]["L"]["correct"] == 1
    assert report["different_pairs"]["paired"] == 0


def test_input_drift_and_locked_answers(tmp_path: Path) -> None:
    frozen, results = _study()
    prepare(tmp_path, frozen, results)
    answers = _respond(tmp_path)
    frozen["spec"]["briefs"][0]["questions"][0]["answer"] = "Changed"
    with pytest.raises(ValueError, match="changed"):
        grade(tmp_path, frozen, results, answers)
    frozen["spec"]["briefs"][0]["questions"][0]["answer"] = "Key 0"
    grade(tmp_path, frozen, results, answers)
    graded = _graded(tmp_path)
    score(tmp_path, frozen, results, answers, graded)
    path = answers / "a.json"
    data = read(path)
    data["cases"][next(iter(data["cases"]))] = "Another answer"
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="changed"):
        score(tmp_path, frozen, results, answers, graded)


def test_reject_mixed_reader_files_and_non_boolean_grade(tmp_path: Path) -> None:
    frozen, results = _study()
    prepare(tmp_path, frozen, results)
    answers = _respond(tmp_path)
    path = answers / "a.json"
    original = path.read_bytes()
    path.write_bytes((answers / "b.json").read_bytes())
    with pytest.raises(ValueError, match="assignment"):
        grade(tmp_path, frozen, results, answers)
    assert not (tmp_path / "grader.json").exists()
    path.write_bytes(original)
    grade(tmp_path, frozen, results, answers)
    graded = _graded(tmp_path)
    data = read(graded)
    data["cases"][next(iter(data["cases"]))] = 1
    graded.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="boolean"):
        score(tmp_path, frozen, results, answers, graded)


def test_reject_repeat_source(tmp_path: Path) -> None:
    frozen, results = _study()
    frozen["spec"]["briefs"][0]["group"] = "source-1"
    with pytest.raises(ValueError, match="source"):
        prepare(tmp_path, frozen, results)


def test_replay_started_before_other_model_outputs_arrive(tmp_path: Path) -> None:
    frozen, partial = _study()
    for row in partial["rows"].values():
        del row["outputs"]["D"]
    first = prepare(tmp_path, frozen, partial)
    answers = _respond(tmp_path)
    grade(tmp_path, frozen, partial, answers)
    graded = _graded(tmp_path)
    report = score(tmp_path, frozen, partial, answers, graded)
    _, complete = _study()
    complete["rows"]["later"] = {"outputs": {"L": "Elsewhere", "P": None}}
    assert prepare(tmp_path, frozen, complete) == first
    assert score(tmp_path, frozen, complete, answers, graded) == report
    complete["rows"]["case-0"]["outputs"]["L"] = "Changed selected text"
    with pytest.raises(ValueError, match="wrong parent"):
        score(tmp_path, frozen, complete, answers, graded)
    del complete["rows"]["case-0"]["outputs"]["P"]
    with pytest.raises(ValueError, match="missing selected method"):
        prepare(tmp_path, frozen, complete)
