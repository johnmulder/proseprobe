"""Exercise the offline pilot with fake answers and a real isolated CLI."""

import copy
import json
from importlib import import_module
from pathlib import Path
from types import SimpleNamespace

import pytest
from benchmarks import local_editing as study
from benchmarks import local_scans as scans

ROOT = Path(__file__).parents[1]


@pytest.fixture
def spec():
    return {
        "version": 1,
        "study": "fake",
        "seeds": [681],
        "models": {
            "fixture": {
                "runtime": "fake 1",
                "sha256": "a" * 64,
                "template": "test",
                "settings": "none",
                "max_tokens": 20,
                "context": 512,
            }
        },
        "briefs": [
            {
                "id": "a",
                "brief": "Give directions.",
                "facts": ["The gate is shut."],
                "audience": "visitor",
                "purpose": "Explain how to enter.",
                "origin": "test",
                "profile": "general",
                "group": "g",
                "split": "development",
                "genre": "note",
                "protected": ["Closed"],
                "questions": [{"question": "Which entrance?", "answer": "North."}],
            }
        ],
    }


def answer(key, text):
    return {
        "request": key,
        "model_sha256": "a" * 64,
        "attempts": [
            {
                "status": "stop",
                "text": text,
                "seconds": 1.0,
                "input_tokens": 44,
                "output_tokens": 6,
            }
        ],
    }


def test_real_workflow_replay_without_model(tmp_path, spec, monkeypatch):
    root = tmp_path / "pilot"
    study.freeze(root, spec, ROOT, ROOT)
    jobs = study.read(root / "draft-requests.json")
    [key] = jobs
    assert "Which entrance?" not in jobs[key]["prompt"]
    assert "North." not in jobs[key]["prompt"]
    with pytest.raises(FileNotFoundError):
        study.prepare(root, tmp_path)
    assert not (root / "drafts.json").exists()
    study.write(
        tmp_path / (key + ".json"), answer(key, "Sign: “Closed”. Use underscores.")
    )
    study.prepare(root, tmp_path)
    frozen = study.unlock(root, "drafts")
    [row] = frozen["rows"]
    assert row["requests"]["C"] == row["requests"]["B"] != row["requests"]["P"]
    jobs = study.read(root / "edit-requests.json")
    assert len(jobs) == 2
    for key, job in jobs.items():
        note = "Optional review notes" in job["prompt"]
        study.write(
            tmp_path / (key + ".json"),
            answer(key, "Leave." if note else "Sign: “Closed”."),
        )
    study.finish(root, tmp_path)
    result = study.unlock(root, "edits")
    assert result["checks"][row["requests"]["C"]]["protected_changes"]
    [packet, *_] = study.read(root / "ranking.json")
    ratings = [
        {
            "packet": packet["hash"],
            "reader": "first",
            "type": "agent",
            "exposure": "blind",
            "reason": "Test ranking",
            "seconds": None,
            "ranking": [[k] for k in packet["versions"]],
        }
    ]

    def offline(*_args, **_kwargs):
        raise AssertionError("score should only need files")

    monkeypatch.setattr(scans.subprocess, "run", offline)
    report = study.report(root, ratings)
    assert report == study.report(root, ratings)
    assert report["overall"]["C-B"]["ties"] == 1
    assert report["overall"]["C-B"]["missing"] == 1
    assert report["safety"]["fixture"]["C"]["protected_missing"]
    assert report["costs"]["fixture"]["unique_edits"]["requests"] == 2
    with pytest.raises(FileExistsError):
        study.write(root / "drafts.json", {})
    for name in (
        "manifest",
        "drafts",
        "edits",
        "ranking",
        "private",
        "edit-requests",
        "draft-requests",
    ):
        path = root / (name + ".json")
        original = path.read_bytes()
        data = study.read(path)
        if isinstance(data, list):
            data.pop()
        elif "data" in data:
            data["data"]["edited"] = True
        else:
            data.clear()
        path.write_text(json.dumps(data))
        with pytest.raises(ValueError, match="changed"):
            study.report(root, ratings)
        path.write_bytes(original)


@pytest.mark.parametrize(
    "bad", ["group", "seed", "id", "blank", "profile", "origin", "duplicate"]
)
def test_frozen_design_rejects_overlaps_and_missing_identity(spec, bad):
    b = spec["briefs"][0]
    if bad in ("group", "id", "duplicate"):
        second = copy.deepcopy(b)
        if bad == "group":
            second.update(id="b", split="confirmation")
        if bad == "duplicate":
            second.update(id="b", group="other")
        spec["briefs"].append(second)
    elif bad == "seed":
        spec["seeds"].append(681)
    elif bad == "blank":
        spec["models"]["fixture"]["sha256"] = ""
    else:
        b[bad] = ""
    with pytest.raises(
        ValueError, match=r"duplicate|overlap|provenance|policy|incomplete"
    ):
        study.cases(spec)


@pytest.mark.parametrize(
    "status", ["malformed", "transport", "refusal", "length", "empty"]
)
def test_failure_never_becomes_text(spec, tmp_path, status):
    [(key, job)] = study.drafts(spec).items()
    a = answer(key, "Half a response")
    a["attempts"][0]["status"] = status
    study.write(tmp_path / (key + ".json"), a)
    attempt, text = study.response(job, tmp_path)
    assert attempt == a
    assert text is None


def test_transport_only_retry_and_binding(spec, tmp_path):
    [(key, job)] = study.drafts(spec).items()
    a = answer(key, "Hello")
    path = tmp_path / (key + ".json")
    a["attempts"].insert(0, {**a["attempts"][0], "status": "transport", "text": ""})
    study.write(path, a)
    assert study.response(job, tmp_path) == (a, "Hello")
    for changes in (
        {"model_sha256": "wrong"},
        {"request": "wrong"},
        {"attempts": a["attempts"] * 2},
        {"attempts": a["attempts"][::-1]},
        {"attempts": [{**a["attempts"][1], "output_tokens": 100}]},
    ):
        path.write_text(json.dumps({**a, **changes}))
        with pytest.raises(ValueError, match=r"mismatch|retry|token"):
            study.response(job, tmp_path)


def test_advisory_status_unsafe_notes_and_grouping():
    frozen = {"root": str(ROOT)}
    phrase = "Let\u2019s dive into the project."
    text = (
        "“Use underscores.”\n\n"
        + phrase
        + "\n\n[groundbreaking](url)\n\nUse underscores."
    )
    run = scans.scan(frozen, "general", text)
    notes, rows = study.render(run, text, ["underscores"])
    assert run["exit"] == 1
    assert "underscores" not in notes
    assert "groundbreaking" not in notes
    assert len(notes.encode()) <= 200
    assert {k for r in rows for k in r["hashes"]} == set(run["hashes"])
    [group] = [r for r in rows if "note" in r]
    assert set(group["rules"]) == {"G009", "V002"}
    assert text[slice(*group["span"])] == "Let\u2019s dive into"
    for source in ("Use `underscores`.", "The cat sat down."):
        assert study.render(scans.scan(frozen, "general", source), source, []) == (
            "",
            [],
        )
    info = scans.scan(frozen, "general", "We may possibly leave.")
    assert info["exit"] == 0
    assert info["hashes"]
    assert info["spans"] == 1
    assert info["counts"]["severity"] == {"info": 1}


def test_note_free_and_changed_prompts(spec):
    [case] = study.cases(spec)
    model = spec["models"]["fixture"]
    job = study.request(case, model, "draft")
    assert job == study.request(case, model, "draft", "")
    assert job != study.request(case, model, "draft", "Consider this")
    assert "Optional review notes" not in job["prompt"]


def test_audit_and_policy_binding(monkeypatch, tmp_path):
    with pytest.raises(ValueError, match="missing build"):
        scans.build(tmp_path, ["default"])
    files = [tmp_path / "a.md", tmp_path / "b.mdx"]
    for path in files:
        path.write_text("We may possibly leave.")
    monkeypatch.setattr(scans, "POLICIES", {"general": ["--profile", "general"]})
    result = scans.audit(ROOT, files)
    x, y = result["records"]["general"]
    assert x["seed"] != y["seed"]
    assert x["args"][-2:] == y["args"][-2:][::-1]
    assert x["spans"] == 2
    frozen = result["build"]
    frozen["policies"]["general"] = "altered"
    with pytest.raises(ValueError, match="drift"):
        scans.verify_build(frozen)


@pytest.mark.parametrize("exit_code", [2, 3])
def test_failed_scan_is_not_clean(monkeypatch, exit_code):
    monkeypatch.setattr(
        scans.subprocess,
        "run",
        lambda *_a, **_k: SimpleNamespace(returncode=exit_code, stderr=b"bad"),
    )
    with pytest.raises(ValueError, match="scan failed"):
        scans.scan({"root": str(ROOT)}, "default", "word")
    with pytest.raises(ValueError, match="inconsistent"):
        scans.summarize({"exit": 1, "stdout": ""}, ["draft.md"])
    with pytest.raises(json.JSONDecodeError):
        scans.summarize({"exit": 0, "stdout": "not JSON"}, ["draft.md"])


def test_presentation_study_rejects_confounding_changes(tmp_path, spec):
    spec.update(feedback="compare")
    spec["briefs"][0].update(questions=[])
    with pytest.raises(ValueError, match="one scanner"):
        study.freeze(tmp_path / "pilot", spec, ROOT, tmp_path)
    spec["briefs"][0].update(split="confirmation")
    with pytest.raises(ValueError, match="development"):
        study.cases(spec)
    spec.update(feedback="questions")
    with pytest.raises(ValueError, match="invalid questions"):
        study.cases(spec)
    spec.update(feedback="unknown")
    with pytest.raises(ValueError, match="unknown feedback"):
        study.cases(spec)


def test_presentation_comparison_has_one_scan_and_rescans_each_distinct_edit(
    tmp_path, spec, monkeypatch
):
    root = tmp_path / "formats"
    spec.update(feedback="compare")
    source = "In order to see the sign, read the label “Closed”."
    spec["briefs"][0].update(
        draft=source,
        profile="technical-docs",
        facts=["The gate is shut.", "Use the north entrance."],
        omit="Use the north entrance.",
        questions=[],
        protected=["“Closed”"],
    )
    scanned = []
    original_scan = study.scan

    def capture(info, profile, text):
        scanned.append((info["root"], profile, text))
        return original_scan(info, profile, text)

    monkeypatch.setattr(study, "scan", capture)
    study.freeze(root, spec, ROOT, ROOT)
    study.prepare(root, tmp_path)
    [row] = study.unlock(root, "drafts")["rows"]
    assert scanned == [(str(ROOT), "technical-docs", source)]
    assert row["scans"]["C"] == row["scans"]["B"]
    jobs = study.read(root / "edit-requests.json")
    prompts = {k: jobs[v]["prompt"] for k, v in row["requests"].items()}
    separator = "\n\nOptional review notes:\n"
    assert (
        prompts["B"].split(separator)[0]
        == prompts["C"].split(separator)[0]
        == prompts["P"]
    )
    assert "Keep exactly" in prompts["P"]
    assert json.loads(prompts["B"].split(separator)[1])["rule_id"] == "V009"
    assert "fewer words" in prompts["C"]
    assert "confidence" not in prompts["C"]
    assert row["feedback"]["B"][0]["hashes"] == row["feedback"]["C"][0]["hashes"]
    assert (
        study._feedback("questions", row["scans"]["B"], source, [])[0]
        == prompts["C"].split(separator)[1]
    )
    assert (
        study._feedback("raw", row["scans"]["C"], source, [])[0]
        == prompts["B"].split(separator)[1]
    )
    driver = import_module("quality.reviews.2026-12-15-editor.study")
    driver.probes(root)
    [(probe_key, probe)] = study.read(root / "probe-requests.json").items()
    assert probe["prompt"] == prompts["C"].replace("\n- Use the north entrance.", "")
    study.write(tmp_path / (probe_key + ".json"), answer(probe_key, source))
    for method, key in row["requests"].items():
        text = {"C": "Open.", "B": source, "P": "Read the sign “Closed”."}[method]
        study.write(tmp_path / (key + ".json"), answer(key, text))
    study.finish(root, tmp_path)
    assert len(scanned) == 3
    assert all(r == str(ROOT) and p == "technical-docs" for r, p, _ in scanned)
    checks = study.unlock(root, "edits")["checks"]
    assert checks[row["requests"]["C"]]["protected_changes"] == ["“Closed”"]
    assert checks[row["requests"]["B"]]["scans"] == row["scans"]
    assert study.read(root / "comprehension.json") == []

    driver.collect(root, tmp_path)
    assert (
        study.unlock(root, "probe-edits")["answers"][probe_key]["request"] == probe_key
    )
    with pytest.raises(FileExistsError):
        driver.collect(root, tmp_path)


def test_editor_study_keeps_generated_and_authored_sources_separate():
    driver = import_module("quality.reviews.2026-12-15-editor.study")
    specs = driver.design()
    main = study.cases(specs["generated"])
    extra = study.cases(specs["authored"])
    assert len({c["group"] for c in main}) == 36
    assert len(study.drafts(specs["generated"])) == len(main) == 72
    assert not study.drafts(specs["authored"])
    assert len(extra) == 20
    assert sum("omit" in c for c in extra) == 8
    for c in extra:
        if "omit" in c:
            assert c["facts"].count(c["omit"]) == 1
        assert all(literal in c["draft"] for literal in c["protected"])
    assert {c["group"] for c in main}.isdisjoint(c["group"] for c in extra)
