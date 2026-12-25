"""Check review assignment provenance and shared worker requests without inference."""

from collections import Counter
from pathlib import Path

import pytest
from benchmarks.local_editing import Record, cases, digest, read, request, unlock, write
from experiments.local_revision import study, trial
from experiments.local_revision.archive import REVIEWS, ROOT, raw
from experiments.local_revision.outcomes import design, pilot


def _core(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, sample: str) -> Path:
    worker = tmp_path / "worker.py"
    worker.write_text("pass\n")
    docs = REVIEWS / "2026-12-15-outcomes"
    recipe = read(docs / f"{sample}-study.json")
    recipe["worker_sha256"] = raw(worker.read_bytes())
    for field in ("models", "source", "protocol"):
        recipe[field] = str(docs / recipe[field])
    write(tmp_path / "recipe.json", recipe)

    def build(*_: object) -> Record:
        return {"root": str(ROOT), "identity": {"source_sha256": "a" * 64}}

    monkeypatch.setattr(design, "build", build)
    monkeypatch.setattr(study, "build", build)
    monkeypatch.setattr(design, "verify_build", lambda _: None)
    design.freeze(tmp_path / "recipe.json", tmp_path / "run", worker)
    return worker


def test_pilot_shares_worker_requests_and_only_reviews_frozen_subset(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    worker = _core(tmp_path, monkeypatch, "core")
    root, inputs, review = (tmp_path / p for p in ("run", "inputs", "review"))
    receipt = pilot.freeze(root, inputs, review, worker)
    core, saved = unlock(root, "manifest"), unlock(review, "manifest")
    assert receipt["selected"] == 12
    assert receipt["requests"] == 72
    assert receipt["core_manifest"] == saved["recipe"]["core_manifest"] == digest(core)
    assert receipt["drafts"] == core["drafts"]
    assert (root / "draft-requests.json").read_bytes() == (
        review / "draft-requests.json"
    ).read_bytes()
    assert saved["contracts"] == {k: v["contract"] for k, v in core["metadata"].items()}
    assert set(saved["assignments"]) == set(core["selection"].values())
    assert saved["policy"]["primary"] == "F-A"
    assert not list((review / "receipts").iterdir())
    edits = {}
    for case in cases(saved["spec"]):
        model = saved["spec"]["models"][case["model"]]
        draft = f"Synthetic text for {case['id']}."
        expected = request(case, model, draft)
        assert design.full({"brief": case, "D": draft}, model, "P") == expected
        edits[digest(expected)] = expected
    assert len(edits) == 72
    for editor in ("editor1", "editor2", "editor3"):
        assert Counter(a[editor] for a in saved["assignments"].values()) == {
            "A": 4,
            "F": 4,
            "S": 4,
        }
    with pytest.raises(FileExistsError):
        pilot.freeze(root, inputs, review, worker)


@pytest.mark.parametrize("sample", ["stress", "core"])
def test_pilot_refuses_stress_or_changed_requests(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, sample: str
) -> None:
    worker = _core(tmp_path, monkeypatch, sample)
    root = tmp_path / "run"
    if sample == "core":
        (root / "draft-requests.json").write_text("{}")
    with pytest.raises(ValueError, match=r"core sample|changed requests"):
        pilot.freeze(root, tmp_path / "inputs", tmp_path / "review", worker)
    assert not (tmp_path / "inputs").exists()


def _answer(answers: Path, job: Record, status: str = "stop") -> None:
    key = digest(job)
    write(
        answers / f"{key}.json",
        {
            "request": key,
            "model_sha256": job["configuration"]["sha256"],
            "attempts": [
                {
                    "status": status,
                    "text": "A synthetic passage.",
                    "seconds": 1,
                    "input_tokens": 20,
                    "output_tokens": 5,
                }
            ],
        },
    )


@pytest.mark.parametrize("failed_draft", [True, False])
def test_preview_waits_for_all_selected_edits_and_matches_final_packets(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, failed_draft: bool
) -> None:
    worker = _core(tmp_path, monkeypatch, "core")
    monkeypatch.setattr(study, "verify_build", lambda _: None)

    def scan(_build: Record, policy: str, text: str) -> Record:
        return {"source_sha256": raw(text.encode()), "policy": policy, "stdout": ""}

    monkeypatch.setattr(study, "scan", scan)
    monkeypatch.setattr(pilot, "scan", scan)
    root, answers = tmp_path / "review", tmp_path / "answers"
    answers.mkdir()
    pilot.freeze(tmp_path / "run", tmp_path / "inputs", root, worker)
    manifest = study.manifest(root)
    spec = manifest["spec"]
    missing = next(iter(manifest["assignments"])) if failed_draft else None
    for case in cases(spec):
        job = request(case, spec["models"][case["model"]])
        _answer(answers, job, "length" if case["id"] == missing else "stop")
    assert study.collect(root, answers)["stage"] == "edits"
    drafts = study.stage(root, "drafts", manifest)
    queue = read(root / "edit-requests.json")
    selected = []
    for case in cases(spec):
        key = case["id"]
        if key in manifest["assignments"] and key != missing:
            model = spec["models"][case["model"]]
            selected.append(digest(request(case, model, drafts["rows"][key]["D"])))

    for idx in selected[:-1]:
        _answer(answers, queue[idx])
    other = next(iter(queue.keys() - set(selected)))
    _answer(answers, queue[other])
    assert pilot.preview(root, answers) == {"remaining": 1, "assignments": 0}
    assert not (root / f"receipts/{other}.json").exists()
    assert not list(root.glob("editor*"))
    for idx in selected[:-1]:
        study.stage(root, "receipts/" + idx, drafts)
    _answer(answers, queue[selected[-1]], "length")
    ready = {"remaining": 0, "assignments": 3 * len(selected)}
    assert pilot.preview(root, answers) == ready
    assert pilot.preview(root, answers) == ready
    assert not any(
        (root / f"{s}.json").exists() for s in ("edits", "comparisons", "packets")
    )
    files = {p: p.read_bytes() for p in root.glob("editor*/*")}
    assert len(files) == ready["assignments"] + 3
    assert sum(b"Edit P failed" in data for data in files.values()) == 3
    for idx, job in queue.items():
        if idx not in selected and idx != other:
            _answer(answers, job)
    assert study.collect(root, answers)["remaining"] == 0
    study.compare(root)
    assert trial.review(root)["assignments"] == ready["assignments"]
    assert files == {p: p.read_bytes() for p in root.glob("editor*/*")}
    study.stage(root, "packets", unlock(root, "comparisons"))
    next(iter(files)).write_text("changed")
    with pytest.raises(ValueError, match="changed review packet"):
        pilot.preview(root, answers)
    (root / "edit-requests.json").write_text("{}")
    with pytest.raises(ValueError, match="edit requests changed"):
        pilot.preview(root, answers)
