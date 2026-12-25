"""Exercise a complete synthetic development run without inference."""

from pathlib import Path

import pytest
from benchmarks.local_editing import EDIT, Record, read, unlock, write
from experiments.local_revision.archive import ROOT, raw
from experiments.local_revision.outcomes import batch, design, evaluate
from experiments.local_revision.selective import batch as prior

DRAFT = "Your order is ready. We guarantee next-day delivery."
BRIEF = "Your order is ready."
PRIVATE = "private expected answer"


@pytest.fixture
def run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    model = {
        "sha256": "1" * 64,
        "runtime": "offline",
        "template": "test",
        "settings": "test",
        "context": 4096,
        "max_tokens": 512,
    }
    write(tmp_path / "models.json", {"models": {"test": model}})
    write(
        tmp_path / "briefs.json",
        [
            {
                "id": "one",
                "group": "one",
                "genre": "notice",
                "profile": "general",
                "split": "development",
                "origin": "synthetic",
                "audience": "Customers",
                "purpose": "Collect the order.",
                "brief": "Write 50\u201385 words.",
                "facts": [BRIEF],
                "questions": [{"question": "Which order?", "answer": PRIVATE}],
                "protected": [],
                "anchors": [],
                "contract": {
                    "version": 1,
                    "brief_id": "one",
                    "literals": [],
                    "facts": [{"id": "ready", "index": 0, "required": True}],
                    "words": {"min": 50, "max": 85, "required": True},
                },
            }
        ],
    )
    (tmp_path / "worker").write_bytes(b"test")
    (tmp_path / "protocol").write_bytes(b"protocol")
    write(
        tmp_path / "recipe.json",
        {
            "version": 1,
            "study": "test",
            "sample": "core",
            "source": "briefs.json",
            "models": "models.json",
            "worker_sha256": raw(b"test"),
            "protocol": "protocol",
            "selection": [{"brief": "one", "model": "test", "seed": 681}],
            "seeds": [681, 682, 683],
            "primary": "L-P",
            "baseline": None,
        },
    )
    monkeypatch.setattr(
        design,
        "build",
        lambda *_: {"root": str(ROOT), "identity": {"source_sha256": "demo"}},
    )
    monkeypatch.setattr(design, "verify_build", lambda *_: None)
    monkeypatch.setattr(
        prior, "scan", lambda _, p, t: {"policy": p, "source_sha256": raw(t.encode())}
    )
    return tmp_path / "run"


def _freeze(root: Path) -> Record:
    return design.freeze(root.parent / "recipe.json", root, root.parent / "worker")


def _answer(root: Path, key: str, text: str, status: str = "stop") -> None:
    write(
        root.parent / (key + ".json"),
        {
            "request": key,
            "model_sha256": "1" * 64,
            "attempts": [
                {
                    "text": text,
                    "input_tokens": 50,
                    "output_tokens": 10,
                    "seconds": 0.3,
                    "status": status,
                }
            ],
        },
    )


def _select(root: Path) -> None:
    assert _freeze(root)["requests"] == 3
    for idx, key in enumerate(read(root / "draft-requests.json")):
        assert batch.select(root, root.parent)["remaining"] == 3 - idx
        _answer(root, key, DRAFT)
    assert batch.select(root, root.parent)["selectors"] == 3
    for idx, slot in enumerate(["s00", "s01", "s02"]):
        packet = read(root / f"select-{slot}.json")
        assert PRIVATE not in str(packet)
        label, case = next(iter(packet["cases"].items()))
        choice = {"action": "keep", "reason": "No localized change."}
        if idx != 1:
            sentence_id = list(case["sentences"])[1]
            choice = {
                "action": "repair",
                "sentence_id": sentence_id,
                "quote": "guarantee",
                "reason": "private rationale",
            }
        write(
            root.parent / f"{slot}.json",
            {"assignment": packet["assignment"], "cases": {label: choice}},
        )


def _prepare(root: Path) -> Record:
    _select(root)
    assert batch.prepare(root, root.parent)["eligible"] == {"claim": 2, "modifiers": 0}
    jobs: Record = read(root / "edit-requests.json")
    assert len(jobs) == 13
    assert PRIVATE not in str(jobs)
    assert "private rationale" not in str(jobs)
    for row in unlock(root, "targets")["rows"].values():
        req = row["requests"]
        assert jobs[req["P"]]["prompt"].startswith(EDIT + "\n")
        assert design.LENGTH in jobs[req["T"]]["prompt"]
        assert design.FIDELITY in jobs[req["F"]]["prompt"]
        assert all(jobs[k]["temperature"] == 0 for k in req.values())
    return jobs


def _finish(root: Path) -> None:
    _prepare(root)
    assert evaluate.finish(root, root.parent)["remaining"] == 13
    for i, row in enumerate(unlock(root, "targets")["rows"].values()):
        for m, k in row["requests"].items():
            if m == "L":
                _answer(
                    root,
                    k,
                    '{"action":"replace","text":"Please collect your order."}'
                    if not i
                    else "bad",
                )
            elif m == "W":
                _answer(root, k, '{"action":"keep"}')
            elif m == "P" and not i:
                _answer(root, k, "cut", "length")
            else:
                _answer(root, k, BRIEF)
    assert evaluate.finish(root, root.parent)["remaining"] == 0
    _, _, results = evaluate.evidence(root)
    r1, r2, r3 = results["rows"].values()
    assert r1["outputs"]["P"] is None
    assert r1["outputs"]["G"] is None
    assert r1["outputs"]["L"] == BRIEF + " Please collect your order."
    assert r2["outputs"]["G"] == r2["outputs"]["L"] == DRAFT
    assert r3["outputs"]["L"] is None
    assert r3["attempts"]["L"]["status"] == "rejected"


def test_round_trip_and_ranking_barrier(run: Path) -> None:
    _finish(run)
    assert evaluate.review(run)["assignments"] == 6
    assert not list(run.glob("facts-*.json"))
    assert len(list(run.glob("rank-*.json"))) == 6
    for path in run.glob("rank-*.json"):
        packet = read(path)
        assert PRIVATE not in str(packet)
        assert "facts" not in str(packet)
        label, case = next(iter(packet["cases"].items()))
        vote = {"order": [list(case["texts"])], "reason": "equal"}
        write(
            run.parent / (packet["reader"] + ".json"),
            {"assignment": packet["assignment"], "cases": {label: vote}},
        )
    evaluate.review(run, run.parent)
    assert len(list(run.glob("facts-*.json"))) == 6


def test_stale_assignment_and_queue(run: Path) -> None:
    _prepare(run)
    slot = run.parent / "s01.json"
    slot.write_text('{"assignment":"bad"}')
    with pytest.raises(ValueError, match="stale"):
        batch.prepare(run, run.parent)
    path = run / "edit-requests.json"
    path.write_text("{}")
    with pytest.raises(ValueError, match="drift"):
        batch.inputs(run)


def test_changed_source_cannot_resume(run: Path) -> None:
    _freeze(run)
    (run.parent / "protocol").write_text("changed")
    with pytest.raises(ValueError, match="drift"):
        batch.select(run, run.parent)


def test_changed_draft_receipt(run: Path) -> None:
    _select(run)
    target = next((run / "receipts").glob("*.json"))
    target.write_text("{}")
    with pytest.raises((ValueError, KeyError)):
        batch.prepare(run, run.parent)


def test_report_uses_external_ratings_and_counts_failures(run: Path) -> None:
    from experiments.local_revision.outcomes import report

    _finish(run)
    data = report.score(run)
    assert "quality" not in data
    assert data["operations"]["L/rejected"] == 1
    assert data["costs"]["actual"]["requests"] == 16
    assert data["costs"]["incremental"]["G"]["requests"] == 2
    with pytest.raises(ValueError, match="rulings"):
        report.score(run, rulings=run)
    evaluate.review(run)
    ranks = run / "ranks"
    facts = run / "ratings"
    ranks.mkdir()
    facts.mkdir()
    for path in run.glob("rank-*.json"):
        packet = read(path)
        label, case = next(iter(packet["cases"].items()))
        order = [
            [n] for n in sorted(case["texts"], key=lambda n: len(case["texts"][n]))
        ]
        vote = {"order": order, "reason": "easy"}
        write(
            ranks / (packet["reader"] + ".json"),
            {"assignment": packet["assignment"], "cases": {label: vote}},
        )
    evaluate.review(run, ranks)
    ok = {
        "facts": [["preserved", BRIEF]],
        "additions": [],
        "verdict": "ok",
        "reason": "present",
    }
    wrong = {
        **ok,
        "additions": ["We guarantee"],
        "verdict": "error",
        "reason": "invention",
    }
    for path in run.glob("facts-*.json"):
        packet = read(path)
        label, case = next(iter(packet["cases"].items()))
        answers = {
            n: wrong if t == DRAFT and packet["reader"] != "r00" else ok
            for n, t in case["texts"].items()
        }
        write(
            facts / (packet["reader"] + ".json"),
            {"assignment": packet["assignment"], "cases": {label: answers}},
        )
    first = report.score(run, facts)
    assert first["readings"]["disputed"] == 1
    disputes = read(run / "disputes.json")
    rulings = run / "rulings.json"
    write(
        rulings,
        {
            "assignment": disputes["assignment"],
            "cases": dict.fromkeys(disputes["cases"], wrong),
        },
    )
    data = report.score(run, facts, rulings)
    assert data == report.score(run, facts, rulings)
    assert data["readings"]["adjudicated"] == 1
    assert DRAFT not in str(data)
    assert "We guarantee" not in str(data)
    assert PRIVATE not in str(data)
    methods = data["quality"]["all"]["methods"]
    assert methods["D"]["material"] == 3
    assert methods["L"]["failed"] == 1
    assert methods["L"]["claims"]["added"]["repaired"] == 1
    assert methods["T"]["under"] == 3
    assert methods["T"]["usable"] == 0
    assert methods["T"]["repaired"] == 3
    assert methods["P"]["failed"] == 1
    assert methods["G"]["failed"] == 1
    assert data["quality"]["eligible"]["modifiers"]["assigned"] == 0
    with pytest.raises(ValueError, match="adjudication"):
        report.score(run, facts)


def test_cli_and_missing_draft(
    run: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from experiments.local_revision.outcomes.__main__ import main

    def invoke(*args: object) -> None:
        monkeypatch.setattr("sys.argv", ["outcomes", *map(str, args)])
        main()

    invoke("freeze", run.parent / "recipe.json", run, "--worker", run.parent / "worker")
    for key in read(run / "draft-requests.json"):
        _answer(run, key, "", "empty")
    invoke("select", run, run.parent)
    for path in run.glob("select-*.json"):
        packet = read(path)
        label, case = next(iter(packet["cases"].items()))
        assert case["draft"] is None
        answer = {"action": "review", "reason": "No draft."}
        write(
            run.parent / path.name.removeprefix("select-"),
            {"assignment": packet["assignment"], "cases": {label: answer}},
        )
    invoke("prepare", run, run.parent)
    assert read(run / "edit-requests.json") == {}
    invoke("finish", run, run.parent)
    invoke("review", run)
    invoke("read", run)
    invoke("score", run)
    assert PRIVATE not in capsys.readouterr().out
    with pytest.raises(SystemExit):
        invoke("score", run, "--grades", run)


def test_stress_limits(run: Path) -> None:
    def update(name: str, text: str) -> None:
        (run.parent / name).write_text(text)

    import json

    source = read(run.parent / "briefs.json")
    source[0]["brief"] = "Write 300\u2013500 words."
    source[0]["contract"]["words"].update(min=300, max=500)
    update("briefs.json", json.dumps(source))
    recipe = read(run.parent / "recipe.json")
    recipe.update(sample="stress", seeds=[681])
    update("recipe.json", json.dumps(recipe))
    assert _freeze(run)["requests"] == 1
    assert design.manifest(run)["spec"]["models"]["test"]["max_tokens"] == 1152
