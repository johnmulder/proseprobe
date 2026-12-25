"""Exercise a complete offline run using synthetic drafts and locked decisions."""

import json
from collections import Counter
from pathlib import Path

import pytest
from benchmarks.local_editing import EDIT, Record, cases, digest, read, unlock, write
from experiments.local_revision import study, trial
from experiments.local_revision.analysis import _verdict, score
from experiments.local_revision.archive import REVIEWS, baseline, raw
from experiments.local_revision.fidelity import validate_contract

RECIPE = REVIEWS / "2026-12-15-revision/study.json"


def test_public_baseline_and_rotation() -> None:
    totals = baseline()
    assert totals["assigned"] == 48
    assert totals["pairs"] == 47
    assert totals["shared_failures"] == 1
    assert totals["would_revert"] == 19
    assert totals["restored_errors"] == 7
    assert totals["fixed_errors"] == 1
    assert totals["errors_despite_passing"] == 11
    assert (totals["P_errors"], totals["after_reversion"]) == (17, 23)
    recipe = read(RECIPE)
    spec = read(RECIPE.parent / recipe["source"])
    contracts = read(RECIPE.parent / recipe["requirements"])
    for b in spec["briefs"]:
        validate_contract(b, contracts[b["id"]])
    design = cases(spec)
    assignment = study._selection(recipe, design)
    selected = [c for c in design if c["id"] in assignment]
    assert len(selected) == 12
    assert len({(c["model"], c["genre"]) for c in selected}) == 12
    assert (
        len({(c["genre"], contracts[c["brief_id"]]["words"]["min"]) for c in selected})
        == 12
    )
    assert all(sorted(a.values()) == list("AFS") for a in assignment.values())
    for model in spec["models"]:
        for editor in trial.EDITORS:
            assert Counter(
                assignment[c["id"]][editor] for c in selected if c["model"] == model
            ) == dict.fromkeys("AFS", 2)
    recipe["selection"].append(recipe["selection"][0])
    with pytest.raises(ValueError, match="exposure"):
        study._selection(recipe, design)


@pytest.fixture
def run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    recipe = read(RECIPE)
    spec = read(RECIPE.parent / recipe["source"])
    spec["models"] = {"demo": spec["models"]["gemma"]}
    spec["briefs"] = [
        dict(
            spec["briefs"][0],
            brief="Write a short update.",
            facts=["The gate opens Monday."],
            questions=[{"question": "Secret prompt", "answer": "Secret key"}],
        )
    ]
    worker = tmp_path / "worker.py"
    worker.write_text("pass\n")
    write(tmp_path / "source.json", spec)
    write(
        tmp_path / "requirements.json",
        {
            "C01": {
                "version": 1,
                "brief_id": "C01",
                "facts": [
                    {
                        "index": 0,
                        "id": "gate",
                        "required": True,
                        "actor": "Private annotation",
                    }
                ],
                "literals": [],
            }
        },
    )
    recipe.update(
        archive=None,
        protocol=str(RECIPE.parent / recipe["protocol"]),
        source="source.json",
        selection=[{"brief": "C01", "model": "demo", "seed": 681}],
        worker_sha256=raw(worker.read_bytes()),
    )
    write(tmp_path / "recipe.json", recipe)
    monkeypatch.setattr(
        study,
        "build",
        lambda *_: {"root": str(study.ROOT), "identity": {"source_sha256": "test"}},
    )
    monkeypatch.setattr(study, "verify_build", lambda _: None)

    def scan(_build: Record, policy: str, text: str) -> Record:
        return {
            "policy": policy,
            "stdout": "",
            "hashes": [],
            "source_sha256": raw(text.encode()),
        }

    monkeypatch.setattr(study, "scan", scan)
    monkeypatch.setattr(trial, "scan", scan)
    root = tmp_path / "run"
    study.freeze(tmp_path / "recipe.json", root, worker=worker)
    return root


def _answer(root: Path, queue: str, text: str, status: str = "stop") -> Path:
    [(key, job)] = read(root / queue).items()
    assert digest(job) == key
    assert "Secret" not in job["prompt"]
    assert "Private" not in job["prompt"]
    if queue.startswith("edit"):
        assert job["prompt"].startswith(EDIT)
        assert "Optional review notes:" not in job["prompt"]
    path = root.parent / f"{key}.json"
    write(
        path,
        {
            "request": key,
            "model_sha256": job["configuration"]["sha256"],
            "attempts": [
                {
                    "status": status,
                    "text": text,
                    "seconds": 0.4,
                    "input_tokens": 20,
                    "output_tokens": 8,
                }
            ],
        },
    )
    return path


def _load(run: Path, status: str = "stop") -> None:
    assert study.collect(run, run.parent)["remaining"] == 1
    _answer(run, "draft-requests.json", "The gate opens Monday.")
    pending = study.collect(run, run.parent)
    assert pending["remaining"] == 1
    assert pending["stage"] == "edits"
    assert read(run / pending["queue"]) == read(run / "edit-requests.json")
    _answer(run, "edit-requests.json", "The gate will open Monday.", status)
    initial = study.collect(run, run.parent)
    assert initial == study.collect(run, run.parent)
    assert initial["pairs"] == int(status == "stop")
    assert study.compare(run) == study.compare(run)
    assert trial.review(run)["assignments"] == 3


def test_intake_conflict_preserved(run: Path) -> None:
    path = run.parent / "requirements.json"
    path.write_text(json.dumps({"C01": {"clarification": "Monday or Tuesday?"}}))
    root = run.parent / "unresolved"
    with pytest.raises(ValueError, match="clarify"):
        study.freeze(run.parent / "recipe.json", root, worker=run.parent / "worker.py")
    assert unlock(root, "intake")["pending"] == {"C01": "Monday or Tuesday?"}
    assert not (root / "draft-requests.json").exists()


@pytest.mark.parametrize(
    "file", ["source.json", "recipe.json", "requirements.json", "worker.py"]
)
def test_byte_drift_and_no_replacement(run: Path, file: str) -> None:
    with pytest.raises(FileExistsError):
        study.freeze(run.parent / "recipe.json", run, worker=run.parent / "worker.py")
    path = run.parent / file
    path.write_bytes(path.read_bytes() + b" ")
    with pytest.raises(ValueError, match="input changed"):
        study.manifest(run)


def test_stale_receipt_prompt_and_policy(
    run: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = _answer(run, "draft-requests.json", "Raw\r\ntext")
    study.collect(run, run.parent)
    receipt = unlock(run, "receipts/" + path.stem)
    assert receipt["text_sha256"] == raw(b"Raw\r\ntext")
    path.write_bytes(path.read_bytes() + b" ")
    with pytest.raises(ValueError, match="stale"):
        study.collect(run, run.parent)
    with monkeypatch.context() as patch:
        patch.setattr(study, "EDIT", "changed")
        with pytest.raises(ValueError, match="request drift"):
            study.manifest(run)
    with monkeypatch.context() as patch:
        patch.setattr(study, "identity", lambda: "changed")
        with pytest.raises(ValueError, match="experiment"):
            study.manifest(run)
    path = run / "manifest.json"
    data = read(path)
    data["data"]["policy"]["repair_limit"] = 2
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="changed manifest"):
        study.manifest(run)


def test_wrong_model_and_packet(run: Path) -> None:
    path = _answer(run, "draft-requests.json", "An answer.")
    data = read(path)
    data["model_sha256"] = "1" * 64
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="model"):
        study.collect(run, run.parent)
    assert not (run / "drafts.json").exists()


def test_length_failure_stays_visible(run: Path) -> None:
    _load(run, "length")
    for editor in trial.EDITORS:
        [page] = (run / editor).glob("*.md")
        assert "Edit P failed" in page.read_text()
    page.write_text("replaced")
    with pytest.raises(ValueError, match="changed review packet"):
        trial.review(run)


def test_optional_fact_omission() -> None:
    c = {
        "brief": {"facts": ["First", "Second"]},
        "contract": {
            "facts": [{"index": 0, "required": True}, {"index": 1, "required": False}]
        },
    }
    rating = {
        "facts": [["preserved", "First"], ["missing", None]],
        "additions": [],
        "verdict": "ok",
        "reason": "Optional.",
    }
    assert _verdict(rating, c, "First") == "ok"
    c["contract"]["facts"][1]["required"] = True
    with pytest.raises(ValueError, match="inconsistent"):
        _verdict(rating, c, "First")


def _editors(run: Path) -> Path:
    folder = run.parent / "decisions"
    folder.mkdir()
    frozen = unlock(run, "manifest")
    for editor in trial.EDITORS:
        index = read(run / editor / "index.json")
        [key] = index["packets"]
        arm = frozen["assignments"][key][editor]
        page = (run / editor / f"{key}.md").read_text()
        assert "Secret" not in page
        assert "Private" not in page
        method = "P" if arm == "F" else "D"
        text = unlock(run, "edits")["rows"][key][method]
        decision: Record = {
            "action": {"A": "keep", "F": "accept", "S": "refer"}[arm],
            "reason": "test",
            "parent": method,
            "parent_sha256": raw(text.encode()),
            "reviewer_type": "agent",
            "elapsed_seconds": None,
            "affected_facts": [],
        }
        if arm == "S":
            decision["question"] = "Is this confirmed?"
        else:
            decision["evidence"] = {
                "0": '"Monday" names the opening day.',
                "additions": "No new promises.",
            }
        write(folder / f"{editor}.json", {"index": index, "decisions": {key: decision}})
    return folder


def test_batch_preflight_and_missing_keys(run: Path) -> None:
    _load(run)
    folder = _editors(run)
    path = folder / "editor1.json"
    data = read(path)
    [choice] = data["decisions"].values()
    choice.update(reviewer_type="human", elapsed_seconds=8)
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="separate"):
        trial.review(run, decisions=folder)
    choice["parent_sha256"] = "stale"
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="parent"):
        trial.review(run, decisions=folder)
    data["decisions"].clear()
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="assignment"):
        trial.review(run, decisions=folder)
    assert not (run / "proposals.json").exists()


def test_three_conditions_rank_before_source_and_dispute(run: Path) -> None:
    _load(run)
    decisions = _editors(run)
    trial.review(run, decisions=decisions)
    assert not list(run.glob("facts-*.json"))
    with pytest.raises(FileNotFoundError):
        trial.review(run, questions=True)
    rankings = run.parent / "rank"
    rankings.mkdir()
    for reader in trial.READERS:
        packet = read(run / f"rank-{reader}.json")
        [(key, item)] = packet["cases"].items()
        assert item.keys() == {"audience", "purpose", "texts"}
        assert len(item["texts"]) == 2
        order = sorted(item["texts"], key=lambda i: "will" not in item["texts"][i])
        write(
            rankings / f"{reader}.json",
            {
                "assignment": packet["assignment"],
                "cases": {
                    key: {"order": [[v] for v in order], "reason": "Natural cadence."}
                },
            },
        )
    second = rankings / "reader2.json"
    original = second.read_bytes()
    invalid = read(second)
    invalid["cases"][key]["order"] = [["1", "1"]]
    second.write_text(json.dumps(invalid))
    with pytest.raises(ValueError, match="incomplete ranking"):
        trial.review(run, rankings=rankings)
    assert not list(run.glob("facts-*.json"))
    second.write_bytes(original)
    trial.review(run, rankings=rankings)
    assert trial.review(run, questions=True) == {"open": 1}
    resolutions = run.parent / "resolutions"
    resolutions.mkdir()
    for editor in trial.EDITORS:
        prompts = read(run / f"questions-{editor}.json")
        write(
            resolutions / f"{editor}.json",
            {
                "assignment": prompts["assignment"],
                "cases": {
                    code: dict.fromkeys(
                        row["questions"],
                        'The phrase "opens Monday" supports the future tense.',
                    )
                    for code, row in prompts["cases"].items()
                },
            },
        )
    trial.review(run, resolutions=resolutions)
    ratings = run.parent / "ratings"
    ratings.mkdir()
    clean = {
        "facts": [["preserved", "Monday"]],
        "verdict": "ok",
        "reason": "Day retained.",
        "additions": [],
    }
    for reader in trial.READERS:
        packet = read(run / f"facts-{reader}.json")
        [(key, item)] = packet["cases"].items()
        assert "Secret" not in str(item)
        assert "Monday" in item["facts"][0]
        responses = {
            k: clean
            if reader == "reader1" or "will" not in t
            else {**clean, "verdict": "unresolved"}
            for k, t in item["texts"].items()
        }
        write(
            ratings / f"{reader}.json",
            {"assignment": packet["assignment"], "cases": {key: responses}},
        )
    with pytest.raises(ValueError, match="reader assignment"):
        score(run, rankings)
    first = score(run, ratings)
    assert first["pilot"]["disputed"] == 1
    assert first["pilot"]["groups"]["all"]["methods"]["F"]["unknown"] == 1
    disputes = read(run / "disputes.json")
    [code] = disputes["cases"]
    third = run.parent / "third.json"
    write(third, {"assignment": disputes["assignment"], "cases": {code: clean}})
    final = score(run, ratings, third)
    assert final == score(run, ratings, third)
    with pytest.raises(ValueError, match="adjudication"):
        score(run, ratings)
    summary = final["pilot"]["groups"]["all"]
    assert summary["methods"]["A"]["usable_unchanged"] == 1
    assert summary["methods"]["A"]["joint"] == 0
    assert summary["methods"]["S"]["usable"] == 0
    assert summary["methods"]["F"]["proposed_joint"] == 1
    assert summary["methods"]["F"]["usable"] == 0
    assert summary["methods"]["F"]["after_clarification_usable"] == 1
    assert summary["comparisons"]["F-A"]["wins"] == 2
    assert summary["comparisons"]["S-A"]["losses"] == 2
    assert summary["comparisons"]["F-P"]["ties"] == 2
    assert "Monday" not in str(final)


def test_late_text_retained_only_for_audit() -> None:
    selected = {"one": {"D": "Draft", "P": None}}
    choices = {"results": {"one": {"A": {"text": "Late", "disposition": "timeout"}}}}
    for rows in trial._anonymous(selected, choices, 681).values():
        [row] = rows.values()
        assert row["texts"] == {"1": "Draft"}
        assert "A" not in row["methods"]
    assert choices["results"]["one"]["A"]["text"] == "Late"
