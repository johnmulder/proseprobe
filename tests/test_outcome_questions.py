"""Check blinded review with one extra editorial question per source."""

import json
import sys
from collections import Counter
from pathlib import Path

import pytest
from benchmarks.local_editing import Record, read, unlock, write
from experiments.local_revision import study, trial
from experiments.local_revision.archive import raw
from experiments.local_revision.outcomes import pilot, questions

from tests.test_outcome_pilot import _answer, _core


@pytest.fixture
def paths(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path, Path]:
    worker = _core(tmp_path, monkeypatch, "core")
    core, ordinary, extra, inbox = (
        tmp_path / k for k in ("run", "review", "questions", "inbox")
    )
    monkeypatch.setattr(study, "verify_build", lambda _: None)

    def scan(_: Record, profile: str, text: str) -> Record:
        return {
            "policy": profile,
            "source_sha256": raw(text.encode()),
            "stdout": "",
            "hashes": [],
        }

    for module in (study, trial, pilot, questions):
        monkeypatch.setattr(module, "scan", scan)
    pilot.freeze(core, tmp_path / "inputs", ordinary, worker)
    inbox.mkdir()
    for job in read(ordinary / "draft-requests.json").values():
        _answer(inbox, job)
    study.collect(ordinary, inbox)
    for job in read(ordinary / "edit-requests.json").values():
        _answer(inbox, job)
    assert pilot.preview(ordinary, inbox)["assignments"] == 36
    return core, ordinary, extra


def _decisions(folder: Path, names: tuple[str, ...]) -> None:
    dest = folder / "decisions-in"
    dest.mkdir(exist_ok=True)
    for name in names:
        index = read(folder / name / "index.json")
        decisions = {}
        for i, key in enumerate(index["packets"]):
            item: Record = {
                "action": "keep",
                "parent": "D",
                "parent_sha256": raw(b"A synthetic passage."),
                "reviewer_type": "agent",
                "reason": "A private explanation.",
                "affected_facts": [],
                "elapsed_seconds": None,
            }
            if name == "e1" and i == 0:
                item.update(action="refer", question="What time should this be?")
            elif name == "e2":
                item.update(
                    action="repair",
                    change={
                        "before": "A synthetic passage.",
                        "after": "An amended passage.",
                    },
                )
            decisions[key] = item
        write(dest / f"{name}.json", {"index": index, "decisions": decisions})


def _read(paths: tuple[Path, Path, Path]) -> Record:
    _, ordinary, extra = paths
    questions.run("prepare", *paths)
    _decisions(ordinary, trial.EDITORS)
    _decisions(extra, ("e1", "e2"))
    return questions.run("read", *paths)


def test_packets_share_only_ordinary_context_and_one_balanced_question(
    paths: tuple[Path, Path, Path],
) -> None:
    core, ordinary, extra = paths
    assert not (ordinary / "choices.json").exists()
    first = questions.run("prepare", *paths)
    assert first == questions.run("prepare", *paths)
    frozen = unlock(core, "manifest")
    selection = {
        frozen["selection"][r["brief"]]: r["model"]
        for r in frozen["recipe"]["selection"]
    }
    lengths = {
        key: frozen["metadata"][brief]["contract"]["words"]["max"]
        for brief, key in frozen["selection"].items()
    }
    slots: dict[str, list[str]] = {}
    for editor in ("e1", "e2"):
        index = read(extra / editor / "index.json")
        assert len(index["packets"]) == 12
        counts: Counter[tuple[str, str]] = Counter()
        by_length: Counter[tuple[str, int]] = Counter()
        for key, expected in index["packets"].items():
            body = (extra / editor / f"{key}.md").read_text()
            assert raw(body.encode()) == expected
            assert "## Scanner findings" not in body
            assert "## Source checklist" not in body
            assert "A private explanation." not in body
            assert "A synthetic passage." in body
            matches = [
                arm for arm, prompt in questions.QUESTIONS.items() if prompt in body
            ]
            assert len(matches) == 1
            counts[matches[0], selection[key]] += 1
            by_length[matches[0], lengths[key]] += 1
            slots.setdefault(key, []).append(matches[0])
        assert sorted(counts.values()) == [3] * 4
        assert sorted(by_length.values()) == [3] * 4
    assert all(set(arms) == {"K", "R"} for arms in slots.values())
    (extra / "e1" / f"{key}.md").write_text("changed")
    with pytest.raises(ValueError, match="packet"):
        questions.run("prepare", *paths)


def _answers(folder: Path) -> None:
    for arm in "KR":
        for reader in "ab":
            packet = read(folder / arm / f"read-{reader}.json")
            for key, item in packet["cases"].items():
                assert item.keys() == {"text", "question"}
                packet["cases"][key] = {
                    "answer": "Not stated",
                    "ease": 1 if reader == "a" else 3,
                }
            write(folder / arm / "answers-in" / f"{reader}.json", packet)


def test_full_trial_replays_with_official_controls(
    paths: tuple[Path, Path, Path],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _, ordinary, extra = paths
    receipt = _read(paths)
    _answers(extra)
    assert not (ordinary / "edits.json").exists()
    questions.run("grade", *paths)
    for arm in "KR":
        packet = read(extra / arm / "grader.json")
        for key, item in packet["cases"].items():
            assert item.keys() == {"answer", "question", "expected"}
            packet["cases"][key] = False
        write(extra / arm / "grades.json", packet)
    report = questions.run("score", *paths)
    assert "A private" not in json.dumps([receipt, report])
    assert "Not stated" not in json.dumps(report)
    assert sum(report["arms"][arm]["actions"].get("refer", 0) for arm in "KR") == 1
    assert report["arms"]["A"]["dispositions"] == {"blocked": 12}
    assert sum(report[arm]["all"][arm]["missing_output"] for arm in "KR") == 1
    for arm in "KR":
        assert report[arm]["all"]["A"]["answered"] == 12
        assert report[arm]["all"]["A"]["correct"] == 0
        assert sum(report[arm]["all"]["A"]["ease"].values()) == 12
    assert study.collect(ordinary, ordinary.parent / "inbox")["remaining"] == 0
    study.compare(ordinary)
    trial.review(ordinary, decisions=ordinary / "decisions-in")
    monkeypatch.setattr(sys, "argv", ["questions", "score", *map(str, paths)])
    questions.main()
    assert json.loads(capsys.readouterr().out) == report
    path = extra / "R" / "answers-in" / "a.json"
    data = read(path)
    first = next(iter(data["cases"].values()))
    first["ease"] = 2
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match=r"stale|changed"):
        questions.run("score", *paths)


def test_invalid_effort_or_reassigned_editor(paths: tuple[Path, Path, Path]) -> None:
    _, _, extra = paths
    _read(paths)
    _answers(extra)
    path = extra / "K" / "answers-in" / "a.json"
    data = read(path)
    first = next(iter(data["cases"].values()))
    first["ease"] = True
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="ease"):
        questions.run("grade", *paths)
    assert not (extra / "K" / "grader.json").exists()
    data["cases"][next(iter(data["cases"]))] = None
    path.write_text(json.dumps(data))
    grade = questions.run("grade", *paths)
    assert grade["K"]["questions"] == 23 - grade["arms"]["K"]["actions"].get("refer", 0)
    target = extra / "decisions-in" / "e2.json"
    target.write_bytes((extra / "decisions-in" / "e1.json").read_bytes())
    with pytest.raises(ValueError, match="assignment"):
        questions.run("read", *paths)


def test_review_intervals_include_all_sources(paths: tuple[Path, Path, Path]) -> None:
    from experiments.local_revision.outcomes import report

    _, ordinary, _ = paths
    study.collect(ordinary, ordinary.parent / "inbox")
    study.compare(ordinary)
    trial.review(ordinary)
    _decisions(ordinary, trial.EDITORS)
    trial.review(ordinary, decisions=ordinary / "decisions-in")
    for stage in ("rank", "facts"):
        directory = ordinary / stage
        directory.mkdir()
        for reader in trial.READERS:
            packet = read(ordinary / f"{stage}-{reader}.json")
            ratings: Record = {}
            for key, item in packet["cases"].items():
                if stage == "rank":
                    ratings[key] = {"order": [list(item["texts"])], "reason": "same"}
                else:
                    ratings[key] = {
                        n: {
                            "facts": [["missing", None] for _ in item["facts"]],
                            "additions": [],
                            "verdict": "error",
                            "reason": "missing details",
                        }
                        for n in item["texts"]
                    }
            write(
                directory / (reader + ".json"),
                {"assignment": packet["assignment"], "cases": ratings},
            )
        if stage == "rank":
            trial.review(ordinary, rankings=directory)
    result = report.reviewer_score(ordinary, ordinary / "facts")
    for pair in ("F-A", "S-A"):
        assert result["paired"][pair]["groups"] == 12
        assert result["paired"][pair]["ties"] == 24
        assert result["paired"][pair]["usable_interval_95"] == [0, 0]
