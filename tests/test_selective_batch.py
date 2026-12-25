"""Replay offline selective edits from synthetic, individually bound responses."""

import json
import sys
from pathlib import Path

import pytest
from benchmarks.local_editing import EDIT, Record, digest, read, unlock, write
from experiments.local_revision.archive import ROOT, raw
from experiments.local_revision.selective import batch, design, readings, report
from experiments.local_revision.selective.__main__ import main

CHALLENGE = "Welcome to the café.\r\n\r\nThe deposit is £63. Please pay at the desk."
CONTROL = CHALLENGE.replace("£63", "£36")
FULL = "Pay the £36 deposit at the desk."
KEEP = '{"action":"keep"}'


@pytest.fixture
def run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    worker = tmp_path / "worker.py"
    worker.write_text("pass\n")
    (tmp_path / "protocol.md").write_text("Synthetic development run.")
    model = {
        "sha256": "a" * 64,
        "runtime": "offline",
        "template": "demo",
        "settings": "test",
        "context": 4096,
        "max_tokens": 512,
    }
    write(tmp_path / "models.json", {"models": {"demo": model}})
    fact = {
        "id": "private-id",
        "index": 0,
        "required": True,
        "values": ["£36"],
        "actor": "private annotation",
    }
    source = {
        "id": "cafe",
        "group": "booking",
        "genre": "notice",
        "profile": "general",
        "split": "development",
        "origin": "synthetic",
        "audience": "Guests",
        "purpose": "Explain the deposit.",
        "brief": "Write a short notice.",
        "facts": ["The deposit is £36."],
        "protected": [],
        "questions": [{"question": "private question", "answer": "private answer"}],
        "contract": {"version": 1, "brief_id": "cafe", "facts": [fact], "literals": []},
        "anchors": [
            {
                "fact_id": "private-id",
                "anchor": "deposit",
                "value": "£36",
                "kind": "currency",
            }
        ],
        "challenge": CHALLENGE,
        "control": CONTROL,
    }
    write(tmp_path / "source.json", [source])
    write(
        tmp_path / "recipe.json",
        {
            "version": 1,
            "study": "offline",
            "baseline": None,
            "primary": "L-P",
            "policies": ["source"],
            "seeds": [681, 682, 683],
            "models": "models.json",
            "protocol": "protocol.md",
            "source": "source.json",
            "worker_sha256": raw(worker.read_bytes()),
        },
    )
    monkeypatch.setattr(
        design,
        "build",
        lambda *_: {"root": str(ROOT), "identity": {"source_sha256": "demo"}},
    )
    monkeypatch.setattr(design, "verify_build", lambda _: None)
    monkeypatch.setattr(
        batch,
        "scan",
        lambda _, profile, text: {
            "policy": profile,
            "source_sha256": raw(text.encode()),
        },
    )
    return tmp_path / "run"


def _freeze(run: Path, sample: str = "generated") -> Record:
    return design.freeze(
        run.parent / "recipe.json", run, run.parent / "worker.py", sample
    )


def _reply(run: Path, key: str, text: str, status: str = "stop") -> Path:
    path = run.parent / f"{key}.json"
    write(
        path,
        {
            "request": key,
            "model_sha256": "a" * 64,
            "attempts": [
                {
                    "status": status,
                    "text": text,
                    "seconds": 0.1,
                    "input_tokens": 120,
                    "output_tokens": 15,
                }
            ],
        },
    )
    return path


def test_generated_resume_and_reconstruct(run: Path) -> None:
    assert _freeze(run)["requests"] == 3
    drafts = read(run / "draft-requests.json")
    assert "private" not in str(drafts)
    assert "£63" not in str(drafts)
    first, second, third = drafts
    original = _reply(run, first, CHALLENGE)
    pending = batch.prepare(run, run.parent)
    assert read(run / pending["queue"]) == {k: drafts[k] for k in (second, third)}
    assert not (run / "targets.json").exists()
    assert not (run / "edit-requests.json").exists()
    original.unlink()  # Only the imported receipt is needed for resumption.
    _reply(run, second, CONTROL)
    _reply(run, third, "Unfinished.", "length")
    prepared = batch.prepare(run, run.parent)
    assert prepared == batch.prepare(run, run.parent)
    assert prepared["eligible"] == {"source": 1}
    selected, skipped, failed = unlock(run, "targets")["rows"].values()
    assert selected["draft_sha256"] == raw(CHALLENGE.encode())
    assert selected["generation"] == digest(unlock(run, "receipts/" + first))
    calls = selected["requests"]
    assert calls.keys() == {"P", "source/W", "source/L"}
    assert skipped["requests"].keys() == {"P"}
    assert failed["requests"] == {}
    jobs = read(run / "edit-requests.json")
    assert jobs.keys() == {*calls.values(), skipped["requests"]["P"]}
    assert "private" not in str(jobs)
    assert all(k == digest(job) and job["temperature"] == 0 for k, job in jobs.items())
    assert jobs[calls["P"]]["prompt"].startswith(EDIT)
    assert jobs[calls["P"]]["prompt"].endswith(CHALLENGE)
    _reply(run, calls["P"], FULL)
    _reply(run, skipped["requests"]["P"], FULL)
    _reply(run, calls["source/W"], KEEP)
    pending = batch.finish(run, run.parent)
    local = calls["source/L"]
    assert read(run / pending["queue"]) == {local: jobs[local]}
    assert not (run / "results.json").exists()
    _reply(run, local, '{"action":"replace","text":"The deposit is £36."}')
    completed = batch.finish(run, run.parent)
    assert completed == batch.finish(run, run.parent)
    _, targets, saved = batch.evidence(run)
    assert digest(targets) == prepared["targets"]
    assert digest(saved) == completed["results"]
    corrected, unchanged, missing = saved["rows"].values()
    assert batch.versions(selected, corrected, "source") == {
        "D": CHALLENGE,
        "P": FULL,
        "G": FULL,
        "W": CHALLENGE,
        "L": CONTROL,
    }
    assert corrected["outcomes"]["source"]["W"]["status"] == "keep"
    assert corrected["scans"]["source/L"] == unchanged["scans"]["D"]
    assert batch.versions(skipped, unchanged, "source") == {
        "D": CONTROL,
        "P": FULL,
        "G": CONTROL,
        "W": CONTROL,
        "L": CONTROL,
    }
    assert unchanged["outcomes"]["source"]["L"]["status"] == "skipped"
    assert batch.versions(failed, missing, "source") == dict.fromkeys("DPGWL")
    assert missing["outcomes"]["source"]["L"]["status"] == "no-draft"
    assert missing["scans"] == {}

    # A new digest for a substituted output cannot replace replay of the patch.
    corrected["outputs"]["source/L"] = FULL
    (run / "results.json").write_text(
        json.dumps({"sha256": digest(saved), "data": saved})
    )
    with pytest.raises(ValueError, match="candidate replay"):
        batch.evidence(run)


def test_authored_pairs_rejected_and_failed_edits(run: Path) -> None:
    frozen = _freeze(run, "authored")
    assert (frozen["requests"], frozen["assignments"]) == (0, 2)
    assert batch.prepare(run, run.parent)["requests"] == 4
    challenge, control = unlock(run, "targets")["rows"].values()
    assert [r["case"]["kind"] for r in (challenge, control)] == ["challenge", "control"]
    assert challenge["case"]["brief_sha256"] == control["case"]["brief_sha256"]
    calls = challenge["requests"]
    _reply(run, calls["P"], FULL, "length")
    _reply(run, calls["source/W"], KEEP, "refusal")
    _reply(run, calls["source/L"], "invalid JSON")
    _reply(run, control["requests"]["P"], FULL)
    batch.finish(run, run.parent)
    _, _, saved = batch.evidence(run)
    result = saved["rows"][challenge["case"]["id"]]
    assert batch.versions(challenge, result, "source") == {
        "D": CHALLENGE,
        "P": None,
        "G": None,
        "W": None,
        "L": None,
    }
    outcomes = result["outcomes"]["source"]
    assert outcomes["W"] == {"status": "failure", "reason": "refusal", "text": None}
    assert outcomes["L"]["status"] == "rejected"
    assert result["scans"].keys() == {"D"}
    assert unlock(run, "receipts/" + calls["source/L"])["text"] == "invalid JSON"
    counts = report.score(run)["operations"]["source"]
    assert counts["challenge"]["L/rejected"] == counts["challenge"]["W/failure"] == 1
    assert counts["challenge"]["L/referred"] == counts["challenge"]["W/referred"] == 1
    assert counts["control"]["L/skipped"] == 1
    # A reader must never receive both passages from this source group.
    assert readings.packets(run)["assignments"] == 4
    assert all(len(read(p)["cases"]) == 1 for p in run.glob("rank-*.json"))


@pytest.mark.parametrize(
    "file", ["worker.py", "source.json", "models.json", "protocol.md", "recipe.json"]
)
def test_frozen_input_drift(run: Path, file: str) -> None:
    _freeze(run)
    with pytest.raises(FileExistsError):
        _freeze(run)
    path = run.parent / file
    path.write_bytes(path.read_bytes() + b" ")
    with pytest.raises(ValueError, match="changed study inputs"):
        batch.prepare(run, run.parent)


def test_freeze_rejects_confirmation_and_unexpected_worker(run: Path) -> None:
    path = run.parent / "source.json"
    [source] = read(path)
    path.write_text(json.dumps([{**source, "split": "confirmation"}]))
    with pytest.raises(ValueError, match="development only"):
        _freeze(run)
    path.write_text(json.dumps([source]))
    (run.parent / "worker.py").write_text("different worker")
    with pytest.raises(ValueError, match="unexpected worker"):
        _freeze(run)
    assert not run.exists()


def test_changed_draft_prompt(run: Path) -> None:
    _freeze(run)
    path = run / "draft-requests.json"
    jobs = read(path)
    jobs[next(iter(jobs))]["prompt"] += " New requirement."
    path.write_text(json.dumps(jobs))
    with pytest.raises(ValueError, match="changed prompts"):
        batch.prepare(run, run.parent)


def test_changed_selector_after_preparation(
    run: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _freeze(run, "authored")
    batch.prepare(run, run.parent)
    monkeypatch.setattr(batch, "code", lambda *_: "different")
    with pytest.raises(ValueError, match="code changed"):
        batch.finish(run, run.parent)


def test_mismatched_and_late_receipt(run: Path) -> None:
    _freeze(run)
    first, second, _ = read(run / "draft-requests.json")
    path = _reply(run, first, CHALLENGE)
    data = read(path)
    path.write_text(json.dumps({**data, "request": second}))
    with pytest.raises(ValueError, match="request or model mismatch"):
        batch.prepare(run, run.parent)
    assert not (run / "receipts" / path.name).exists()
    path.write_text(json.dumps(data))
    batch.prepare(run, run.parent)
    data["attempts"][0]["text"] = CONTROL
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="stale"):
        batch.prepare(run, run.parent)
    assert unlock(run, "receipts/" + first)["text"] == CHALLENGE


def test_queue_order_locked_before_editing(run: Path) -> None:
    _freeze(run, "authored")
    batch.prepare(run, run.parent)
    path = run / "edit-requests.json"
    jobs = read(path)
    path.write_text(json.dumps(dict(reversed(jobs.items()))))
    with pytest.raises(ValueError, match="changed worker queue"):
        batch.prepare(run, run.parent)
    with pytest.raises(ValueError, match="changed edit requests"):
        batch.finish(run, run.parent)


def test_selector_change_before_draft_import(
    run: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _freeze(run)
    original = design.code
    monkeypatch.setattr(
        design,
        "code",
        lambda *modules: "changed" if "selection" in modules else original(*modules),
    )
    with pytest.raises(ValueError, match="changed study inputs"):
        batch.prepare(run, run.parent)


def _rankings(run: Path) -> tuple[Path, list[Record]]:
    rankings = run.parent / "rankings"
    rankings.mkdir()
    packets = [read(path) for path in sorted(run.glob("rank-*.json"))]
    orders = []
    for packet in packets:
        [(key, item)] = packet["cases"].items()
        assert item.keys() == {"audience", "purpose", "texts"}
        texts = item["texts"]
        assert set(texts.values()) == {CHALLENGE, FULL, CONTROL}
        assert len(texts) == 3
        orders.append(list(texts.values()))
        preferred = [CONTROL, FULL, CHALLENGE]
        order = sorted(texts, key=lambda label: preferred.index(texts[label]))
        vote = {"order": [[v] for v in order], "reason": "Welcoming tone."}
        write(
            rankings / f"{packet['reader']}.json",
            {"assignment": packet["assignment"], "cases": {key: vote}},
        )
    assert orders[0] == orders[1][::-1]
    assert not list(run.glob("facts-*.json"))
    return rankings, packets


def _ratings(run: Path, packets: list[Record]) -> tuple[Path, Record]:
    ratings = run.parent / "ratings"
    ratings.mkdir()
    clean = {
        "facts": [["preserved", "£36"]],
        "additions": [],
        "verdict": "ok",
        "reason": "Amount matches.",
    }
    error = {
        "facts": [["contradicted", "£63"]],
        "additions": [],
        "verdict": "error",
        "reason": "Amount reversed.",
    }
    for i, packet in enumerate(packets):
        reader = packet["reader"]
        facts = read(run / f"facts-{reader}.json")
        assert "private" not in str(facts)
        [(key, item)] = facts["cases"].items()
        assert item["facts"] == ["The deposit is £36."]
        assert item["texts"] == packet["cases"][key]["texts"]
        checks = {}
        for label, text in item["texts"].items():
            if i and text == CONTROL:
                checks[label] = {**clean, "verdict": "unresolved"}
            else:
                checks[label] = error if text == CHALLENGE else clean
        write(
            ratings / f"{reader}.json",
            {"assignment": facts["assignment"], "cases": {key: checks}},
        )

    return ratings, clean


def test_cli_blind_reading_and_adjudication(
    run: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def cli(*args: str | Path) -> Record:
        monkeypatch.setattr(sys, "argv", ["selective", *map(str, args)])
        main()
        result: Record = json.loads(capsys.readouterr().out)
        assert "private" not in str(result)
        assert "£" not in str(result)
        return result

    folder = run.parent
    cli(
        "freeze",
        folder / "recipe.json",
        run,
        "--sample",
        "generated",
        "--worker",
        folder / "worker.py",
    )
    first, second, third = read(run / "draft-requests.json")
    _reply(run, first, CHALLENGE)
    _reply(run, second, "", "refusal")
    _reply(run, third, "", "length")
    assert cli("prepare", run, folder)["requests"] == 3
    selected, _, _ = unlock(run, "targets")["rows"].values()
    calls = selected["requests"]
    _reply(run, calls["P"], FULL)
    _reply(run, calls["source/W"], KEEP)
    _reply(run, calls["source/L"], '{"action":"replace","text":"The deposit is £36."}')
    assert cli("finish", run, folder)["assignments"] == 3
    counts = cli("score", run)
    assert counts == cli("score", run)
    assert counts["quality"] == {}
    actual = counts["costs"]["actual"]
    assert actual["requests"] == actual["attempts"] == 6
    assert actual["input_tokens"] == 720
    assert actual["output_tokens"] == 90
    assert counts["costs"]["incremental"]["source/G"]["requests"] == 1
    operations = counts["operations"]["source"]["generated"]
    assert (
        operations["assigned"],
        operations["eligible"],
        operations["L/replace"],
    ) == (3, 1, 1)
    assert operations["excluded/missing-draft"] == 2

    assert cli("review", run)["assignments"] == 2
    rankings, packets = _rankings(run)
    last = rankings / f"{packets[1]['reader']}.json"
    valid = read(last)
    incomplete = read(last)
    last.write_text(json.dumps({**valid, "assignment": packets[0]["assignment"]}))
    with pytest.raises(ValueError, match="wrong reader assignment"):
        readings.packets(run, rankings)
    [vote] = incomplete["cases"].values()
    vote["order"].pop()
    last.write_text(json.dumps(incomplete))
    with pytest.raises(ValueError, match="incomplete ranking"):
        readings.packets(run, rankings)
    assert not list(run.glob("facts-*.json"))
    assert not (run / "rankings.json").exists()
    last.write_text(json.dumps(valid))
    cli("review", run, "--rankings", rankings)
    [vote] = valid["cases"].values()
    vote["order"].reverse()
    last.write_text(json.dumps(valid))
    with pytest.raises(ValueError, match="stale rankings"):
        readings.packets(run, rankings)

    ratings, clean = _ratings(run, packets)
    with pytest.raises(ValueError, match="wrong reader assignment"):
        report.score(run, rankings)
    provisional = cli("score", run, "--ratings", ratings)
    assert provisional["readings"]["unique_texts"] == 3
    assert provisional["readings"]["disputed"] == 1
    pending = provisional["quality"]["source"]["generated"]["all"]
    assert pending["methods"]["L"]["unresolved"] == 1
    assert pending["methods"]["L"]["usable"] == 0
    dispute = read(run / "disputes.json")
    [(code, task)] = dispute["cases"].items()
    assert task["text"] == CONTROL
    ruling = folder / "ruling.json"
    write(ruling, {"assignment": dispute["assignment"], "cases": {code: clean}})
    final = cli("score", run, "--ratings", ratings, "--rulings", ruling)
    assert final == report.score(run, ratings, ruling)
    assert final["readings"]["adjudicated"] == 1
    summary = final["quality"]["source"]["generated"]["all"]
    assert summary["methods"]["L"]["joint"] == summary["methods"]["L"]["repaired"] == 1
    assert summary["methods"]["W"]["material"] == 1
    assert summary["comparisons"]["L-P"]["wins"] == 2
    assert summary["comparisons"]["L-P"]["no_votes"] == 4
    assert summary["comparisons"]["G-P"]["ties"] == 2
    with pytest.raises(ValueError, match="sealed adjudication"):
        report.score(run, ratings)
    changed = ratings / f"{packets[0]['reader']}.json"
    revised = read(changed)
    [checks] = revised["cases"].values()
    checks["1"]["reason"] = "Amended after locking."
    changed.write_text(json.dumps(revised))
    with pytest.raises(ValueError, match="stale readings"):
        report.score(run, ratings, ruling)
