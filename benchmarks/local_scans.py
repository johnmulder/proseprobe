"""Replay a chosen source checkout in isolation, with its actual CLI policies."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
import time
from collections import Counter
from collections.abc import Collection
from pathlib import Path
from typing import Any

from benchmarks.evaluation_identity import diagnostic_sha256, runtime_identity

Record = dict[str, Any]

POLICIES = {
    "default": [],
    "info": ["--severity", "info"],
    **{
        name: ["--profile", name]
        for name in ("academic", "business", "general", "journalism", "technical-docs")
    },
}
OPTIONS = ["--format", "jsonl", "-", "--filename", "draft.md"]
# No editable install, inherited PYTHONPATH, project config, or stale bytecode.
_ENTRY = """
import pathlib, sys, proseprobe
if pathlib.Path(proseprobe.__file__).resolve() != pathlib.Path(sys.argv.pop(1)):
    raise SystemExit("wrong ProseProbe import")
from proseprobe.cli import main
sys.exit(main())
"""


def _cli(
    root: Path, args: list[str], cwd: Path, source: str = "", seed: int = 681
) -> Record:
    module = root / "src/proseprobe/__init__.py"
    if not module.is_file():
        raise ValueError(f"missing build: {module}")
    cmd = [
        sys.executable,
        "-P",
        "-S",
        "-B",
        "-X",
        "pycache_prefix=" + str(cwd / "empty"),
        "-c",
        _ENTRY,
        str(module),
        *args,
    ]
    start = time.perf_counter()
    result = subprocess.run(
        cmd,
        input=source.encode(),
        capture_output=True,
        cwd=cwd,
        env={
            "PYTHONPATH": str(root / "src"),
            "PYTHONHASHSEED": str(seed),
            "PYTHONUTF8": "1",
        },
        timeout=60,
    )
    if result.returncode not in (0, 1):
        raise ValueError(f"scan failed ({result.returncode}): {result.stderr.decode()}")
    return {
        "args": args,
        "exit": result.returncode,
        "stdout": result.stdout.decode(),
        "stderr": result.stderr.decode(),
        "seconds": time.perf_counter() - start,
    }


def _settings(root: Path, cwd: Path, policy: str) -> str:
    result = _cli(root, ["check", *POLICIES[policy], "--show-config", *OPTIONS], cwd)
    if result["exit"] or "Config file: default" not in result["stdout"]:
        raise ValueError("unexpected effective policy")
    return str(result["stdout"])


def build(path: Path, policies: Collection[str]) -> Record:
    root = path.resolve()
    with tempfile.TemporaryDirectory() as work:
        cwd = Path(work)
        rules = _cli(root, ["rules", "--format", "json"], cwd)
        configs = {p: _settings(root, cwd, p) for p in sorted(policies)}
    identity = runtime_identity(root / "src/proseprobe", root / "benchmarks")
    return {
        "root": str(root),
        "identity": identity,
        "rules": json.loads(rules["stdout"]),
        "policies": configs,
        "baseline": None,
        "executable": sys.executable,
        "python": sys.version,
        "import": str(root / "src/proseprobe/__init__.py"),
    }


def verify_build(frozen: Record) -> None:
    current = build(Path(frozen["root"]), frozen["policies"])
    # Git status can change without changing the evaluated bytes.
    expected = frozen["identity"]["source_sha256"]
    if (
        not expected
        or current["identity"]["source_sha256"] != expected
        or any(current[k] != v for k, v in frozen.items() if k != "identity")
    ):
        raise ValueError("build or policy drift")


def summarize(run: Record, paths: Collection[str]) -> Record:
    findings = [json.loads(line) for line in run["stdout"].splitlines()]
    if any(
        not isinstance(f, dict)
        or not {
            "path",
            "schema_version",
            "rule_id",
            "severity",
            "confidence",
            "message",
            "suggestion",
            "line",
            "column",
            "end_line",
            "end_column",
        }
        <= f.keys()
        or f["path"] not in paths
        or f["schema_version"] != 1
        or not f["message"]
        or any(type(f[k]) is not int or f[k] < 1 for k in ("line", "column"))
        or any(
            f[k] is not None and (type(f[k]) is not int or f[k] < 1)
            for k in ("end_line", "end_column")
        )
        or (f["end_line"] is not None and f["end_line"] < f["line"])
        or f["severity"] not in ("info", "warning", "error")
        or f["confidence"] not in ("high", "medium", "low")
        or not f["rule_id"]
        for f in findings
    ):
        raise ValueError("invalid diagnostic")
    if run["exit"] != int(any(f["severity"] != "info" for f in findings)):
        raise ValueError("inconsistent scanner exit")
    spans = {
        (f["path"], f["line"], f["column"], f["end_line"], f["end_column"])
        for f in findings
    }
    counts = {
        k: dict(Counter(f[k] for f in findings))
        for k in ("rule_id", "severity", "confidence")
    }
    return {
        **run,
        "hashes": [diagnostic_sha256(f) for f in findings],
        "counts": counts,
        "spans": len(spans),
    }


def scan(frozen: Record, policy: str, source: str) -> Record:
    with tempfile.TemporaryDirectory() as work:
        run = _cli(
            Path(frozen["root"]),
            ["check", *POLICIES[policy], *OPTIONS],
            Path(work),
            source,
        )
    return {
        **summarize(run, ["draft.md"]),
        "policy": policy,
        "source_sha256": hashlib.sha256(source.encode()).hexdigest(),
    }


def audit(root: Path, paths: list[Path]) -> Record:
    """Seven policies, two input orders and hash seeds, exact per-path agreement."""
    frozen = build(root, POLICIES)
    records = {}
    with tempfile.TemporaryDirectory() as work:
        cwd = Path(work)
        sources = {}
        for path in paths:
            if path.name in sources:
                raise ValueError("duplicate source filename")
            data = path.read_bytes()
            sources[path.name] = hashlib.sha256(data).hexdigest()
            (cwd / path.name).write_bytes(data)
        for policy, flags in POLICIES.items():
            trials = []
            for names, seed in [(list(sources), 681), (list(reversed(sources)), 79)]:
                run = _cli(
                    root.resolve(),
                    ["check", *flags, "--format", "jsonl", *names],
                    cwd,
                    seed=seed,
                )
                trials.append({**summarize(run, names), "seed": seed})
            if _per_path(trials[0]) != _per_path(trials[1]):
                raise ValueError(f"unstable replay: {policy}")
            records[policy] = trials
    verify_build(frozen)
    return {"build": frozen, "sources": sources, "records": records}


def _per_path(run: Record) -> Record:
    groups: Record = {}
    for line in run["stdout"].splitlines():
        f = json.loads(line)
        groups.setdefault(f["path"], []).append(f)
    return groups
