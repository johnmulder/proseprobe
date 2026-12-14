"""Tests for CLI commands."""

from __future__ import annotations

import io
import json
import os
import subprocess
import sys
from contextlib import redirect_stderr, redirect_stdout
from dataclasses import asdict, dataclass
from pathlib import Path
from unittest.mock import patch

import pytest

from proseprobe import __version__
from proseprobe.cli import _changed_files, main
from proseprobe.config import Config, load_config
from proseprobe.core.linter import Linter


@dataclass
class Result:
    """Captures CLI invocation result."""

    exit_code: int
    stdout: str
    stderr: str


def run_cli(*args: str, stdin: str | None = None) -> Result:
    """Run the CLI with the given arguments, input, and captured output."""
    out = io.StringIO()
    err = io.StringIO()
    input_stream = sys.stdin if stdin is None else io.StringIO(stdin)
    try:
        with (
            patch.object(sys, "stdin", input_stream),
            redirect_stdout(out),
            redirect_stderr(err),
        ):
            exit_code = main(list(args))
    except SystemExit as exc:
        exit_code = exc.code if isinstance(exc.code, int) else 1
    return Result(exit_code=exit_code, stdout=out.getvalue(), stderr=err.getvalue())


@pytest.mark.parametrize(
    ("config_text", "overrides"),
    [
        ("", {}),
        *[
            ("", {"profile": name})
            for name in (
                "academic",
                "business",
                "general",
                "journalism",
                "technical-docs",
            )
        ],
        ("", {"severity": "info"}),
        ("", {"severity": "error"}),
        ("", {"min_confidence": "high"}),
        ("", {"hide_low": True}),
        ("", {"hide_low": True, "min_confidence": "low"}),
        ("", {"select": "V001,V015", "severity": "info"}),
        ("", {"select": "V", "ignore": "V001"}),
        ('ignore = ["V"]\n', {"select": "V001"}),
        ('profile = "business"\n', {"profile": "general"}),
        ('[severity]\nV001 = "error"\n', {"severity": "error"}),
        ('[[per-file-ignores]]\npattern = "doc.md"\nignore = ["V001"]\n', {}),
    ],
)
def test_explicit_policy_matches_cli_complete_issue_records(
    tmp_path: Path, config_text: str, overrides: dict[str, str | bool]
) -> None:
    from proseprobe.core.policy import filter_by_confidence, prepare_scan

    config_path = tmp_path / "config.toml"
    config_path.write_text(config_text)
    markdown = tmp_path / "doc.md"
    markdown.write_text(
        "# TITLE\n\nDelve into a notable topic.\n\nRelease 4 is the fastest parser.\n"
        "\nThis is the fastest parser.\n"
        "\n<!-- proseprobe-ignore-next-line V001 -->\ndelve\n"
    )
    python = tmp_path / "doc.py"
    python.write_text(
        '"""Delve into a notable topic."""\n# proseprobe: ignore=V001\n# delve\n'
    )
    args = [
        "check",
        str(markdown),
        str(python),
        "--config",
        str(config_path),
        "--format",
        "json",
    ]
    for name, value in overrides.items():
        args.append(f"--{name.replace('_', '-')}")
        if value is not True:
            args.append(str(value))

    cli = run_cli(*args)
    config, linter, _rules = prepare_scan(load_config(config_path), **overrides)
    raw = linter.check([markdown, python])
    actual = filter_by_confidence(raw.issues_by_file, config.min_confidence)
    expected_files = []
    for path, issues in sorted(actual.items()):
        records = []
        for issue in issues:
            record = asdict(issue)
            record["severity"] = issue.severity.value
            record["confidence"] = issue.confidence.value
            records.append(record)
        expected_files.append({"path": str(path), "issues": records})

    assert cli.stderr == ""
    assert json.loads(cli.stdout)["files"] == expected_files
    assert json.loads(cli.stdout)["summary"]["files_checked"] == raw.files_checked == 2
    assert cli.exit_code == int(
        any(
            issue.severity.value in {"warning", "error"}
            for issues in actual.values()
            for issue in issues
        )
    )


class TestCheckCommand:
    """Tests for the check command."""

    def test_check_single_file(self, tmp_path: Path) -> None:
        """Test checking a single file."""
        test_file = tmp_path / "test.md"
        test_file.write_text("This is clean content.")

        result = run_cli("check", str(test_file))

        assert result.exit_code == 0
        assert "No issues found" in result.stdout

    def test_relative_directory_scan_preserves_gitignore_and_paths(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
        docs = tmp_path / "docs"
        docs.mkdir()
        (tmp_path / ".gitignore").write_text("/docs/ignored.md\n")
        (docs / "ignored.md").write_text("delve\n")
        (docs / "kept.md").write_text("delve\n")
        monkeypatch.chdir(tmp_path)

        result = run_cli("check", "docs", "--select", "V001", "--format", "json")

        assert result.exit_code == 1
        data = json.loads(result.stdout)
        assert data["summary"]["files_checked"] == 1
        assert [entry["path"] for entry in data["files"]] == ["docs/kept.md"]

    @pytest.mark.parametrize("output_format", ["jsonl", "sarif"])
    def test_unicode_python_docstring_reports_character_coordinates(
        self, output_format: str
    ) -> None:
        source = 'def résumé(): """delve"""\n'
        result = run_cli(
            "check",
            "-",
            "--filename",
            "case.py",
            "--select",
            "V001",
            "--format",
            output_format,
            stdin=source,
        )
        assert result.exit_code == 1
        data = json.loads(result.stdout)
        column = source.index("delve") + 1
        if output_format == "jsonl":
            assert data["rule_id"] == "V001"
            assert (data["line"], data["column"], data["end_column"]) == (
                1,
                column,
                column + len("delve"),
            )
        else:
            finding = data["runs"][0]["results"][0]
            assert finding["ruleId"] == "V001"
            assert finding["locations"][0]["physicalLocation"]["region"] == {
                "startLine": 1,
                "startColumn": column,
                "endLine": 1,
                "endColumn": column + len("delve"),
            }

    def test_unicode_docstring_obeys_inline_suppression(self) -> None:
        result = run_cli(
            "check",
            "-",
            "--filename",
            "case.py",
            "--select",
            "V001",
            "--format",
            "jsonl",
            stdin='def résumé(): """delve"""  # proseprobe: ignore=V001\n',
        )
        assert result.exit_code == 0
        assert result.stdout == ""

    def test_uppercase_python_file_and_stdin_share_documentation_policy(
        self, tmp_path: Path
    ) -> None:
        source = (
            '"""bespoke delve"""\n'
            'message = "bespoke delve"\n'
            "# delve  # proseprobe: ignore=V001\n"
        )
        file = tmp_path / "example.PY"
        file.write_text(source)
        options = ("--select", "C001,V001", "--format", "json")

        checked = run_cli("check", str(file), *options)
        streamed = run_cli(
            "check", "-", "--filename", str(file), *options, stdin=source
        )

        assert checked.exit_code == streamed.exit_code == 1
        assert checked.stderr == streamed.stderr == ""
        data = json.loads(checked.stdout)
        assert data == json.loads(streamed.stdout)
        assert data["files"][0]["path"] == str(file)
        issues = data["files"][0]["issues"]
        assert {issue["rule_id"] for issue in issues} == {"C001", "V001"}
        assert {issue["line"] for issue in issues} == {1}

    def test_placeholder_syntax_and_contracts_preserve_real_incomplete_code(
        self,
    ) -> None:
        source = (
            "from abc import abstractmethod\n"
            "example = \"raise NotImplementedError('unfinished')\"\n"
            "class Contract:\n    @abstractmethod\n"
            '    def declared(self):\n        raise NotImplementedError("unfinished")\n'
            '    def concrete(self):\n        raise NotImplementedError("unfinished")\n'
        )

        result = run_cli(
            "check",
            "-",
            "--filename",
            "example.py",
            "--select",
            "C004",
            "--severity",
            "info",
            "--format",
            "jsonl",
            stdin=source,
        )

        assert result.exit_code == 0
        assert result.stderr == ""
        record = json.loads(result.stdout)
        assert record["rule_id"] == "C004"
        assert record["path"] == "example.py"
        assert record["severity"] == "info"
        assert record["confidence"] == "medium"
        assert record["message"] == "Formulaic placeholder: template error"
        assert record["line"] == 8
        line = source.splitlines()[record["line"] - 1]
        assert line[record["column"] - 1 : record["end_column"] - 1] == (
            'raise NotImplementedError("unfinished")'
        )

    def test_placeholder_contract_distinguishes_intentional_rejection(self) -> None:
        source = (
            "from abc import abstractmethod\n"
            "class Reader:\n"
            "    def seek(self, offset):\n"
            '        raise NotImplementedError("Streaming readers cannot seek; use read_next()")\n'
            "    def pending(self):\n"
            '        raise NotImplementedError("Add logic here")\n'
            "    @abstractmethod\n"
            "    def declared(self):\n"
            '        raise NotImplementedError("Add logic here")\n'
        )

        result = run_cli(
            "check",
            "-",
            "--filename",
            "reader.py",
            "--select",
            "C004",
            "--severity",
            "info",
            "--format",
            "jsonl",
            stdin=source,
        )

        assert result.exit_code == 0
        assert result.stderr == ""
        records = [json.loads(line) for line in result.stdout.splitlines()]
        assert len(records) == 1
        [record] = records
        assert record["rule_id"] == "C004"
        assert record["path"] == "reader.py"
        assert record["severity"] == "info"
        assert record["confidence"] == "medium"
        assert record["message"] == "Formulaic placeholder: template error"
        assert (record["line"], record["column"], record["end_line"]) == (6, 9, None)
        line = source.splitlines()[record["line"] - 1]
        assert record["end_column"] == len(line) + 1
        assert line[record["column"] - 1 : record["end_column"] - 1] == (
            'raise NotImplementedError("Add logic here")'
        )

    @pytest.mark.parametrize(
        ("filename", "source"),
        [("case.md", "😀 delve\n"), ("case.py", '"""😀 delve"""\n')],
    )
    def test_sarif_astral_character_uses_code_point_columns(
        self, filename: str, source: str
    ) -> None:
        result = run_cli(
            "check",
            "-",
            "--filename",
            filename,
            "--select",
            "V001",
            "--format",
            "sarif",
            stdin=source,
        )

        assert result.exit_code == 1
        assert result.stderr == ""
        run = json.loads(result.stdout)["runs"][0]
        assert run["columnKind"] == "unicodeCodePoints"
        finding = run["results"][0]
        assert finding["ruleId"] == "V001"
        region = finding["locations"][0]["physicalLocation"]["region"]
        column = source.index("delve") + 1
        assert region == {
            "startLine": 1,
            "startColumn": column,
            "endLine": 1,
            "endColumn": column + len("delve"),
        }
        matched = source[region["startColumn"] - 1 : region["endColumn"] - 1]
        assert matched == "delve"

    def test_attributed_fence_masks_code_and_keeps_surrounding_prose(self) -> None:
        result = run_cli(
            "check",
            "-",
            "--filename",
            "case.md",
            "--select",
            "V001,M007",
            "--format",
            "json",
            stdin='```python title="example.py"\nx="delve"\n```\n\ndelve\n',
        )
        assert result.exit_code == 1
        issues = json.loads(result.stdout)["files"][0]["issues"]
        assert [(i["rule_id"], i["line"], i["column"]) for i in issues] == [
            ("V001", 5, 1)
        ]

    @pytest.mark.parametrize("output_format", ["jsonl", "sarif"])
    def test_wrapped_phrase_reports_both_source_endpoints(
        self, output_format: str
    ) -> None:
        result = run_cli(
            "check",
            "-",
            "--filename",
            "case.md",
            "--select",
            "V009",
            "--severity",
            "info",
            "--format",
            output_format,
            stdin="due to the\nfact that input changed.",
        )
        assert result.exit_code == 0
        data = json.loads(result.stdout)
        if output_format == "jsonl":
            assert (
                data["line"],
                data["column"],
                data["end_line"],
                data["end_column"],
            ) == (
                1,
                1,
                2,
                10,
            )
        else:
            finding = data["runs"][0]["results"][0]
            assert finding["locations"][0]["physicalLocation"]["region"] == {
                "startLine": 1,
                "startColumn": 1,
                "endLine": 2,
                "endColumn": 10,
            }

    def test_wrapped_phrase_suppression_targets_its_start_line(self) -> None:
        result = run_cli(
            "check",
            "-",
            "--filename",
            "case.md",
            "--select",
            "V009",
            "--severity",
            "info",
            "--format",
            "jsonl",
            stdin="<!-- proseprobe-ignore-next-line V009 -->\ndue to the\nfact that input changed.",
        )
        assert result.exit_code == 0
        assert result.stdout == ""

    def test_check_file_with_issues(self, tmp_path: Path) -> None:
        """Test checking a file with overused vocabulary."""
        test_file = tmp_path / "test.md"
        test_file.write_text("This article delves into the topic.")

        result = run_cli("check", str(test_file))

        assert result.exit_code == 1
        assert "V001" in result.stdout
        assert "delves" in result.stdout

    def test_check_output_includes_explicit_severity(self, tmp_path: Path) -> None:
        """Test default text output includes severity labels."""
        test_file = tmp_path / "test.md"
        test_file.write_text("This article delves into the topic.")

        result = run_cli("check", str(test_file))

        assert result.exit_code == 1
        assert "warning" in result.stdout.lower()

    def test_check_multiple_files(self, tmp_path: Path) -> None:
        """Test checking multiple files."""
        file1 = tmp_path / "file1.md"
        file2 = tmp_path / "file2.md"
        file1.write_text("Clean content here.")
        file2.write_text("More clean content.")

        result = run_cli("check", str(file1), str(file2))

        assert result.exit_code == 0

    def test_check_directory(self, tmp_path: Path) -> None:
        """Test checking a directory."""
        test_file = tmp_path / "doc.md"
        test_file.write_text("This is a test document.")

        result = run_cli("check", str(tmp_path))

        assert result.exit_code == 0

    def test_check_with_json_format(self, tmp_path: Path) -> None:
        """Test JSON output format."""
        test_file = tmp_path / "test.md"
        test_file.write_text("This delves into topics.")

        result = run_cli("check", str(test_file), "--format", "json")

        assert result.exit_code == 1
        assert len(result.stdout) > 0

    def test_check_with_sarif_format(self, tmp_path: Path) -> None:
        """Test SARIF output format."""
        test_file = tmp_path / "test.md"
        test_file.write_text("This delves into topics.")

        result = run_cli("check", str(test_file), "--format", "sarif")

        assert result.exit_code == 1
        assert len(result.stdout) > 0

    def test_check_with_select(self, tmp_path: Path) -> None:
        """Test selecting specific rules."""
        test_file = tmp_path / "test.md"
        test_file.write_text("This delves into topics. I hope this helps!")

        # Only select V001
        result = run_cli("check", str(test_file), "--select", "V001")

        assert result.exit_code == 1
        assert "V001" in result.stdout
        assert "V002" not in result.stdout

    def test_cli_select_overrides_config_ignore(self, tmp_path: Path) -> None:
        """CLI --select should re-enable a rule ignored by config."""
        config_file = tmp_path / ".proseprobe.toml"
        config_file.write_text('[tool.proseprobe]\nignore = ["V001"]\n')
        test_file = tmp_path / "doc.md"
        test_file.write_text("This delves into the topic.\n")

        result = run_cli(
            "check",
            "--config",
            str(config_file),
            "--select",
            "V001",
            str(test_file),
        )

        assert result.exit_code == 1
        assert "V001" in result.stdout

    def test_check_with_ignore(self, tmp_path: Path) -> None:
        """Test ignoring specific rules."""
        test_file = tmp_path / "test.md"
        test_file.write_text("This delves into topics.")

        result = run_cli("check", str(test_file), "--ignore", "V001")

        assert result.exit_code == 0

    def test_check_with_ignore_prefix(self, tmp_path: Path) -> None:
        """Test ignoring a category prefix."""
        test_file = tmp_path / "test.md"
        test_file.write_text("This delves into topics. I hope this helps!")

        result = run_cli("check", str(test_file), "--ignore", "V")

        assert result.exit_code == 0

    def test_check_with_severity_filter(self, tmp_path: Path) -> None:
        """Test severity filtering."""
        test_file = tmp_path / "test.md"
        test_file.write_text("As of my last update, this is accurate.")

        # V003 is INFO level by default
        result = run_cli("check", str(test_file), "--severity", "warning")
        assert "V003" not in result.stdout

        result = run_cli("check", str(test_file), "--severity", "info")
        assert "V003" in result.stdout

    def test_python_prose_uses_severity_and_confidence_filters(
        self, tmp_path: Path
    ) -> None:
        """Shared CLI filters apply to findings in Python documentation."""
        test_file = tmp_path / "documented.py"
        test_file.write_text(
            '"""As of my last update, this notable result is accurate."""'
        )

        filtered = run_cli(
            "check",
            str(test_file),
            "--select",
            "V001,V003",
            "--severity",
            "warning",
            "--min-confidence",
            "high",
        )
        included = run_cli(
            "check",
            str(test_file),
            "--select",
            "V001,V003",
            "--severity",
            "info",
            "--min-confidence",
            "low",
        )

        assert "V001" not in filtered.stdout
        assert "V003" not in filtered.stdout
        assert "V001" in included.stdout
        assert "V003" in included.stdout

    def test_check_nonexistent_file(self) -> None:
        """Test checking a nonexistent file."""
        result = run_cli("check", "/nonexistent/file.md")

        # File doesn't exist, but linter may just skip it
        # Check that command runs without crashing
        assert result.exit_code in (0, 1, 2)

    def test_check_quiet_mode(self, tmp_path: Path) -> None:
        """Test quiet mode output."""
        test_file = tmp_path / "test.md"
        test_file.write_text("This delves into topics.")

        result = run_cli("check", str(test_file), "--quiet")

        # Quiet mode should have minimal output
        assert result.exit_code == 1

    @pytest.mark.parametrize("output_format", ["text", "json", "sarif"])
    def test_check_omits_suppressed_findings_from_all_formats(
        self, tmp_path: Path, output_format: str
    ) -> None:
        """Suppressed issues never reach a reporter."""
        test_file = tmp_path / "suppressed.md"
        test_file.write_text(
            "<!-- proseprobe-ignore-next-line V001 -->\nThis delves into topics.\n"
        )

        result = run_cli(
            "check",
            str(test_file),
            "--select",
            "V001",
            "--format",
            output_format,
        )

        assert result.exit_code == 0
        if output_format == "text":
            assert "No issues found" in result.stdout
        elif output_format == "json":
            assert json.loads(result.stdout)["summary"]["total_issues"] == 0
        else:
            assert json.loads(result.stdout)["runs"][0]["results"] == []

    def test_inactive_rule_id_is_valid_in_suppression(self, tmp_path: Path) -> None:
        """Validation uses the full registry rather than only active rules."""
        test_file = tmp_path / "suppressed.md"
        test_file.write_text(
            "<!-- proseprobe-ignore-next-line V003 -->\nClean content.\n"
        )

        result = run_cli(
            "check", str(test_file), "--select", "V001", "--severity", "warning"
        )

        assert result.exit_code == 0
        assert "Configuration error" not in result.stderr


class TestStdinInput:
    """Tests for checking one document from standard input."""

    @pytest.mark.parametrize("output_format", ["text", "json", "jsonl", "sarif"])
    def test_clean_stdin_in_each_output_format(self, output_format: str) -> None:
        result = run_cli(
            "check",
            "-",
            "--filename",
            "draft.md",
            "--select",
            "V001",
            "--format",
            output_format,
            stdin="Read the setup guide.",
        )
        assert result.exit_code == 0
        assert result.stderr == ""
        if output_format == "text":
            assert result.stdout == "No issues found!\n"
        elif output_format == "jsonl":
            assert result.stdout == ""
        elif output_format == "json":
            data = json.loads(result.stdout)
            assert data["files"] == []
            assert data["summary"]["files_checked"] == 1
        else:
            assert json.loads(result.stdout)["runs"][0]["results"] == []

    def test_warning_stdin_sarif_preserves_virtual_path_and_region(self) -> None:
        result = run_cli(
            "check",
            "-",
            "--filename",
            "draft.md",
            "--select",
            "V001",
            "--format",
            "sarif",
            stdin="Café operators delve into setup.",
        )
        assert result.exit_code == 1
        assert result.stderr == ""
        [record] = json.loads(result.stdout)["runs"][0]["results"]
        location = record["locations"][0]["physicalLocation"]
        assert record["ruleId"] == "V001"
        assert location["artifactLocation"]["uri"] == "draft.md"
        assert location["region"] == {
            "startLine": 1,
            "startColumn": 16,
            "endLine": 1,
            "endColumn": 21,
        }

    def test_stdin_json_uses_virtual_filename_and_unicode(self) -> None:
        result = run_cli(
            "check",
            "-",
            "--filename",
            "draft.md",
            "--format",
            "json",
            "--select",
            "V001",
            stdin="Café documentation delves into the topic.\n",
        )

        assert result.exit_code == 1
        assert result.stderr == ""
        data = json.loads(result.stdout)
        assert data["schema_version"] == 1
        assert data["summary"]["files_checked"] == 1
        assert data["files"][0]["path"] == "draft.md"
        assert data["files"][0]["issues"][0]["rule_id"] == "V001"

    def test_empty_stdin_is_one_clean_checked_file(self) -> None:
        result = run_cli(
            "check", "-", "--filename", "empty.md", "--format", "json", stdin=""
        )

        assert result.exit_code == 0
        assert result.stderr == ""
        data = json.loads(result.stdout)
        assert data["files"] == []
        assert data["summary"] == {
            "total_issues": 0,
            "files_checked": 1,
            "errors": 0,
            "warnings": 0,
            "info": 0,
        }

    def test_stdin_filename_selects_file_type(self) -> None:
        content = 'message = "This delves into the topic."\n'

        markdown = run_cli(
            "check",
            "-",
            "--filename",
            "notes.md",
            "--select",
            "V001",
            stdin=content,
        )
        python = run_cli(
            "check",
            "-",
            "--filename",
            "module.py",
            "--select",
            "V001",
            stdin=content,
        )

        assert markdown.exit_code == 1
        assert "V001" in markdown.stdout
        assert python.exit_code == 0
        assert "V001" not in python.stdout

    def test_stdin_discovers_config_and_uses_filename_for_ignores(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        (tmp_path / ".proseprobe.toml").write_text(
            "[[tool.proseprobe.per-file-ignores]]\n"
            'pattern = "generated.md"\n'
            'ignore = ["V001"]\n'
        )

        result = run_cli(
            "check",
            "-",
            "--filename",
            "generated.md",
            "--select",
            "V001",
            stdin="This delves into the topic.\n",
        )

        assert result.exit_code == 0
        assert result.stderr == ""
        assert result.stdout == "No issues found!\n"

    def test_stdin_malformed_suppression_is_a_config_error(self) -> None:
        result = run_cli(
            "check",
            "-",
            "--filename",
            "draft.md",
            "--format",
            "json",
            stdin=(
                "<!-- proseprobe-ignore-next-line V999 -->\n"
                "This delves into the topic.\n"
            ),
        )

        assert result.exit_code == 2
        assert result.stdout == ""
        assert "draft.md: line 1: unknown" in result.stderr

    @pytest.mark.parametrize("output_format", ["text", "json", "jsonl", "sarif"])
    def test_stdin_read_failure_is_an_input_error(self, output_format: str) -> None:
        with patch.object(sys, "stdin") as broken_input:
            broken_input.read.side_effect = OSError("broken stream")
            result = run_cli(
                "check", "-", "--filename", "draft.md", "--format", output_format
            )

        assert result.exit_code == 3
        assert result.stdout == ""
        assert "Could not read standard input: broken stream" in result.stderr

    @pytest.mark.parametrize(
        ("args", "message"),
        [
            (("check", "-"), "--filename is required with standard input"),
            (
                ("check", "-", "README.md", "--filename", "draft.md"),
                "Standard input '-' cannot be combined with file paths",
            ),
            (
                ("check", "-", "-", "--filename", "draft.md"),
                "Standard input '-' cannot be combined with file paths",
            ),
            (
                ("check", "README.md", "--filename", "draft.md"),
                "--filename can only be used with standard input '-'",
            ),
            (
                (
                    "check",
                    "-",
                    "--filename",
                    "draft.md",
                    "--baseline",
                    "baseline.json",
                ),
                "Baselines are not supported with standard input",
            ),
            (
                ("check", "-", "--filename", "draft.md", "--generate-baseline"),
                "Baselines are not supported with standard input",
            ),
        ],
    )
    def test_stdin_rejects_invalid_combinations(
        self, args: tuple[str, ...], message: str
    ) -> None:
        result = run_cli(*args, stdin="")

        assert result.exit_code == 2
        assert result.stdout == ""
        assert message in result.stderr


class TestRulesCommand:
    """Tests for the rules command."""

    def test_rules_lists_all_categories(self) -> None:
        """Test that rules command lists all categories."""
        result = run_cli("rules")

        assert result.exit_code == 0
        assert "V001" in result.stdout
        assert "S001" in result.stdout
        assert "T001" in result.stdout
        assert "G001" in result.stdout
        assert "C001" in result.stdout
        assert "M001" in result.stdout

    def test_rules_lists_profile_tags(self) -> None:
        """Rule inventory should derive profile tags from the catalog."""
        result = run_cli("rules")

        assert result.exit_code == 0
        assert "Profiles" in result.stdout
        assert "academic" in result.stdout
        assert "technical-docs" in result.stdout

    def test_rules_lists_canonical_metadata(self) -> None:
        """Rule inventory should expose documented rule metadata."""
        result = run_cli("rules")

        assert result.exit_code == 0
        assert "Confidence" in result.stdout
        assert "Applies To" in result.stdout
        assert "Scope" in result.stdout
        assert "Config" in result.stdout
        assert "thresholds.rule_of_three" in result.stdout

    def test_rules_json_contract_and_order(self) -> None:
        """JSON rule inventory exposes canonical metadata in rule-ID order."""
        result = run_cli("rules", "--format", "json")

        assert result.exit_code == 0
        assert result.stderr == ""
        data = json.loads(result.stdout)
        assert set(data) == {"schema_version", "version", "rules"}
        assert data["schema_version"] == 1
        assert data["version"] == __version__
        rules = data["rules"]
        assert len(rules) == 102
        assert [rule["id"] for rule in rules] == sorted(rule["id"] for rule in rules)
        assert next(rule for rule in rules if rule["id"] == "S001") == {
            "id": "S001",
            "category": "Structure",
            "name": "Rule of Three",
            "description": "Detects excessive 'X, Y, and Z' patterns",
            "default_severity": "info",
            "default_confidence": "medium",
            "applies_to": ["markdown", "python"],
            "content_scope": "prose",
            "profiles": [
                "academic",
                "business",
                "general",
                "journalism",
                "technical-docs",
            ],
            "config_key": "thresholds.rule_of_three",
        }


class TestExplainCommand:
    """Tests for the explain command."""

    def test_explain_valid_rule(self) -> None:
        """Test explaining a valid rule."""
        result = run_cli("explain", "V001")

        assert result.exit_code == 0
        assert "V001" in result.stdout
        assert "Confidence:" in result.stdout
        assert "Applies to:" in result.stdout
        assert "Scope:" in result.stdout
        assert "Profiles:" in result.stdout
        assert "Configuration:" in result.stdout

    def test_explain_json_uses_inventory_object_shape(self) -> None:
        """JSON explanation returns one canonical metadata object."""
        result = run_cli("explain", "V001", "--format", "json")

        assert result.exit_code == 0
        assert result.stderr == ""
        assert json.loads(result.stdout) == {
            "schema_version": 1,
            "version": __version__,
            "rule": {
                "id": "V001",
                "category": "Vocabulary",
                "name": "Overused Vocabulary",
                "description": "Detects overused and clichéd words",
                "default_severity": "warning",
                "default_confidence": "medium",
                "applies_to": ["markdown", "python"],
                "content_scope": "prose",
                "profiles": [
                    "academic",
                    "business",
                    "general",
                    "journalism",
                    "technical-docs",
                ],
                "config_key": None,
            },
        }

    @pytest.mark.parametrize("format_args", [(), ("--format", "json")])
    def test_explain_invalid_rule(self, format_args: tuple[str, ...]) -> None:
        """Unknown rules leave human and JSON stdout empty."""
        result = run_cli("explain", "X999", *format_args)

        assert result.exit_code == 1
        assert result.stdout == ""
        assert result.stderr == "Unknown rule: X999\n"


class TestInitCommand:
    """Tests for the init command."""

    def test_init_creates_config(self, tmp_path: Path, monkeypatch: object) -> None:
        """Test that init creates a config file."""
        monkeypatch.chdir(tmp_path)  # type: ignore[attr-defined]

        result = run_cli("init")

        assert result.exit_code == 0
        config_file = tmp_path / ".proseprobe.toml"
        assert config_file.exists()
        assert '# profile = "technical-docs"' in config_file.read_text()
        assert 'minimum_severity = "warning"' in config_file.read_text()
        assert load_config(config_file).severity == "warning"

    def test_init_fails_if_exists(self, tmp_path: Path, monkeypatch: object) -> None:
        """Test that init fails if config already exists."""
        monkeypatch.chdir(tmp_path)  # type: ignore[attr-defined]
        (tmp_path / ".proseprobe.toml").write_text("[tool.proseprobe]")

        result = run_cli("init")

        assert result.exit_code == 2


class TestVersionCommand:
    """Tests for the version command."""

    def test_version_shows_version(self) -> None:
        """Test that version command shows version."""
        result = run_cli("version")

        assert result.exit_code == 0
        assert "0.1.0" in result.stdout


class TestShowConfigFlag:
    """Tests for the --show-config flag."""

    def test_show_config_displays_defaults(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Show-config should identify an all-default policy."""
        home = tmp_path / "home"
        home.mkdir()
        monkeypatch.setenv("HOME", str(home))
        monkeypatch.chdir(tmp_path)
        (tmp_path / ".git").mkdir()
        test_file = tmp_path / "test.md"
        test_file.write_text("Clean content.")

        result = run_cli("check", str(test_file), "--show-config")

        assert result.exit_code == 0
        assert "Config file: default" in result.stdout
        assert "Profile: default" in result.stdout
        assert "Minimum severity: warning" in result.stdout
        assert "Minimum confidence: low" in result.stdout

    def test_show_config_with_custom_config(self, tmp_path: Path) -> None:
        """Show-config should identify an explicit config file."""
        config_file = tmp_path / ".proseprobe.toml"
        config_file.write_text('[tool.proseprobe]\nignore = ["v001"]')
        test_file = tmp_path / "test.md"
        test_file.write_text("Clean content.")

        result = run_cli(
            "check",
            str(test_file),
            "--show-config",
            "--config",
            str(config_file),
        )

        assert result.exit_code == 0
        assert f"Config file: {config_file}" in result.stdout
        assert "Ignore: ['V001']" in result.stdout

    def test_show_config_with_discovered_config(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Show-config should identify an auto-discovered config file."""
        config_file = tmp_path / ".proseprobe.toml"
        config_file.write_text('[tool.proseprobe]\nselect = ["v001"]\n')
        test_file = tmp_path / "test.md"
        test_file.write_text("Clean content.")
        monkeypatch.chdir(tmp_path)

        result = run_cli("check", str(test_file), "--show-config")

        assert result.exit_code == 0
        assert f"Config file: {config_file}" in result.stdout
        assert "Select: ['V001']" in result.stdout


class TestProfiles:
    """Tests for profile CLI selection and precedence."""

    @pytest.mark.parametrize("command", ["check", "watch", "baseline"])
    def test_scan_help_lists_profile_option(self, command: str) -> None:
        result = run_cli(command, "--help")

        assert result.exit_code == 0
        assert "--profile" in result.stdout
        for profile in (
            "academic",
            "business",
            "general",
            "journalism",
            "technical-docs",
        ):
            assert profile in result.stdout

    @pytest.mark.parametrize(
        ("profile", "included", "excluded", "confidence"),
        [
            ("academic", "G011", "V008", "medium"),
            ("business", "S021", "G011", "low"),
            ("general", "V001", "M005", "medium"),
            ("journalism", "V008", "S021", "medium"),
            ("technical-docs", "M007", "V008", "low"),
        ],
    )
    def test_cli_profile_resolves_policy(
        self,
        tmp_path: Path,
        profile: str,
        included: str,
        excluded: str,
        confidence: str,
    ) -> None:
        config_file = tmp_path / "config.toml"
        config_file.write_text("")
        test_file = tmp_path / "doc.md"
        test_file.write_text("Clean content.")

        result = run_cli(
            "check",
            str(test_file),
            "--config",
            str(config_file),
            "--profile",
            profile,
            "--show-config",
        )

        assert result.exit_code == 0
        assert f"Profile: {profile}" in result.stdout
        assert included in result.stdout
        assert excluded not in result.stdout
        assert "Minimum severity: info" in result.stdout
        assert f"Minimum confidence: {confidence}" in result.stdout

    def test_cli_profile_replaces_config_profile_and_preserves_overlays(
        self, tmp_path: Path
    ) -> None:
        config_file = tmp_path / "config.toml"
        config_file.write_text(
            'profile = "business"\nignore = ["V001"]\n\n[severity]\nG011 = "error"\n'
        )
        test_file = tmp_path / "doc.md"
        test_file.write_text("Clean content.")

        result = run_cli(
            "check",
            str(test_file),
            "--config",
            str(config_file),
            "--profile",
            "academic",
            "--show-config",
        )

        assert result.exit_code == 0
        assert "Profile: academic" in result.stdout
        assert "G011" in result.stdout
        assert "S021" not in result.stdout
        assert "Ignore: ['V001']" in result.stdout
        assert "Severity overrides: {'G011': 'error'}" in result.stdout

    def test_direct_cli_policy_overrides_profile(self, tmp_path: Path) -> None:
        config_file = tmp_path / "config.toml"
        config_file.write_text('profile = "business"\nignore = ["V001"]\n')
        test_file = tmp_path / "doc.md"
        test_file.write_text("Clean content.")

        result = run_cli(
            "check",
            str(test_file),
            "--config",
            str(config_file),
            "--profile",
            "academic",
            "--select",
            "V001",
            "--ignore",
            "V002",
            "--severity",
            "error",
            "--min-confidence",
            "high",
            "--show-config",
        )

        assert result.exit_code == 0
        assert "Select: ['V001']" in result.stdout
        assert "Ignore: ['V002']" in result.stdout
        assert "Minimum severity: error" in result.stdout
        assert "Minimum confidence: high" in result.stdout

    def test_genre_profiles_filter_actual_findings(self, tmp_path: Path) -> None:
        test_file = tmp_path / "doc.md"
        test_file.write_text(
            "Few scholars have examined this intersection.\n"
            "A growing number of people use the framework.\n"
        )

        academic = run_cli("check", str(test_file), "--profile", "academic")
        journalism = run_cli("check", str(test_file), "--profile", "journalism")

        assert "G013" in academic.stdout
        assert "V008" not in academic.stdout
        assert "V008" in journalism.stdout
        assert "G013" not in journalism.stdout

    @pytest.mark.parametrize(
        ("rule_id", "source"),
        [
            ("G038", "Atlas is faster.\n"),
            (
                "S029",
                "## One\n\nRuns.\n\n## Two\n\nStops.\n\n## Three\n\nRetries.\n",
            ),
            ("T013", "You MUST NOT DELETE local state.\n"),
            ("V015", "Atlas is fastest.\n"),
            ("V017", "The vote was completely unanimous.\n"),
        ],
    )
    def test_experimental_rule_requires_explicit_selection(
        self, tmp_path: Path, rule_id: str, source: str
    ) -> None:
        test_file = tmp_path / "doc.md"
        test_file.write_text(source)

        profiled = run_cli("check", str(test_file), "--profile", "technical-docs")
        selected = run_cli(
            "check",
            str(test_file),
            "--select",
            rule_id,
            "--severity",
            "info",
            "--min-confidence",
            "low",
        )

        assert profiled.exit_code == 0
        assert rule_id not in profiled.stdout
        assert selected.exit_code == 0
        assert rule_id in selected.stdout

    def test_baseline_create_uses_profile_policy(self, tmp_path: Path) -> None:
        test_file = tmp_path / "doc.md"
        test_file.write_text(
            "Few scholars have examined this intersection.\n"
            "A growing number of people use the framework.\n"
        )
        baseline = tmp_path / "baseline.json"

        result = run_cli(
            "baseline",
            "create",
            str(test_file),
            "--profile",
            "journalism",
            "--baseline",
            str(baseline),
        )

        rule_ids = {
            entry["rule_id"] for entry in json.loads(baseline.read_text())["entries"]
        }
        assert result.exit_code == 0
        assert "V008" in rule_ids
        assert "G013" not in rule_ids

    def test_invalid_cli_profile_is_usage_error(self, tmp_path: Path) -> None:
        test_file = tmp_path / "doc.md"
        test_file.write_text("Clean content.")

        result = run_cli("check", str(test_file), "--profile", "missing")

        assert result.exit_code == 2
        assert "invalid choice" in result.stderr


class TestBaselineMode:
    """Tests for baseline mode."""

    def test_generate_baseline(self, tmp_path: Path) -> None:
        """Baseline generation should write the structured format."""
        test_file = tmp_path / "test.md"
        test_file.write_text("This delves into topics.")
        baseline_file = tmp_path / ".proseprobe-baseline.json"

        result = run_cli(
            "check",
            str(test_file),
            "--generate-baseline",
            "--baseline",
            str(baseline_file),
        )

        assert result.exit_code == 0
        assert baseline_file.exists()
        assert "Generated baseline" in result.stdout
        assert json.loads(baseline_file.read_text())["version"] == 2

    def test_generate_baseline_excludes_suppressed_findings(
        self, tmp_path: Path
    ) -> None:
        """Inline suppression runs before baseline generation."""
        test_file = tmp_path / "suppressed.md"
        test_file.write_text(
            "<!-- proseprobe-ignore-next-line V001 -->\nThis delves into topics.\n"
        )
        baseline_file = tmp_path / "baseline.json"

        result = run_cli(
            "check",
            str(test_file),
            "--select",
            "V001",
            "--generate-baseline",
            "--baseline",
            str(baseline_file),
        )

        assert result.exit_code == 0
        assert "0 issue(s)" in result.stdout
        assert json.loads(baseline_file.read_text()) == {"version": 2, "entries": []}

    def test_baseline_filters_known_issues(self, tmp_path: Path) -> None:
        """Test that baseline mode filters known issues."""
        test_file = tmp_path / "test.md"
        test_file.write_text("This delves into topics.")
        baseline_file = tmp_path / ".proseprobe-baseline.json"

        # Generate baseline first
        run_cli(
            "check",
            str(test_file),
            "--generate-baseline",
            "--baseline",
            str(baseline_file),
        )

        # Now check with baseline - should show no new issues
        result = run_cli(
            "check",
            str(test_file),
            "--baseline",
            str(baseline_file),
        )

        assert result.exit_code == 0
        assert "No issues found" in result.stdout

    def test_missing_baseline_is_configuration_error(self, tmp_path: Path) -> None:
        """An explicitly requested baseline must exist."""
        test_file = tmp_path / "test.md"
        test_file.write_text("This delves into topics.")

        result = run_cli(
            "check",
            str(test_file),
            "--baseline",
            str(tmp_path / "missing.json"),
        )

        assert result.exit_code == 2
        assert result.stdout == ""
        assert "Configuration error" in result.stderr
        assert "baseline file not found" in result.stderr

    @pytest.mark.parametrize("output_format", ["text", "json", "sarif"])
    @pytest.mark.parametrize(
        "payload",
        ["not json", '{"version": 3, "entries": []}'],
    )
    def test_invalid_baseline_stops_before_reporting(
        self, tmp_path: Path, output_format: str, payload: str
    ) -> None:
        """Invalid baselines should not emit findings or structured output."""
        test_file = tmp_path / "test.md"
        test_file.write_text("This delves into topics.")
        baseline_file = tmp_path / "baseline.json"
        baseline_file.write_text(payload)

        result = run_cli(
            "check",
            str(test_file),
            "--format",
            output_format,
            "--baseline",
            str(baseline_file),
        )

        assert result.exit_code == 2
        assert result.stdout == ""
        assert "Configuration error" in result.stderr
        assert str(baseline_file) in result.stderr
        assert "Traceback" not in result.stderr

    def test_unreadable_baseline_is_configuration_error(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Read failures should use configuration exit semantics."""
        baseline_file = tmp_path / "baseline.json"
        baseline_file.write_text('{"version": 2, "entries": []}')
        test_file = tmp_path / "test.md"
        test_file.write_text("Clean content.")
        original_read_text = Path.read_text

        def fail_baseline(path: Path, *args: object, **kwargs: object) -> str:
            if path == baseline_file:
                raise PermissionError("permission denied")
            return original_read_text(path, *args, **kwargs)  # type: ignore[arg-type]

        monkeypatch.setattr(Path, "read_text", fail_baseline)

        result = run_cli("check", str(test_file), "--baseline", str(baseline_file))

        assert result.exit_code == 2
        assert result.stdout == ""
        assert "permission denied" in result.stderr

    def test_watch_rejects_invalid_baseline_before_loop(self, tmp_path: Path) -> None:
        """Watch should validate a baseline before printing loop output."""
        baseline_file = tmp_path / "baseline.json"
        baseline_file.write_text("not json")
        test_file = tmp_path / "test.md"
        test_file.write_text("Clean content.")

        result = run_cli("watch", str(test_file), "--baseline", str(baseline_file))

        assert result.exit_code == 2
        assert result.stdout == ""
        assert "Configuration error" in result.stderr

    def test_watch_loads_baseline_once(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """A watch command should reuse its preflight baseline object."""
        from proseprobe.core.baseline import Baseline

        baseline_file = tmp_path / "baseline.json"
        baseline_file.write_text('{"version": 2, "entries": []}')
        test_file = tmp_path / "test.md"
        test_file.write_text("Clean content.")
        original_load = Baseline.load
        load_count = 0

        def count_load(baseline: Baseline) -> bool:
            nonlocal load_count
            load_count += 1
            return original_load(baseline)

        def stop(_interval: float) -> None:
            raise KeyboardInterrupt

        monkeypatch.setattr(Baseline, "load", count_load)
        monkeypatch.setattr("proseprobe.cli.time.sleep", stop)

        result = run_cli("watch", str(test_file), "--baseline", str(baseline_file))

        assert result.exit_code == 0
        assert load_count == 1

    def test_generation_uses_confidence_filtered_findings(self, tmp_path: Path) -> None:
        """Low-confidence findings hidden by policy should not enter a baseline."""
        test_file = tmp_path / "test.md"
        test_file.write_text("This is a notable achievement.")
        baseline_file = tmp_path / "baseline.json"

        result = run_cli(
            "check",
            str(test_file),
            "--select",
            "V001",
            "--min-confidence",
            "high",
            "--generate-baseline",
            "--baseline",
            str(baseline_file),
        )

        assert result.exit_code == 0
        assert json.loads(baseline_file.read_text())["entries"] == []

    def test_baseline_workspace_is_independent_of_path_order(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Files in different directories should share their repository root."""
        (tmp_path / ".git").mkdir()
        docs = tmp_path / "docs"
        source = tmp_path / "src"
        docs.mkdir()
        source.mkdir()
        markdown_file = docs / "guide.md"
        python_file = source / "module.py"
        markdown_file.write_text("This delves into topics.")
        python_file.write_text("# This delves into setup.\n")
        baseline_file = tmp_path / "baseline.json"
        monkeypatch.chdir(tmp_path)

        generated = run_cli(
            "check",
            "docs/guide.md",
            str(python_file),
            "--select",
            "V001",
            "--generate-baseline",
            "--baseline",
            str(baseline_file),
        )
        checked = run_cli(
            "check",
            str(python_file),
            str(markdown_file),
            "--select",
            "V001",
            "--baseline",
            str(baseline_file),
        )

        assert generated.exit_code == 0
        assert checked.exit_code == 0
        assert "No issues found" in checked.stdout

    def test_version_one_baseline_still_filters(self, tmp_path: Path) -> None:
        """Legacy files should remain usable during the compatibility cycle."""
        from proseprobe.core.baseline import Baseline
        from proseprobe.rules.base import Issue

        test_file = tmp_path / "test.md"
        content = "A groundbreaking discovery."
        test_file.write_text(content)
        issue = Issue("V001", "Overused word: 'groundbreaking' → consider 'new'", 1, 3)
        baseline = Baseline(tmp_path / "baseline.json")
        fingerprint = baseline._compute_legacy_fingerprint(
            issue, test_file, content, tmp_path
        )
        baseline.baseline_path.write_text(
            json.dumps({"version": "1.0", "fingerprints": [fingerprint]})
        )

        result = run_cli(
            "check",
            str(test_file),
            "--select",
            "V001",
            "--baseline",
            str(baseline.baseline_path),
        )

        assert result.exit_code == 0
        assert "No issues found" in result.stdout

    def test_baseline_write_failure_is_configuration_error(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Atomic write failures should be concise and recoverable."""
        test_file = tmp_path / "test.md"
        test_file.write_text("This delves into topics.")

        def fail_replace(_source: object, _target: object) -> None:
            raise OSError("disk unavailable")

        monkeypatch.setattr("proseprobe.core.baseline.os.replace", fail_replace)

        result = run_cli(
            "check",
            str(test_file),
            "--generate-baseline",
            "--baseline",
            str(tmp_path / "baseline.json"),
        )

        assert result.exit_code == 2
        assert result.stdout == ""
        assert "disk unavailable" in result.stderr
        assert "Traceback" not in result.stderr

    def test_verbose_baseline_counts_do_not_corrupt_json(self, tmp_path: Path) -> None:
        """Verbose scan diagnostics leave structured stdout parseable."""
        import json

        test_file = tmp_path / "test.md"
        test_file.write_text("This delves into topics.")
        baseline_file = tmp_path / "baseline.json"
        run_cli(
            "check",
            str(test_file),
            "--generate-baseline",
            "--baseline",
            str(baseline_file),
        )

        result = run_cli(
            "check",
            str(test_file),
            "--format",
            "json",
            "--verbose",
            "--baseline",
            str(baseline_file),
        )

        assert json.loads(result.stdout)["summary"]["total_issues"] == 0
        assert "Baseline:" in result.stderr


class TestBaselineCommand:
    """Tests for baseline lifecycle maintenance."""

    @staticmethod
    def _create_lifecycle_baseline(tmp_path: Path) -> tuple[Path, list[Path]]:
        active = tmp_path / "active.md"
        stale = tmp_path / "stale.md"
        new = tmp_path / "new.md"
        active.write_text("This delves into active topics.")
        stale.write_text("This delves into stale topics.")
        new.write_text("Clean content.")
        baseline = tmp_path / "baseline.json"
        created = run_cli(
            "baseline",
            "create",
            str(active),
            str(stale),
            "--select",
            "V001",
            "--baseline",
            str(baseline),
        )
        assert created.exit_code == 0
        stale.write_text("Clean content.")
        new.write_text("This delves into new topics.")
        return baseline, [active, stale, new]

    def test_help_lists_actions_and_scan_options(self) -> None:
        """The compact command should advertise its complete surface."""
        result = run_cli("baseline", "--help")

        assert result.exit_code == 0
        for value in ("create", "update", "prune", "summary"):
            assert value in result.stdout
        for option in ("--baseline", "--select", "--ignore", "--severity"):
            assert option in result.stdout

    def test_create_replaces_deterministically(self, tmp_path: Path) -> None:
        """Create should write all current findings and be byte-stable."""
        test_file = tmp_path / "doc.md"
        test_file.write_text("This delves into topics.")
        baseline = tmp_path / "baseline.json"
        baseline.write_text("old data")

        first = run_cli(
            "baseline",
            "create",
            str(test_file),
            "--select",
            "V001",
            "--baseline",
            str(baseline),
        )
        first_bytes = baseline.read_bytes()
        second = run_cli(
            "baseline",
            "create",
            str(test_file),
            "--select",
            "V001",
            "--baseline",
            str(baseline),
        )

        assert first.exit_code == second.exit_code == 0
        assert "Active: 0" in first.stdout
        assert "Stale: 0" in first.stdout
        assert "New: 1" in first.stdout
        assert "Entries: 1" in first.stdout
        assert baseline.read_bytes() == first_bytes
        assert json.loads(first_bytes)["version"] == 2

    def test_summary_reports_lifecycle_without_writing(self, tmp_path: Path) -> None:
        """Summary should classify entries without changing the baseline."""
        baseline, paths = self._create_lifecycle_baseline(tmp_path)
        before = baseline.read_bytes()

        result = run_cli(
            "baseline",
            "summary",
            *(str(path) for path in paths),
            "--select",
            "V001",
            "--baseline",
            str(baseline),
        )

        assert result.exit_code == 0
        assert "Active: 1" in result.stdout
        assert "Stale: 1" in result.stdout
        assert "New: 1" in result.stdout
        assert "Entries: 2" in result.stdout
        assert baseline.read_bytes() == before

    def test_update_adds_new_and_retains_stale_entries(self, tmp_path: Path) -> None:
        """Update should accept new findings without pruning old entries."""
        baseline, paths = self._create_lifecycle_baseline(tmp_path)

        first = run_cli(
            "baseline",
            "update",
            *(str(path) for path in paths),
            "--select",
            "V001",
            "--baseline",
            str(baseline),
        )
        first_bytes = baseline.read_bytes()
        second = run_cli(
            "baseline",
            "update",
            *(str(path) for path in paths),
            "--select",
            "V001",
            "--baseline",
            str(baseline),
        )

        assert first.exit_code == second.exit_code == 0
        assert "Active: 1" in first.stdout
        assert "Stale: 1" in first.stdout
        assert "New: 1" in first.stdout
        assert "Entries: 3" in first.stdout
        assert baseline.read_bytes() == first_bytes

    def test_prune_removes_stale_without_accepting_new(self, tmp_path: Path) -> None:
        """Prune should retain active entries and leave new findings visible."""
        baseline, paths = self._create_lifecycle_baseline(tmp_path)

        first = run_cli(
            "baseline",
            "prune",
            *(str(path) for path in paths),
            "--select",
            "V001",
            "--baseline",
            str(baseline),
        )
        first_bytes = baseline.read_bytes()
        second = run_cli(
            "baseline",
            "prune",
            *(str(path) for path in paths),
            "--select",
            "V001",
            "--baseline",
            str(baseline),
        )

        assert first.exit_code == second.exit_code == 0
        assert "Active: 1" in first.stdout
        assert "Stale: 1" in first.stdout
        assert "New: 1" in first.stdout
        assert "Entries: 1" in first.stdout
        assert "New: 1" in second.stdout
        assert baseline.read_bytes() == first_bytes

    @pytest.mark.parametrize("action", ["update", "prune"])
    def test_writing_action_migrates_version_one(
        self, tmp_path: Path, action: str
    ) -> None:
        """A write should convert active v1 hashes and report opaque stale ones."""
        from proseprobe.core.baseline import Baseline
        from proseprobe.rules.base import Issue

        test_file = tmp_path / "doc.md"
        content = "A groundbreaking discovery."
        test_file.write_text(content)
        baseline = Baseline(tmp_path / "baseline.json")
        issue = Issue("V001", "Overused word: 'groundbreaking' → consider 'new'", 1, 3)
        active = baseline._compute_legacy_fingerprint(
            issue, test_file, content, tmp_path
        )
        baseline.baseline_path.write_text(
            json.dumps({"version": "1.0", "fingerprints": [active, "0" * 32]})
        )

        result = run_cli(
            "baseline",
            action,
            str(test_file),
            "--select",
            "V001",
            "--baseline",
            str(baseline.baseline_path),
        )

        assert result.exit_code == 0
        assert "Format: 1" in result.stdout
        assert "Active: 1" in result.stdout
        assert "Stale: 1" in result.stdout
        assert "New: 0" in result.stdout
        data = json.loads(baseline.baseline_path.read_text())
        assert data["version"] == 2
        assert len(data["entries"]) == 1

    @pytest.mark.parametrize("action", ["update", "prune", "summary"])
    def test_existing_actions_require_baseline(
        self, tmp_path: Path, action: str
    ) -> None:
        """Only create may begin without an existing baseline."""
        test_file = tmp_path / "doc.md"
        test_file.write_text("Clean content.")

        result = run_cli(
            "baseline",
            action,
            str(test_file),
            "--baseline",
            str(tmp_path / "missing.json"),
        )

        assert result.exit_code == 2
        assert result.stdout == ""
        assert "baseline file not found" in result.stderr

    def test_create_uses_default_path_and_scan_policy(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Create should share suppressions and default baseline location."""
        monkeypatch.chdir(tmp_path)
        test_file = tmp_path / "doc.md"
        test_file.write_text(
            "<!-- proseprobe-ignore-next-line V001 -->\nThis delves into topics.\n"
        )

        result = run_cli("baseline", "create", str(test_file), "--select", "V001")

        baseline = tmp_path / ".proseprobe-baseline.json"
        assert result.exit_code == 0
        assert baseline.exists()
        assert json.loads(baseline.read_text())["entries"] == []


class TestChangedFiles:
    @pytest.mark.parametrize(
        ("timestamp_delta", "new_content"),
        [(-1_000_000_000, "new"), (1_000_000_000, "new"), (0, "longer")],
    )
    def test_schedules_changed_stamp_once(
        self, tmp_path: Path, timestamp_delta: int, new_content: str
    ) -> None:
        file = tmp_path / "doc.md"
        file.write_text("old")
        initial_timestamp = 1_800_000_000_000_000_000
        os.utime(file, ns=(initial_timestamp, initial_timestamp))
        linter = Linter(Config())
        stamps: dict[Path, tuple[int, int]] = {}

        assert _changed_files(linter, [tmp_path], stamps) == [file]
        assert _changed_files(linter, [tmp_path], stamps) == []
        file.write_text(new_content)
        changed_timestamp = initial_timestamp + timestamp_delta
        os.utime(file, ns=(changed_timestamp, changed_timestamp))

        assert _changed_files(linter, [tmp_path], stamps) == [file]
        assert _changed_files(linter, [tmp_path], stamps) == []

    def test_observed_deletion_prunes_stamp_and_recreation_is_changed(
        self, tmp_path: Path
    ) -> None:
        file = tmp_path / "doc.md"
        file.write_text("text")
        original_stat = file.stat()
        linter = Linter(Config())
        stamps: dict[Path, tuple[int, int]] = {}
        assert _changed_files(linter, [tmp_path], stamps) == [file]

        file.unlink()
        assert _changed_files(linter, [tmp_path], stamps) == []
        departed_stamps = dict(stamps)
        file.write_text("text")
        os.utime(file, ns=(original_stat.st_atime_ns, original_stat.st_mtime_ns))
        rediscovered = _changed_files(linter, [tmp_path], stamps)

        assert (departed_stamps, rediscovered) == ({}, [file])
        assert _changed_files(linter, [tmp_path], stamps) == []

    def test_file_removed_after_discovery_skips_failed_stat(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        removed = tmp_path / "removed.md"
        survivor = tmp_path / "survivor.md"
        removed.write_text("text")
        survivor.write_text("text")
        linter = Linter(Config())
        stamps: dict[Path, tuple[int, int]] = {}
        assert set(_changed_files(linter, [tmp_path], stamps)) == {removed, survivor}
        surviving_stamp = stamps[survivor]

        def discover_then_remove(_paths: list[Path]) -> list[Path]:
            removed.unlink()
            return [removed, survivor]

        monkeypatch.setattr(linter, "discover_files", discover_then_remove)

        assert _changed_files(linter, [tmp_path], stamps) == []
        assert stamps[survivor] == surviving_stamp


class TestWatchCommand:
    """Tests for the watch command."""

    @staticmethod
    def _stop_after_first_iteration(monkeypatch: object) -> None:
        def stop(_interval: float) -> None:
            raise KeyboardInterrupt

        monkeypatch.setattr("proseprobe.cli.time.sleep", stop)  # type: ignore[attr-defined]

    @staticmethod
    def _finding_lines(output: str, path: Path) -> list[str]:
        prefix = f"{path}:"
        return [line for line in output.splitlines() if line.startswith(prefix)]

    def test_watch_help(self) -> None:
        """Test that watch command help is available."""
        result = run_cli("watch", "--help")

        assert result.exit_code == 0
        assert "Watch files" in result.stdout or "watch" in result.stdout.lower()
        assert "--interval" in result.stdout
        for option in (
            "--severity",
            "--min-confidence",
            "--hide-low",
            "--baseline",
            "--quiet",
            "--verbose",
        ):
            assert option in result.stdout
        assert "--format" not in result.stdout
        assert "--generate-baseline" not in result.stdout

    def test_watch_reports_backward_timestamp_edit_on_second_iteration(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        file = tmp_path / "doc.md"
        file.write_text("Plain.")
        initial_timestamp = file.stat().st_mtime_ns
        sleeps = 0

        def edit_then_stop(_interval: float) -> None:
            nonlocal sleeps
            sleeps += 1
            if sleeps == 1:
                file.write_text("delve.")
                earlier_timestamp = initial_timestamp - 1_000_000_000
                os.utime(file, ns=(earlier_timestamp, earlier_timestamp))
                return
            raise KeyboardInterrupt

        monkeypatch.setattr("proseprobe.cli.time.sleep", edit_then_stop)

        result = run_cli("watch", str(file), "--no-clear", "--select", "V001")

        assert result.exit_code == 0
        assert result.stderr == ""
        assert sleeps == 2
        assert "No issues found!" in result.stdout
        findings = self._finding_lines(result.stdout, file)
        assert len(findings) == 1
        assert "V001 [high] [warning] Overused word: 'delve'" in findings[0]

    def test_watch_keeps_original_root_for_anchored_excludes(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.chdir(tmp_path)
        Path(".proseprobe.toml").write_text('exclude=["/draft.md"]\nselect=["V001"]\n')
        Path("draft.md").write_text("Delve.")
        nested = Path("docs/draft.md")
        nested.parent.mkdir()
        nested.write_text("Delve.")
        self._stop_after_first_iteration(monkeypatch)

        checked = run_cli("check", ".")
        watched = run_cli("watch", ".", "--no-clear", "--interval", "0.15")

        assert checked.exit_code == 1
        assert watched.stderr == ""
        assert self._finding_lines(watched.stdout, nested) == self._finding_lines(
            checked.stdout, nested
        )
        assert watched.stdout.count("V001") == 1

    @pytest.mark.parametrize(
        ("bad_input", "error"),
        [
            (b"<!-- proseprobe-ignore-next-line XXXX -->", "Configuration error"),
            (b"\xff", "Could not read file"),
        ],
    )
    def test_watch_retries_entire_failed_batch_until_success(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        bad_input: bytes,
        error: str,
    ) -> None:
        draft = tmp_path / "draft.md"
        draft.write_text("Delve.")
        bad = tmp_path / "bad.md"
        bad.write_bytes(bad_input)
        intervals = []

        def repair_then_stop(interval: float) -> None:
            intervals.append(interval)
            if len(intervals) == 2:
                bad.write_text("Plain.")
            if len(intervals) == 4:
                raise KeyboardInterrupt

        monkeypatch.setattr("proseprobe.cli.time.sleep", repair_then_stop)
        watched = run_cli(
            "watch",
            str(tmp_path),
            "--no-clear",
            "--select",
            "V001",
            "--interval",
            "0.15",
        )

        assert intervals == [0.15] * 4
        assert watched.stderr.count(error) == 2
        assert "No issues found!" not in watched.stdout
        assert len(self._finding_lines(watched.stdout, draft)) == 1
        assert watched.stdout.count("Checking 2 changed file(s)") == 3

    def test_watch_retries_transient_baseline_read_error_without_new_stamp(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        draft = tmp_path / "draft.md"
        draft.write_text("Delve.")
        base = tmp_path / "base.json"
        base.write_text('{"version":2,"entries":[]}')
        read = Path.read_text
        reads = 0

        def fail_second_read(path: Path, *args, **kwargs):
            nonlocal reads
            if path == draft:
                reads += 1
                if reads == 2:
                    raise PermissionError("transient failure")
            return read(path, *args, **kwargs)

        monkeypatch.setattr(Path, "read_text", fail_second_read)
        with patch(
            "proseprobe.cli.time.sleep", side_effect=[None, None, KeyboardInterrupt]
        ):
            watched = run_cli(
                "watch", str(draft), "--no-clear", "--baseline", str(base)
            )

        assert watched.stderr.count("Could not read file") == 1
        assert len(self._finding_lines(watched.stdout, draft)) == 1
        assert reads == 4

    @pytest.mark.parametrize("interval", ["0", "-1", "nan", "inf", "1e300"])
    def test_watch_rejects_unusable_interval_before_loop(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, interval: str
    ) -> None:
        self._stop_after_first_iteration(monkeypatch)
        result = run_cli("watch", str(tmp_path), "--interval", interval)
        assert result.exit_code == 2
        assert "--interval" in result.stderr
        assert result.stdout == ""

    def test_watch_and_check_share_scan_filters(
        self, tmp_path: Path, monkeypatch: object
    ) -> None:
        """One watch batch returns the same findings as check."""
        test_file = tmp_path / "doc.md"
        test_file.write_text(
            "This delves into a notable topic. As of my last update, it was accurate."
        )
        options = (
            "--select",
            "V001,V003",
            "--severity",
            "warning",
            "--min-confidence",
            "high",
        )
        self._stop_after_first_iteration(monkeypatch)

        checked = run_cli("check", str(test_file), *options)
        watched = run_cli("watch", str(test_file), "--no-clear", *options)

        assert self._finding_lines(watched.stdout, test_file) == self._finding_lines(
            checked.stdout, test_file
        )

    def test_watch_and_check_share_profile_policy(
        self, tmp_path: Path, monkeypatch: object
    ) -> None:
        """One watch batch should use the same selected profile as check."""
        test_file = tmp_path / "doc.md"
        test_file.write_text(
            "Few scholars have examined this intersection.\n"
            "A growing number of people use the framework.\n"
        )
        self._stop_after_first_iteration(monkeypatch)

        checked = run_cli("check", str(test_file), "--profile", "academic")
        watched = run_cli(
            "watch", str(test_file), "--no-clear", "--profile", "academic"
        )

        assert self._finding_lines(watched.stdout, test_file) == self._finding_lines(
            checked.stdout, test_file
        )

    def test_watch_and_check_share_inline_suppressions(
        self, tmp_path: Path, monkeypatch: object
    ) -> None:
        """One watch batch applies the same line suppression as check."""
        test_file = tmp_path / "doc.md"
        test_file.write_text(
            "<!-- proseprobe-ignore-next-line V001 -->\n"
            "This delves into a topic.\n"
            "This delves into another topic.\n"
        )
        self._stop_after_first_iteration(monkeypatch)

        checked = run_cli("check", str(test_file), "--select", "V001")
        watched = run_cli("watch", str(test_file), "--no-clear", "--select", "V001")

        assert self._finding_lines(watched.stdout, test_file) == self._finding_lines(
            checked.stdout, test_file
        )

    def test_watch_reports_malformed_inline_suppression(
        self, tmp_path: Path, monkeypatch: object
    ) -> None:
        """Watch reports a configuration error and remains controllable."""
        test_file = tmp_path / "doc.md"
        test_file.write_text(
            "<!-- proseprobe-ignore-next-line V001, -->\nThis delves.\n"
        )
        self._stop_after_first_iteration(monkeypatch)

        watched = run_cli("watch", str(test_file), "--no-clear")

        assert watched.exit_code == 0
        assert "Configuration error" in watched.stderr
        assert f"{test_file}: line 1: malformed" in watched.stderr
        assert "Traceback" not in watched.stderr

    def test_watch_respects_baseline(self, tmp_path: Path, monkeypatch: object) -> None:
        """Known baseline findings are filtered from a watch batch."""
        test_file = tmp_path / "doc.md"
        test_file.write_text("This delves into a topic.")
        baseline_file = tmp_path / "baseline.json"
        run_cli(
            "check",
            str(test_file),
            "--generate-baseline",
            "--baseline",
            str(baseline_file),
        )
        self._stop_after_first_iteration(monkeypatch)

        watched = run_cli(
            "watch",
            str(test_file),
            "--no-clear",
            "--baseline",
            str(baseline_file),
        )

        assert "V001" not in watched.stdout
        assert "No issues found!" in watched.stdout

    def test_watch_applies_severity_override_before_threshold(
        self, tmp_path: Path, monkeypatch: object
    ) -> None:
        """Configured rule severity is considered before minimum severity."""
        config_file = tmp_path / "config.toml"
        config_file.write_text('[tool.proseprobe.severity]\nV003 = "warning"\n')
        test_file = tmp_path / "doc.md"
        test_file.write_text("As of my last update, this was accurate.")
        self._stop_after_first_iteration(monkeypatch)

        watched = run_cli(
            "watch",
            str(test_file),
            "--no-clear",
            "--config",
            str(config_file),
            "--select",
            "V003",
            "--severity",
            "warning",
        )

        assert "V003" in watched.stdout
        assert "[warning]" in watched.stdout

    def test_quiet_watch_prints_only_error_findings(
        self, tmp_path: Path, monkeypatch: object
    ) -> None:
        """Quiet watch suppresses loop status, summaries, and warnings."""
        config_file = tmp_path / "config.toml"
        config_file.write_text('[tool.proseprobe.severity]\nV001 = "error"\n')
        test_file = tmp_path / "doc.md"
        test_file.write_text("This delves into a topic.")
        self._stop_after_first_iteration(monkeypatch)

        watched = run_cli(
            "watch",
            str(test_file),
            "--config",
            str(config_file),
            "--quiet",
        )

        finding_lines = self._finding_lines(watched.stdout, test_file)
        assert len(finding_lines) == 1
        assert "V001 [high] [error] Overused word: 'delves'" in finding_lines[0]
        assert "Watching" not in watched.stdout
        assert "Found" not in watched.stdout
        assert "Stopped" not in watched.stdout

    def test_watch_reports_read_errors_on_stderr(
        self, tmp_path: Path, monkeypatch: object
    ) -> None:
        """Watch reports unreadable input without hiding it or tracing back."""
        test_file = tmp_path / "invalid.md"
        test_file.write_bytes(b"\xff")
        self._stop_after_first_iteration(monkeypatch)

        watched = run_cli("watch", str(test_file), "--no-clear")

        assert "Could not read file" in watched.stderr
        assert "Traceback" not in watched.stderr


class TestHelpFlags:
    """Tests for help flag aliases."""

    def test_root_help_short_flag(self) -> None:
        """Test that -h shows top-level help."""
        result = run_cli("-h")

        assert result.exit_code == 0
        assert "A Unix-style linter" in result.stdout
        assert "check" in result.stdout

    def test_check_help_short_flag(self) -> None:
        """Test that -h shows check command help."""
        result = run_cli("check", "-h")

        assert result.exit_code == 0
        assert "--format" in result.stdout


class TestOutputFormats:
    """Tests for JSON and SARIF output formats."""

    def test_json_format_valid(self, tmp_path: Path) -> None:
        """Test that --format json outputs valid JSON."""
        test_file = tmp_path / "test.md"
        test_file.write_text("This delves into topics.")

        result = run_cli("check", str(test_file), "--format", "json")

        assert result.exit_code == 1
        assert result.stderr == ""
        data = json.loads(result.stdout)
        assert data["schema_version"] == 1
        assert data["summary"] == {
            "total_issues": 1,
            "files_checked": 1,
            "errors": 0,
            "warnings": 1,
            "info": 0,
        }
        assert data["files"][0]["issues"][0]["rule_id"] == "V001"

    def test_jsonl_warning_record_and_exit_one(self, tmp_path: Path) -> None:
        """JSONL emits one warning record and retains failure semantics."""
        test_file = tmp_path / "test.md"
        test_file.write_text("This delves into topics.")

        result = run_cli(
            "check", str(test_file), "--select", "V001", "--format", "jsonl"
        )

        assert result.exit_code == 1
        assert result.stderr == ""
        assert result.stdout.endswith("\n")
        assert result.stdout.count("\n") == 1
        record = json.loads(result.stdout)
        assert record["schema_version"] == 1
        assert record["path"] == str(test_file)
        assert record["rule_id"] == "V001"
        assert record["severity"] == "warning"

    def test_jsonl_no_issues_is_empty(self, tmp_path: Path) -> None:
        """A clean JSONL CLI run writes nothing to stdout."""
        test_file = tmp_path / "clean.md"
        test_file.write_text("This is clean content.")

        result = run_cli("check", str(test_file), "--format", "jsonl")

        assert result.exit_code == 0
        assert result.stdout == ""
        assert result.stderr == ""

    def test_sarif_format_valid(self, tmp_path: Path) -> None:
        """Test that --format sarif outputs valid SARIF."""
        import json

        test_file = tmp_path / "test.md"
        test_file.write_text("This delves into topics.")

        result = run_cli("check", str(test_file), "--format", "sarif")

        assert result.exit_code == 1
        # Should be valid JSON (SARIF is JSON)
        data = json.loads(result.stdout)
        assert data.get("version") == "2.1.0"
        assert "runs" in data
        assert len(data["runs"]) > 0
        assert len(data["runs"][0]["results"]) >= 1

    def test_json_format_no_issues(self, tmp_path: Path) -> None:
        """Test JSON output with no issues."""
        test_file = tmp_path / "clean.md"
        test_file.write_text("This is clean content.")

        result = run_cli("check", str(test_file), "--format", "json")

        assert result.exit_code == 0
        assert result.stderr == ""
        data = json.loads(result.stdout)
        assert data["schema_version"] == 1
        assert data["files"] == []
        assert data["summary"] == {
            "total_issues": 0,
            "files_checked": 1,
            "errors": 0,
            "warnings": 0,
            "info": 0,
        }


class TestMinConfidenceFlag:
    """Tests for --min-confidence and --hide-low CLI flags."""

    def test_min_confidence_high_filters_low(self, tmp_path: Path) -> None:
        """Low-confidence issues (tier 3 words) are hidden at --min-confidence high."""
        test_file = tmp_path / "test.md"
        # 'notable' is tier 3 (LOW confidence), 'delve' is tier 1 (HIGH)
        test_file.write_text("This is a notable achievement.")

        result = run_cli("check", str(test_file), "--min-confidence", "high")
        # 'notable' is LOW confidence, should be filtered out
        assert "notable" not in result.stdout

    def test_min_confidence_high_keeps_high(self, tmp_path: Path) -> None:
        test_file = tmp_path / "test.md"
        test_file.write_text("Let us delve into this topic.")

        result = run_cli("check", str(test_file), "--min-confidence", "high")
        assert "delve" in result.stdout

    def test_hide_low_flag(self, tmp_path: Path) -> None:
        test_file = tmp_path / "test.md"
        # 'notable' is tier 3 (LOW), will appear via V001 without --hide-low
        test_file.write_text("This is a notable achievement.")

        # Without --hide-low, V001 reports 'notable'
        result_all = run_cli("check", str(test_file))
        assert "V001" in result_all.stdout

        # With --hide-low, V001 low-confidence hit is suppressed
        result_filtered = run_cli("check", str(test_file), "--hide-low")
        assert "V001" not in result_filtered.stdout


class TestCliValidation:
    """Tests for argument validation before linting starts."""

    def test_invalid_format_returns_usage_error(self, tmp_path: Path) -> None:
        """Unsupported output formats should be rejected by argparse."""
        test_file = tmp_path / "clean.md"
        test_file.write_text("Clean content.")

        result = run_cli("check", "--format", "xml", str(test_file))

        assert result.exit_code == 2
        assert "invalid choice" in result.stderr

    def test_invalid_severity_returns_usage_error(self, tmp_path: Path) -> None:
        """Unsupported severity thresholds should be rejected by argparse."""
        test_file = tmp_path / "clean.md"
        test_file.write_text("Clean content.")

        result = run_cli("check", "--severity", "banana", str(test_file))

        assert result.exit_code == 2
        assert "invalid choice" in result.stderr

    def test_invalid_min_confidence_returns_usage_error(self, tmp_path: Path) -> None:
        """Unsupported confidence thresholds should be rejected by argparse."""
        test_file = tmp_path / "clean.md"
        test_file.write_text("Clean content.")

        result = run_cli("check", "--min-confidence", "certain", str(test_file))

        assert result.exit_code == 2
        assert "invalid choice" in result.stderr

    def test_missing_check_path_returns_usage_error(self) -> None:
        """Missing check paths should not be treated as clean scans."""
        result = run_cli("check", "/private/tmp/proseprobe-path-that-does-not-exist.md")

        assert result.exit_code == 2
        assert "Path does not exist" in result.stderr

    def test_missing_watch_path_returns_usage_error(self) -> None:
        """Missing watch paths should fail before entering the watch loop."""
        result = run_cli("watch", "/private/tmp/proseprobe-path-that-does-not-exist.md")

        assert result.exit_code == 2
        assert "Path does not exist" in result.stderr

    def test_invalid_config_returns_config_error(self, tmp_path: Path) -> None:
        """Malformed config files should not print Python tracebacks."""
        config_file = tmp_path / ".proseprobe.toml"
        config_file.write_text("invalid [ toml ][\n")
        test_file = tmp_path / "clean.md"
        test_file.write_text("Clean content.")

        result = run_cli("check", "--config", str(config_file), str(test_file))

        assert result.exit_code == 2
        assert "Configuration error" in result.stderr
        assert str(config_file) in result.stderr
        assert "Traceback" not in result.stderr

    def test_invalid_discovered_pyproject_returns_config_error(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        config_file = tmp_path / "pyproject.toml"
        config_file.write_text("[tool.proseprobe]\nselect = [\n")
        test_file = tmp_path / "doc.md"
        test_file.write_text("delve\n")
        monkeypatch.chdir(tmp_path)

        result = run_cli("check", str(test_file), "--format", "jsonl")

        assert result.exit_code == 2
        assert result.stdout == ""
        assert "Configuration error" in result.stderr
        assert str(config_file) in result.stderr
        assert "Invalid value" in result.stderr
        assert "Traceback" not in result.stderr

    def test_explicit_config_can_be_outside_git_root(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        config_file = tmp_path / "outside.toml"
        config_file.write_text("select = ['V001']\n")
        root = tmp_path / "repo"
        root.mkdir()
        (root / ".git").write_text("gitdir: /unused/worktree\n")
        test_file = root / "doc.md"
        test_file.write_text("delve\n")
        monkeypatch.chdir(root)

        result = run_cli("check", "doc.md", "--config", str(config_file))

        assert result.exit_code == 1
        assert "V001" in result.stdout
        assert result.stderr == ""

    @pytest.mark.parametrize("option", ["--select", "--ignore"])
    def test_invalid_cli_rule_reference_returns_config_error(
        self, tmp_path: Path, option: str
    ) -> None:
        """CLI selectors should use the same registry validation as files."""
        test_file = tmp_path / "clean.md"
        test_file.write_text("Clean content.")

        result = run_cli("check", option, "V01", str(test_file))

        assert result.exit_code == 2
        assert result.stdout == ""
        assert "<command line>" in result.stderr
        assert "did you mean 'V017'" in result.stderr

    @pytest.mark.parametrize("output_format", ["json", "sarif"])
    def test_invalid_config_rule_keeps_structured_stdout_empty(
        self, tmp_path: Path, output_format: str
    ) -> None:
        """Configuration diagnostics should not corrupt structured output."""
        config_file = tmp_path / ".proseprobe.toml"
        config_file.write_text('[tool.proseprobe]\nselect = ["X999"]\n')
        test_file = tmp_path / "clean.md"
        test_file.write_text("Clean content.")

        result = run_cli(
            "check",
            "--config",
            str(config_file),
            "--format",
            output_format,
            str(test_file),
        )

        assert result.exit_code == 2
        assert result.stdout == ""
        assert str(config_file) in result.stderr
        assert "unknown rule reference" in result.stderr

    def test_watch_rejects_invalid_config_before_loop(self, tmp_path: Path) -> None:
        """Watch should share check's configuration failure semantics."""
        config_file = tmp_path / ".proseprobe.toml"
        config_file.write_text('[tool.proseprobe]\nignore = ["X999"]\n')
        test_file = tmp_path / "clean.md"
        test_file.write_text("Clean content.")

        result = run_cli(
            "watch", "--config", str(config_file), str(test_file), "--no-clear"
        )

        assert result.exit_code == 2
        assert result.stdout == ""
        assert "Configuration error" in result.stderr

    def test_lowercase_severity_override_changes_effective_rule(
        self, tmp_path: Path
    ) -> None:
        """Normalized override IDs should be applied during rule construction."""
        config_file = tmp_path / ".proseprobe.toml"
        config_file.write_text(
            '[tool.proseprobe]\nminimum_severity = "warning"\nselect = ["v003"]\n\n'
            '[tool.proseprobe.severity]\nv003 = "warning"\n'
        )
        test_file = tmp_path / "doc.md"
        test_file.write_text("As of my last update, this was accurate.")

        result = run_cli("check", "--config", str(config_file), str(test_file))

        assert result.exit_code == 1
        assert "V003" in result.stdout
        assert "[warning]" in result.stdout

    def test_lowercase_per_file_ignore_suppresses_rule(self, tmp_path: Path) -> None:
        """Normalized per-file IDs should affect rule selection."""
        config_file = tmp_path / ".proseprobe.toml"
        config_file.write_text(
            '[tool.proseprobe]\nselect = ["v001"]\n\n'
            "[[tool.proseprobe.per-file-ignores]]\n"
            'pattern = "doc.md"\nignore = ["v001"]\n'
        )
        test_file = tmp_path / "doc.md"
        test_file.write_text("This delves into the topic.")

        result = run_cli("check", "--config", str(config_file), str(test_file))

        assert result.exit_code == 0
        assert "V001" not in result.stdout

    @pytest.mark.parametrize("output_format", ["json", "jsonl"])
    @pytest.mark.parametrize(
        ("directive", "detail"),
        [
            ("<!-- proseprobe-ignore-next-line V999 -->", "unknown"),
            ("<!-- proseprobe-ignore-next-line V001, -->", "malformed"),
        ],
    )
    def test_invalid_inline_suppression_returns_config_error(
        self,
        tmp_path: Path,
        directive: str,
        detail: str,
        output_format: str,
    ) -> None:
        """Directive errors use configuration exit semantics and stderr."""
        test_file = tmp_path / "invalid.md"
        test_file.write_text(f"Intro\n{directive}\nThis delves.\n")

        result = run_cli(
            "check",
            str(test_file),
            "--format",
            output_format,
            "--select",
            "V001",
        )

        assert result.exit_code == 2
        assert result.stdout == ""
        assert "Configuration error" in result.stderr
        assert f"{test_file}: line 2: {detail}" in result.stderr
        assert "Traceback" not in result.stderr

    @pytest.mark.parametrize("output_format", ["text", "json", "jsonl", "sarif"])
    def test_invalid_utf8_file_returns_internal_error(
        self, tmp_path: Path, output_format: str
    ) -> None:
        """Undecodable files should be reported without tracebacks."""
        test_file = tmp_path / "invalid.md"
        test_file.write_bytes(b"\xff")

        result = run_cli("check", str(test_file), "--format", output_format)

        assert result.exit_code == 3
        assert result.stdout == ""
        assert "Could not read file" in result.stderr
        assert str(test_file) in result.stderr
        assert "Traceback" not in result.stderr


class TestCliExitSemantics:
    """Tests for exit-code and quiet-output behavior."""

    def test_info_only_issues_do_not_fail(self, tmp_path: Path) -> None:
        """Info-only findings should be displayed without failing the process."""
        test_file = tmp_path / "doc.md"
        test_file.write_text("This not only improves speed but also reliability.")

        result = run_cli(
            "check", "--select", "S002", "--severity", "info", str(test_file)
        )

        assert result.exit_code == 0
        assert "S002" in result.stdout

    def test_json_info_only_findings_exit_zero(self, tmp_path: Path) -> None:
        """Info-only JSON findings should be reported without failing."""
        test_file = tmp_path / "doc.md"
        test_file.write_text("This not only improves speed but also reliability.")

        result = run_cli(
            "check",
            "--select",
            "S002",
            "--severity",
            "info",
            "--format",
            "json",
            str(test_file),
        )

        assert result.exit_code == 0
        assert result.stderr == ""
        data = json.loads(result.stdout)
        assert data["schema_version"] == 1
        assert data["summary"] == {
            "total_issues": 1,
            "files_checked": 1,
            "errors": 0,
            "warnings": 0,
            "info": 1,
        }
        assert data["files"][0]["issues"][0]["rule_id"] == "S002"

    def test_jsonl_info_only_findings_exit_zero(self, tmp_path: Path) -> None:
        """Info-only JSONL findings are records without process failure."""
        test_file = tmp_path / "doc.md"
        test_file.write_text("This not only improves speed but also reliability.")

        result = run_cli(
            "check",
            "--select",
            "S002",
            "--severity",
            "info",
            "--format",
            "jsonl",
            str(test_file),
        )

        assert result.exit_code == 0
        assert result.stderr == ""
        record = json.loads(result.stdout)
        assert record["rule_id"] == "S002"
        assert record["severity"] == "info"

    def test_warning_issues_fail(self, tmp_path: Path) -> None:
        """Warnings should still make the process fail."""
        test_file = tmp_path / "doc.md"
        test_file.write_text("Let us delve into this topic.")

        result = run_cli("check", "--select", "V001", str(test_file))

        assert result.exit_code == 1
        assert "V001" in result.stdout

    def test_quiet_outputs_error_issues(self, tmp_path: Path) -> None:
        """Quiet mode should print error findings and suppress non-errors."""
        config_file = tmp_path / ".proseprobe.toml"
        config_file.write_text('[tool.proseprobe.severity]\nV001 = "error"\n')
        test_file = tmp_path / "doc.md"
        test_file.write_text("Let us delve into this topic.\n")

        result = run_cli(
            "check", "--config", str(config_file), "--quiet", str(test_file)
        )

        assert result.exit_code == 1
        assert "V001" in result.stdout
        assert "[error]" in result.stdout

    def test_quiet_suppresses_warning_issues(self, tmp_path: Path) -> None:
        """Quiet mode should leave exit status intact but hide warning findings."""
        test_file = tmp_path / "doc.md"
        test_file.write_text("Let us delve into this topic.")

        result = run_cli("check", "--quiet", str(test_file))

        assert result.exit_code == 1
        assert result.stdout == ""


@pytest.mark.parametrize("version", [1, 2])
def test_advice_change_preserves_only_source_bound_baseline_identity(
    tmp_path: Path, version: int
) -> None:
    """Opaque legacy message hashes become stale when diagnostic advice changes."""
    from proseprobe.core.baseline import Baseline
    from proseprobe.rules.base import Issue

    source = tmp_path / "doc.md"
    content = "This delves into topics."
    source.write_text(content)
    historical = Issue(
        "V001",
        "Overused word: 'delves' → consider 'explore'",
        1,
        6,
        end_column=12,
        suggestion="explore",
    )
    baseline = Baseline(tmp_path / "baseline.json")
    if version == 1:
        fingerprint = baseline._compute_legacy_fingerprint(
            historical, source, content, tmp_path
        )
        baseline.baseline_path.write_text(
            json.dumps({"version": "1.0", "fingerprints": [fingerprint]})
        )
    else:
        baseline.add_issue(historical, source, content, tmp_path)
        baseline.save()
    checked = run_cli(
        "check",
        str(source),
        "--select",
        "V001",
        "--baseline",
        str(baseline.baseline_path),
    )
    compared = run_cli(
        "baseline",
        "summary",
        str(source),
        "--select",
        "V001",
        "--baseline",
        str(baseline.baseline_path),
    )
    assert checked.exit_code == (1 if version == 1 else 0)
    assert "Active: " + str(version - 1) in compared.stdout
    assert "Stale: " + str(2 - version) in compared.stdout
    assert "New: " + str(2 - version) in compared.stdout


def test_explicit_docstring_parameter_kind_conflict_cli() -> None:
    source = (
        'def ordinary(args):\n    """:param *args: Input."""\n'
        'def variadic(*args):\n    """:param *args: Values."""\n'
    )

    result = run_cli(
        "check",
        "-",
        "--filename",
        "signature.py",
        "--select",
        "C009",
        "--severity",
        "info",
        "--format",
        "jsonl",
        stdin=source,
    )

    assert result.exit_code == 0
    assert result.stderr == ""
    [record] = [json.loads(line) for line in result.stdout.splitlines()]
    assert record["rule_id"] == "C009"
    assert record["path"] == "signature.py"
    assert record["severity"] == "info"
    assert record["confidence"] == "high"
    assert record["line"] == 2
    assert "variadic positional" in record["message"]
    line = source.splitlines()[1]
    assert line[record["column"] - 1 : record["end_column"] - 1] == "args"


def test_show_config_reports_explicit_local_link_context(tmp_path: Path) -> None:
    project = tmp_path / "project"
    project.mkdir()
    config_path = tmp_path / "config.toml"
    config_path.write_text(
        'local_links = true\nproject_root = "project"\n'
        'local_link_exclude = ["generated/**"]\n'
    )
    file = project / "index.md"
    file.write_text("Documentation.\n")

    result = run_cli("check", str(file), "--config", str(config_path), "--show-config")

    assert result.exit_code == 0
    assert result.stderr == ""
    assert "Local links: True" in result.stdout
    assert f"Project root: {project.resolve()}" in result.stdout
    assert "Local link exclude: ['generated/**']" in result.stdout


@pytest.mark.parametrize("output_format", ["jsonl", "sarif"])
def test_local_links_explicit_config_reports_source_span_and_suppression(
    tmp_path: Path, output_format: str
) -> None:
    config_path = tmp_path / "config.toml"
    config_path.write_text('local_links = true\nproject_root = "."\n')
    source = (
        "<!-- proseprobe-ignore-next-line M012 -->\n[Suppressed](setup.md)\n"
        "[Missing](other.md)\n"
    )
    file = tmp_path / "index.md"
    file.write_text(source)

    result = run_cli(
        "check",
        str(file),
        "--config",
        str(config_path),
        "--select",
        "M012",
        "--severity",
        "info",
        "--format",
        output_format,
    )

    assert result.exit_code == 0
    assert result.stderr == ""
    if output_format == "jsonl":
        [record] = [json.loads(line) for line in result.stdout.splitlines()]
        assert record["rule_id"] == "M012"
        assert record["path"] == str(file)
        assert record["confidence"] == "medium"
        assert (record["line"], record["column"], record["end_column"]) == (3, 11, 19)
    else:
        run = json.loads(result.stdout)["runs"][0]
        [finding] = run["results"]
        assert finding["ruleId"] == "M012"
        assert finding["rank"] == 50.0
        assert finding["properties"]["confidence"] == "medium"
        location = finding["locations"][0]["physicalLocation"]
        assert location["artifactLocation"]["uri"] == str(file)
        assert location["region"] == {
            "startLine": 3,
            "startColumn": 11,
            "endLine": 3,
            "endColumn": 19,
        }


def test_local_links_disabled_setting_wins_over_severity_override(
    tmp_path: Path,
) -> None:
    config_path = tmp_path / "config.toml"
    config_path.write_text('[severity]\nM012 = "error"\n')
    file = tmp_path / "index.md"
    file.write_text("[Missing](setup.md)\n")

    result = run_cli(
        "check",
        str(file),
        "--config",
        str(config_path),
        "--select",
        "M012",
        "--severity",
        "info",
        "--format",
        "jsonl",
    )

    assert result.exit_code == 0
    assert result.stdout == result.stderr == ""


def test_local_links_stdin_requires_absolute_virtual_filename(tmp_path: Path) -> None:
    config_path = tmp_path / "config.toml"
    config_path.write_text('local_links = true\nproject_root = "."\n')
    options = (
        "--config",
        str(config_path),
        "--select",
        "M012",
        "--severity",
        "info",
        "--format",
        "jsonl",
    )
    source = "[Missing](setup.md)\n"

    relative = run_cli("check", "-", "--filename", "virtual.md", *options, stdin=source)
    absolute = run_cli(
        "check", "-", "--filename", str(tmp_path / "virtual.md"), *options, stdin=source
    )

    assert relative.exit_code == absolute.exit_code == 0
    assert relative.stdout == relative.stderr == absolute.stderr == ""
    [record] = [json.loads(line) for line in absolute.stdout.splitlines()]
    assert record["rule_id"] == "M012"
    assert record["path"] == str(tmp_path / "virtual.md")


def test_local_link_baseline_retains_only_reviewed_destination(tmp_path: Path) -> None:
    config_path = tmp_path / "config.toml"
    config_path.write_text('local_links = true\nproject_root = "."\n')
    file = tmp_path / "index.md"
    file.write_text("[Missing](setup.md)\n")
    baseline = tmp_path / "baseline.json"
    options = (
        "--config",
        str(config_path),
        "--select",
        "M012",
        "--severity",
        "info",
        "--baseline",
        str(baseline),
    )

    generated = run_cli("check", str(file), *options, "--generate-baseline")
    hidden = run_cli("check", str(file), *options, "--format", "jsonl")
    file.write_text("[Missing](other.md)\n")
    changed = run_cli("check", str(file), *options, "--format", "jsonl")

    assert generated.exit_code == hidden.exit_code == changed.exit_code == 0
    assert hidden.stdout == hidden.stderr == changed.stderr == ""
    [record] = [json.loads(line) for line in changed.stdout.splitlines()]
    assert record["rule_id"] == "M012"
    assert "other.md" in record["message"]


@pytest.mark.parametrize("newline", ["\n", "\r\n", "\r"])
def test_baseline_tracks_physical_lines_after_unicode_separator(
    tmp_path: Path, newline: str
) -> None:
    path = tmp_path / "a.md"
    base = tmp_path / "base.json"
    args = (
        str(path),
        "--profile",
        "general",
        "--select",
        "V001",
        "--baseline",
        str(base),
    )
    prefix = "one\u2028two" + newline
    path.write_bytes((prefix + "Delve.").encode())
    assert run_cli("baseline", "create", *args).exit_code == 0
    assert json.loads(base.read_text())["entries"][0]["match"] == "delve"
    path.write_bytes((newline + prefix + "Delve." + newline).encode())
    assert run_cli("check", *args).exit_code == 0
    path.write_bytes((prefix + "Meticulous.").encode())
    result = run_cli("check", *args, "--format", "jsonl")
    assert result.exit_code == 1
    assert json.loads(result.stdout)["line"] == 2
    summary = run_cli("baseline", "summary", *args)
    assert "Stale: 1" in summary.stdout
    assert "New: 1" in summary.stdout


@pytest.mark.parametrize(
    "action", ["filter", "generate", "create", "update", "summary", "prune"]
)
@pytest.mark.parametrize("replacement", [b"Meticulous.", None, b"\xff", "denied"])
def test_baseline_rejects_source_drift_and_reread_errors(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    action: str,
    replacement: bytes | str | None,
) -> None:
    path = tmp_path / "draft.md"
    path.write_text("Delve.")
    base = tmp_path / "base.json"
    original = b'{"version":2,"entries":[]}\n'
    base.write_bytes(original)
    read = Path.read_text
    reads = 0

    def change_after_scan(self: Path, *args, **kwargs):
        nonlocal reads
        if self == path:
            reads += 1
            if reads == 2:
                if replacement is None:
                    path.unlink()
                elif isinstance(replacement, str):
                    raise PermissionError(replacement)
                else:
                    path.write_bytes(replacement)
        return read(self, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", change_after_scan)
    commands = {
        "filter": ("check", "--format", "jsonl"),
        "generate": ("check", "--generate-baseline"),
    }
    result = run_cli(
        *commands.get(action, ("baseline", action)), str(path), "--baseline", str(base)
    )
    assert result.exit_code == 3
    assert str(path) in result.stderr
    assert "Traceback" not in result.stderr
    assert result.stdout == ""
    assert base.read_bytes() == original


@pytest.mark.parametrize("output_format", ["text", "json", "jsonl", "sarif"])
def test_invalid_utf8_and_config_exit_codes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, output_format: str
) -> None:
    monkeypatch.chdir(tmp_path)
    project = tmp_path / "pyproject.toml"
    project.write_text("[tool.proseprobe]\n")
    file = tmp_path / "a.md"
    file.write_bytes(b"\xff")
    options = ("--format", output_format)
    stdin_result = subprocess.run(
        [
            sys.executable,
            "-m",
            "proseprobe",
            "check",
            "-",
            "--filename",
            "a.md",
            *options,
        ],
        input=b"\xff",
        capture_output=True,
        env={**os.environ, "PYTHONIOENCODING": "utf-8:surrogateescape"},
        check=False,
    )
    assert stdin_result.returncode == 3
    assert stdin_result.stdout == b""
    assert b"standard input" in stdin_result.stderr
    assert b"utf-8" in stdin_result.stderr
    assert b"Traceback" not in stdin_result.stderr

    file_error = run_cli("check", "a.md", *options)
    assert file_error.exit_code == 3
    assert file_error.stdout == ""
    assert "a.md" in file_error.stderr
    assert "utf-8" in file_error.stderr

    for content in (
        b'[tool]\nproseprobe = "general"',
        b"\xff",
        b'[tool.proseprobe]\ninclude = ["/docs/*.md"]',
        b'[tool.proseprobe]\ninclude = ["**.md"]',
        b'[tool.proseprobe]\ninclude = ["\\u0000"]',
        b'[tool.proseprobe]\nproject_root = "\\u0000"',
    ):
        project.write_bytes(content)
        result = run_cli("check", ".", *options)
        assert result.exit_code == 2
        assert result.stdout == ""
        assert "Configuration error" in result.stderr
        assert "pyproject.toml" in result.stderr
        assert "Traceback" not in result.stderr


def test_stdin_uses_utf8_and_file_newlines_independent_of_text_stream_encoding(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".proseprobe.toml").write_text("")
    source = "Café\r\né Delve.\rDelve.".encode()
    (tmp_path / "a.md").write_bytes(source)
    options = ("--select", "V001", "--format", "jsonl")
    expected = run_cli("check", "a.md", *options)
    assert expected.exit_code == 1
    with (
        io.TextIOWrapper(io.BytesIO(source), encoding="latin-1", newline="") as stream,
        patch.object(sys, "stdin", stream),
    ):
        result = run_cli("check", "-", "--filename", "a.md", *options)
    assert result == expected
    assert (
        run_cli("check", "-", "--filename", "a.md", *options, stdin=source.decode())
        == expected
    )


def test_show_config_lists_default_vocabulary_and_thresholds(tmp_path: Path) -> None:
    path = tmp_path / "settings.toml"
    path.write_text("")
    result = run_cli("check", "--config", str(path), "--show-config", str(tmp_path))
    assert result.exit_code == 0
    assert "vocabulary.allowed: []" in result.stdout
    assert "vocabulary.additional: []" in result.stdout
    assert (
        "vocabulary.allowed_phrases: ['all notable changes', 'critical issue']"
        in result.stdout
    )
    for name, value in asdict(Config().thresholds).items():
        assert f"thresholds.{name}: {value}\n" in result.stdout


def test_show_config_reflects_scanned_vocabulary_and_thresholds(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    path = tmp_path / ".proseprobe.toml"
    path.write_text(
        'minimum_severity = "error"\nmin_confidence = "high"\n'
        '[vocabulary]\nallowed = ["DELVE", "delve"]\n'
        'additional = ["Delve", "Widget", "widget"]\n'
        'allowed_phrases = ["Special Case"]\n'
        "[thresholds]\nrule_of_three = 42\n"
        '[severity]\nv001 = "error"\n'
        '[[per-file-ignores]]\npattern = "muted.md"\nignore = ["v001"]\n'
    )
    draft = tmp_path / "draft.md"
    triad = "One, two, and three.\n"
    draft.write_text("Delve. Widget.\nSpecial case widget.\n" + triad * 42)
    (tmp_path / "muted.md").write_text("Widget.\n")
    options = (
        "check",
        ".",
        "--profile",
        "general",
        "--select",
        "V001,S001",
        "--format",
        "jsonl",
    )
    result = run_cli(*options, "--show-config")
    assert result.exit_code == 0
    assert f"Config file: {path.resolve()}" in result.stdout
    assert "Minimum severity: info" in result.stdout
    assert "Minimum confidence: medium" in result.stdout
    assert "Severity overrides: {'V001': 'error'}" in result.stdout
    assert (
        "Per-file ignores: [{'pattern': 'muted.md', 'ignore': ['V001']}]"
        in result.stdout
    )
    assert "vocabulary.allowed: ['delve']" in result.stdout
    assert "vocabulary.additional: ['widget']" in result.stdout
    assert "vocabulary.allowed_phrases: ['special case']" in result.stdout
    assert "thresholds.rule_of_three: 42" in result.stdout

    scan = run_cli(*options)
    assert scan.exit_code == 1
    [issue] = [json.loads(line) for line in scan.stdout.splitlines()]
    assert issue["severity"] == "error"
    assert issue["path"] == "draft.md"
    assert (issue["line"], issue["column"]) == (1, 8)
    draft.write_text(triad * 43)
    scan = run_cli(*options)
    assert scan.exit_code == 0
    assert [json.loads(line)["rule_id"] for line in scan.stdout.splitlines()] == [
        "S001"
    ] * 43


@pytest.mark.parametrize(
    ("name", "prefix"), [("wrapped.md", "> "), ("wrapped.py", "# ")]
)
@pytest.mark.parametrize("format_name", ["json", "jsonl", "sarif"])
def test_wrapped_unicode_region_agrees_on_disk_and_stdin(
    tmp_path: Path, name: str, prefix: str, format_name: str
) -> None:
    path = tmp_path / name
    source = f"{prefix}Café 🍐 I hope\n{prefix}this helps."
    path.write_text(source)
    options = ("--format", format_name, "--select", "V002")
    disk = run_cli("check", str(path), *options)
    stream = run_cli("check", "-", "--filename", str(path), *options, stdin=source)
    assert disk == stream
    assert disk.exit_code == 1
    payload = json.loads(disk.stdout)
    if format_name == "sarif":
        [result] = payload["runs"][0]["results"]
        region = result["locations"][0]["physicalLocation"]["region"]
        actual = tuple(
            region[k] for k in ("startLine", "startColumn", "endLine", "endColumn")
        )
    else:
        record = payload if format_name == "jsonl" else payload["files"][0]["issues"][0]
        actual = tuple(record[k] for k in ("line", "column", "end_line", "end_column"))
    assert actual == (1, source.index("I hope") + 1, 2, len(prefix + "this helps") + 1)


def test_parallel_policy_matches_serial_with_suppressions_and_baseline(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".proseprobe.toml").write_text(
        'profile="general"\nminimum_severity="error"\nmin_confidence="high"\n'
        '[severity]\nV001="error"\nV002="error"\n'
    )
    Path("a.md").write_text("Delve.\n")
    Path("b.md").write_text(
        "<!-- proseprobe-ignore-next-line V001 -->\nDelve.\nI hope this helps.\n"
    )
    base = ("--baseline", "base.json")
    assert run_cli("baseline", "create", ".", *base).exit_code == 0
    Path("a.md").write_text("Delve.\nMeticulous.\n")
    Path("c.py").write_text("# Delve.\n")
    options = ("--format", "jsonl", *base)
    paths = ("a.md", "b.md", "c.py")
    serial = [run_cli("check", path, *options) for path in paths]
    directory = run_cli("check", ".", *options)
    reverse = run_cli("check", *reversed(paths), *options)
    assert directory == reverse
    assert directory.exit_code == 1
    assert [result.exit_code for result in serial] == [1, 0, 1]
    assert directory.stdout == "".join(result.stdout for result in serial)
    records = [json.loads(line) for line in directory.stdout.splitlines()]
    assert [(r["path"], r["line"], r["rule_id"], r["severity"]) for r in records] == [
        ("a.md", 2, "V001", "error"),
        ("c.py", 1, "V001", "error"),
    ]


def test_inaccessible_glob_match_is_reported_and_retried(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    draft = tmp_path / "a.md"
    draft.write_text("Delve.")
    blocked = tmp_path / "b.md"
    blocked.write_text("Delve.")
    real_stat = Path.stat
    attempts = []

    def stat(path: Path, **kwargs: bool) -> os.stat_result:
        if path == blocked and not attempts:
            raise PermissionError("denied")
        return real_stat(path, **kwargs)

    def stop_after_retry(interval: float) -> None:
        attempts.append(interval)
        if len(attempts) == 2:
            raise KeyboardInterrupt

    monkeypatch.setattr(Path, "stat", stat)
    monkeypatch.setattr("proseprobe.cli.time.sleep", stop_after_retry)
    options = (str(tmp_path), "--select", "V001")
    scan = run_cli("check", *options, "--format", "jsonl")
    assert scan.exit_code == 3
    assert not scan.stdout
    assert "b.md" in scan.stderr
    watch = run_cli("watch", *options, "--no-clear")
    assert "b.md" in watch.stderr
    assert watch.stdout.count("Checking 2 changed file(s)") == 1
    assert "No issues found!" not in watch.stdout


def test_dangling_glob_match_is_a_read_error(tmp_path: Path) -> None:
    (tmp_path / "draft.md").symlink_to(tmp_path / "missing")
    result = run_cli("check", str(tmp_path), "--format", "json")
    assert result.exit_code == 3
    assert not result.stdout
    assert "draft.md" in result.stderr
