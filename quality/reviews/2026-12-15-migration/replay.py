"""Check an installed wheel against the local step 9 evidence without inference."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from benchmarks.evaluation_identity import runtime_identity
from benchmarks.local_editing import (
    Record,
    _feedback,
    _inputs,
    digest,
    read,
    request,
    require,
    response,
    unlock,
)
from benchmarks.local_scans import OPTIONS, POLICIES, summarize

DECISION = Path(__file__).resolve().parents[1] / "2026-12-15-decision"


def replay(evidence: Path, venv: Path, work: Path) -> Record:
    """Use the wheel's console script and interpreter in an empty directory."""
    freeze = read(DECISION / "freeze.json")
    results = read(DECISION / "results.json")
    binary = venv.resolve() / "bin"

    def run(args: list[str], source: str = "") -> Record:
        result = subprocess.run(  # noqa: S603 - isolated local Python and CLI
            [binary / "python", "-I", "-B", *args],
            input=source.encode(),
            cwd=work,
            env={"HOME": str(work), "LC_ALL": "C.UTF-8"},
            capture_output=True,
            timeout=60,
        )
        require(result.returncode in (0, 1) and not result.stderr, "CLI failed")
        return {
            "exit": result.returncode,
            "stdout": result.stdout.decode(),
            "stderr": result.stderr.decode(),
        }

    imported = run(["-c", "import proseprobe; print(proseprobe.__file__)"])
    package = Path(imported["stdout"].strip()).resolve().parent
    require(package.is_relative_to(venv.resolve()), "unexpected package location")
    identity = runtime_identity(package)["source_sha256"]
    require(identity == freeze["identities"]["C"], "package or evaluator drift")
    cli = str(binary / "proseprobe")
    rules = run([cli, "rules", "--format", "json"])
    require(rules["exit"] == 0, "cannot read rule inventory")
    catalog = json.loads(rules["stdout"])
    configs = {}
    for name, policy in freeze["policies"].items():
        config = run([cli, "check", *POLICIES[name], "--show-config", *OPTIONS])
        selected = sorted(r["id"] for r in catalog["rules"] if name in r["profiles"])
        require(
            config["exit"] == 0
            and digest(config["stdout"]) == policy["effective"]
            and selected == policy["selection"],
            f"profile changed: {name}",
        )
        configs[name] = config["stdout"]

    def scan(text: str, expected: Record, profile: str, label: str) -> Record:
        args = ["check", *POLICIES[profile], *OPTIONS]
        output = run([cli, *args], text)
        actual = {
            **summarize({"args": args, **output}, ["draft.md"]),
            "source_sha256": hashlib.sha256(text.encode()).hexdigest(),
            "policy": profile,
        }
        require(
            actual == {k: v for k, v in expected.items() if k != "seconds"},
            f"scan changed: {label}",
        )
        return actual

    receipt = {
        "implementation": identity,
        "catalog": digest(catalog),
        "policies": digest(configs),
    }
    for name in ("pilot", "challenges"):
        root = evidence / name
        frozen, stage, jobs = _inputs(root)
        edits = unlock(root, "edits")
        spec = frozen["spec"]
        require(
            digest(frozen) == freeze["inputs"][spec["study"]]["manifest"]
            and stage["jobs"] == results[name]["edit_requests"]
            and edits["drafts"] == digest(stage)
            and digest(edits) == results[name]["evidence"],
            f"wrong evidence: {name}",
        )
        for build in frozen["builds"].values():
            require(
                build["rules"] == catalog
                and build["policies"] == configs
                and build["baseline"] == freeze["baseline"] is None,
                "rule or policy drift",
            )
        answers = evidence / "answers"
        checked = set()
        for row, case in zip(stage["rows"], edits["cases"], strict=True):
            label = case["id"]
            require(label == row["case"]["id"], "case mismatch")
            model = spec["models"][case["model"]]
            text = row["original"]
            if "draft" in case:
                require(text == case["draft"], f"authored draft changed: {label}")
            else:
                require(
                    response(request(case, model), answers)
                    == (row["generation"], text),
                    f"draft response changed: {label}",
                )
            require(text == case["outputs"]["D"], f"draft changed: {label}")
            draft_scan = scan(text, row["scans"]["C"], case["profile"], label)
            for method, key in row["requests"].items():
                notes = ""
                if method != "P":
                    # The original scanner is a historical control. Only C is shipping.
                    report = draft_scan if method == "C" else row["scans"]["B"]
                    notes, history = _feedback(
                        spec["feedback"], report, text, case["protected"]
                    )
                    require(
                        history == row["feedback"][method],
                        f"selection changed: {label}",
                    )
                job = request(case, model, text, notes)
                require(
                    job == jobs[key] and digest(job) == key, f"request changed: {label}"
                )
                saved, output = response(job, answers)
                require(
                    saved == edits["responses"][key]
                    and output == case["outputs"][method],
                    f"edit changed: {label}",
                )
                if output is not None and key not in checked:
                    scan(
                        output, edits["checks"][key]["scans"]["C"], case["profile"], key
                    )
                    checked.add(key)
        require(checked == edits["checks"].keys(), "incomplete scan replay")
        receipt[name] = {
            "drafts": len(stage["rows"]),
            "requests": len(jobs),
            "completed": len(checked),
            "requests_sha256": stage["jobs"],
            "evidence_sha256": digest(edits),
        }
    return receipt


def main() -> None:
    """Print a text-free receipt only after all comparisons pass."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("venv", type=Path)
    args = parser.parse_args()
    with TemporaryDirectory() as work:
        receipt = replay(args.evidence, args.venv, Path(work))
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
