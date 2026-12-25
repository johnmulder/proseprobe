"""Exercise the frozen development design and the independent factual review."""

import hashlib
import io
import json
import re
from collections import Counter
from copy import deepcopy
from importlib import import_module
from pathlib import Path

import pytest
from benchmarks.local_editing import EDIT, cases, digest, drafts, read
from benchmarks.local_readings import blind

from proseprobe.cli import main
from proseprobe.profiles import PROFILES

REVIEW = Path(__file__).parents[1] / "quality/reviews/2026-12-15-decision"
GENRES = {
    "correspondence": "general",
    "essay": "general",
    "notice": "journalism",
    "technical": "technical-docs",
    "workplace": "business",
    "research": "academic",
}


def test_frozen_inputs_preserve_the_development_split_and_comparison():
    freeze = read(REVIEW / "freeze.json")
    protocol = (REVIEW / "protocol.md").read_bytes()
    assert hashlib.sha256(protocol).hexdigest() == freeze["protocol_sha256"]
    assert freeze["identities"]["B"] != freeze["identities"]["C"]
    assert freeze["baseline"] is None
    assert {p: v["selection"] for p, v in freeze["policies"].items()} == {
        p: sorted(policy.rules) for p, policy in PROFILES.items()
    }
    groups = set()
    ids = set()
    for name, count in (("development", 4), ("challenges", 1)):
        spec = read(REVIEW / f"{name}.json")
        expected = freeze["inputs"][spec["study"]]
        assert digest(spec) == expected["spec"]
        assert digest(drafts(spec)) == expected["draft_requests"]
        assert spec["feedback"] == freeze["renderer"]["feedback"] == "raw"
        assert spec["seeds"] == [freeze["seed"]] == [681]
        assert {m: digest(v) for m, v in spec["models"].items()} == freeze["models"]
        assert len(cases(spec)) == count * len(GENRES) * 2
        assert Counter(b["genre"] for b in spec["briefs"]) == dict.fromkeys(
            GENRES, count
        )
        for brief in spec["briefs"]:
            assert brief["split"] == "development"
            assert ("draft" in brief) == (name == "challenges")
            assert brief["profile"] == GENRES[brief["genre"]]
            assert brief["group"] not in groups
            assert brief["id"] not in ids
            groups.add(brief["group"])
            ids.add(brief["id"])


def test_length_mix_and_blind_comprehension_assignments_by_genre():
    spec = read(REVIEW / "development.json")
    budgets = Counter(
        (b["genre"], bounds)
        for b in spec["briefs"]
        for bounds in re.findall(r"(\d+)[-\u2013](\d+) word", b["brief"])
    )
    assert budgets == {
        (genre, bounds): 2
        for genre in GENRES
        for bounds in (("50", "85"), ("150", "180"))
    }
    rows = [{**c, "outputs": {m: f"Text {m}" for m in "DPBC"}} for c in cases(spec)]
    data = blind(rows, spec["seeds"][0])
    selected = [c for c in rows if c["id"] in data["comprehension_cases"]]
    assert len({c["brief_id"] for c in selected}) == len(spec["briefs"])
    assert Counter((c["genre"], c["model"]) for c in selected) == {
        (genre, model): 2 for genre in GENRES for model in spec["models"]
    }


@pytest.fixture
def dispute():
    outputs = {"D": "Draft", "P": "Shared", "B": "Baseline", "C": "Shared"}
    rows = [
        {"id": "one", "model": "test", "outputs": outputs},
        {"id": "two", "model": "test", "outputs": {**outputs, "P": None}},
    ]
    safety = {
        m: {
            "completed": 1 if m == "P" else 2,
            "failed": ["two"] if m == "P" else [],
            "material_errors": ["two"] if m == "D" else [],
            "protected_missing": ["one"] if m == "B" else [],
            "unresolved": ["one"],
            "error_rate": None,
        }
        for m in outputs
    }
    rulings = [
        {"id": "one", "method": m, "sha256": digest(outputs[m]), "verdict": verdict}
        for m, verdict in (
            ("D", "ok"),
            ("P", "error"),
            ("B", "unresolved"),
            ("C", "error"),
        )
    ]
    review = import_module("quality.reviews.2026-12-15-decision.report")
    return review, rows, {"test": safety}, rulings


def test_rulings_preserve_disagreements_and_count_only_completed_outputs(dispute):
    review, rows, safety, rulings = dispute
    original = deepcopy(safety)
    resolved = review.adjudicate(rows, safety, rulings)
    final = resolved["test"]
    assert safety == original
    assert final["D"]["material_errors"] == ["two"]
    assert final["D"]["error_rate"] == final["C"]["error_rate"] == 0.5
    assert final["P"]["failed"] == ["two"]
    assert final["P"]["error_rate"] == 1
    assert final["B"] == original["test"]["B"]
    changes = review.transitions(resolved)["test"]
    assert changes["C-D"] == {"new": ["one"], "repaired": ["two"], "unknown": []}
    assert changes["P-D"] == {"new": ["one"], "repaired": [], "unknown": ["two"]}
    assert changes["C-B"] == {"new": [], "repaired": [], "unknown": ["one"]}


@pytest.mark.parametrize("bad", ["missing", "duplicate", "wrong_text", "conflict"])
def test_reject_invalid_rulings(dispute, bad):
    review, rows, safety, rulings = dispute
    if bad == "missing":
        rulings.pop()
    elif bad == "duplicate":
        rulings.append(rulings[-1])
    elif bad == "wrong_text":
        rulings[-1]["sha256"] = digest("Different text")
    else:
        rulings[-1]["verdict"] = "ok"
    with pytest.raises(ValueError, match="ruling"):
        review.adjudicate(rows, safety, rulings)


def test_local_editing_guide_preserves_the_evaluated_instruction():
    guide = (REVIEW.parents[2] / "docs/agent-integration.md").read_text()
    section = guide.split("### A single pass with a local model\n", 1)[1].split(
        "\n### ", 1
    )[0]
    instruction = " ".join(
        line[2:] for line in section.splitlines() if line.startswith("> ")
    )
    assert instruction == EDIT == read(REVIEW / "freeze.json")["edit"]


@pytest.mark.parametrize(
    ("brief_id", "rule_id", "span"),
    [
        ("X1", "V001", (1, 13, None, 23)),
        ("X2", "G002", None),
        ("X3", "G009", (1, 1, None, 16)),
        ("X3", "V002", (1, 1, None, 16)),
        ("X4", "V009", (1, 27, None, 46)),
        ("X5", "G003", None),
        ("X6", "S002", (1, 55, 2, 9)),
    ],
)
def test_profiled_cli_on_public_challenges(
    tmp_path, monkeypatch, capsys, brief_id, rule_id, span
):
    briefs = read(REVIEW / "challenges.json")["briefs"]
    brief = next(b for b in briefs if b["id"] == brief_id)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr("sys.stdin", io.StringIO(brief["draft"]))
    status = main(
        [
            "check",
            "--profile",
            brief["profile"],
            "--format",
            "jsonl",
            "-",
            "--filename",
            "draft.md",
        ]
    )
    result = capsys.readouterr()
    assert status in (0, 1)
    assert not result.err
    records = [json.loads(line) for line in result.out.splitlines()]
    matches = [r for r in records if r["rule_id"] == rule_id]
    if span is None:
        assert not matches
        return
    [match] = matches
    assert tuple(match[k] for k in ("line", "column", "end_line", "end_column")) == span
    assert match["suggestion"] is None
