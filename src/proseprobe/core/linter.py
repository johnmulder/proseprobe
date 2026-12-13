"""Main linting orchestrator."""

import fnmatch
import hashlib
import os
import stat
import subprocess
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from proseprobe.config import Config, ConfigError, validate_project_context
from proseprobe.parsers.prose import iter_inline_suppressions
from proseprobe.rules.base import Issue, Rule

if TYPE_CHECKING:
    from proseprobe.rules.markup import LocalMarkdownLinkRule

__all__ = ["LintReadError", "LintResults", "Linter"]

# Registry mapping rule ``applies_to`` tags to file-type predicates.
# To support a new file type, append a (tag, checker) tuple here.
_FILE_TYPE_CHECKERS: list[tuple[str, Callable[[Path], bool]]] = [
    ("markdown", lambda p: p.name.lower().endswith((".md", ".mdx", ".markdown"))),
    ("python", lambda p: p.suffix.lower() == ".py"),
]


# ---------------------------------------------------------------------------
# File discovery (single responsibility: find files matching config patterns)
# ---------------------------------------------------------------------------


class LintReadError(OSError):
    """Raised when a file cannot be read for linting."""

    def __init__(self, path: Path, message: str) -> None:
        super().__init__(f"{path}: {message}")
        self.path = path
        self.message = message


@dataclass
class LintResults:
    """Lint issues plus scan metadata."""

    issues_by_file: dict[Path, list[Issue]]
    files_checked: int = 0
    source_hashes: dict[Path, bytes] | None = None


class FileDiscovery:
    """Resolve paths into files matching include/exclude patterns."""

    def __init__(
        self,
        include: list[str],
        exclude: list[str],
    ) -> None:
        self._include = include
        self._exclude = exclude

    def discover(self, paths: list[Path]) -> list[Path]:
        """Discover files to lint from paths.

        Args:
            paths: List of files or directories.

        Returns:
            List of files matching include/exclude patterns.
        """
        files: list[Path] = []
        explicit_files: set[Path] = set()
        roots: list[Path] = []
        for path in paths:
            if path.is_file():
                files.append(path)
                explicit_files.add(path)
                roots.append(path.parent)
            elif path.is_dir():
                roots.append(path)
                for pattern in self._include:
                    files.extend(path.rglob(pattern))

        # De-duplicate while preserving order
        files = list(dict.fromkeys(files))

        files = [file for file in files if not self._is_excluded(file, roots)]
        ignored = self._gitignored(
            [file for file in files if file not in explicit_files], roots
        )
        matches = []
        for file in files:
            if file in ignored:
                continue
            try:
                if file in explicit_files or stat.S_ISREG(file.stat().st_mode):
                    matches.append(file)
            except OSError as exc:
                raise LintReadError(file, str(exc)) from exc
        return matches

    def _is_excluded(self, file: Path, roots: list[Path]) -> bool:
        """Check if a file should be excluded."""
        rel_candidates: list[Path] = []
        for root in roots:
            try:
                rel_candidates.append(file.relative_to(root))
            except ValueError:
                continue

        for raw_pattern in self._exclude:
            pattern = raw_pattern.strip()
            if not pattern:
                continue

            anchored = pattern.startswith("/")
            # Treat directory patterns as recursive globs
            if pattern.endswith("/"):
                pattern = pattern + "**"
            if pattern.endswith("/**"):
                pattern = pattern + "/*"
            if anchored:
                pattern = pattern.lstrip("/")
            elif not pattern.startswith("**/"):
                pattern = f"**/{pattern}"

            candidates = rel_candidates if anchored else [*rel_candidates, file]
            if self._match_pattern_any(candidates, pattern):
                return True

        return False

    @staticmethod
    def _match_pattern_any(candidates: list[Path], pattern: str) -> bool:
        """Match a glob pattern against multiple candidates."""
        pattern_parts = Path(pattern).parts
        for candidate in candidates:
            parts = candidate.parts
            # Track how many path components the pattern has matched.
            positions = {0}
            for part in pattern_parts:
                if part == "**":
                    positions = set(range(min(positions), len(parts) + 1))
                else:
                    positions = {
                        index + 1
                        for index in positions
                        if index < len(parts) and fnmatch.fnmatch(parts[index], part)
                    }
                if not positions:
                    break
            if len(parts) in positions:
                return True
        return False

    @staticmethod
    def _gitignored(files: list[Path], roots: list[Path]) -> set[Path]:
        """Ask Git which discovered files are ignored."""
        ignored: set[Path] = set()
        for root in roots:
            candidates = [
                file for file in files if file == root or root in file.parents
            ]
            if not candidates:
                continue
            absolute_candidates = [file.absolute() for file in candidates]
            try:
                result = subprocess.run(  # noqa: S603 - invoke installed Git
                    [  # noqa: S607 - resolve Git through PATH
                        "git",
                        "-C",
                        str(root),
                        "check-ignore",
                        "--stdin",
                        "-z",
                        "--no-index",
                    ],
                    input="\0".join(str(file) for file in absolute_candidates) + "\0",
                    capture_output=True,
                    text=True,
                    check=False,
                )
            except OSError:
                continue
            absolute_ignored = {
                Path(path) for path in result.stdout.split("\0") if path
            }
            ignored.update(
                file
                for file, absolute in zip(candidates, absolute_candidates, strict=True)
                if absolute in absolute_ignored
            )
        return ignored


# ---------------------------------------------------------------------------
# Linter (single responsibility: register rules and run them on files)
# ---------------------------------------------------------------------------


class Linter:
    """Orchestrates rule execution across discovered files."""

    def __init__(self, config: Config, valid_rule_ids: set[str] | None = None) -> None:
        """Initialize linter with configuration.

        Args:
            config: Linter configuration.
            valid_rule_ids: Complete rule registry for directive validation.
        """
        validate_project_context(config)
        self.config = config
        self._rules: list[Rule] = []
        self._valid_rule_ids = {
            rule_id.upper() for rule_id in (valid_rule_ids or set())
        }
        self._discovery = FileDiscovery(config.include, config.exclude)

    def register_rule(self, rule: Rule) -> None:
        """Register a rule for linting.

        Args:
            rule: Rule instance to register.
        """
        self._rules.append(rule)
        self._valid_rule_ids.add(rule.id.upper())

    def discover_files(self, paths: list[Path]) -> list[Path]:
        """Discover files to lint from paths.

        Args:
            paths: List of files or directories.

        Returns:
            List of files matching include/exclude patterns.
        """
        return self._discovery.discover(paths)

    def check_file(self, path: Path) -> list[Issue]:
        """Read and check a single file for issues."""
        return self._scan_file(path)[0]

    def _scan_file(self, path: Path) -> tuple[list[Issue], str]:
        try:
            content = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            raise LintReadError(path, str(exc)) from exc
        return self._check_content(content, path, source_path=path.absolute()), content

    def check_content(self, content: str, path: Path) -> list[Issue]:
        """Check in-memory content using a path for file-specific policy."""
        return self._check_content(content, path)

    def _project_rules(self) -> list["LocalMarkdownLinkRule"]:
        if not self.config.local_links:
            return []
        from proseprobe.rules.markup import LocalMarkdownLinkRule

        return [rule for rule in self._rules if isinstance(rule, LocalMarkdownLinkRule)]

    def _check_content(
        self, content: str, path: Path, *, source_path: Path | None = None
    ) -> list[Issue]:
        issues: list[Issue] = []
        project_rules = self._project_rules()

        for rule in self._rules:
            if self._rule_enabled(rule, path):
                filename = (
                    source_path if rule in project_rules and source_path else path
                )
                issues.extend(rule.check(content, str(filename)))

        return self._apply_inline_suppressions(issues, content, path)

    def _apply_inline_suppressions(
        self, issues: list[Issue], content: str, path: Path
    ) -> list[Issue]:
        """Validate line directives and remove their matching issues."""
        try:
            directives = iter_inline_suppressions(content, str(path))
        except ValueError as exc:
            raise ConfigError(path, str(exc)) from exc
        if not directives:
            return issues

        valid_tokens = self._valid_rule_ids | {
            rule_id[0] for rule_id in self._valid_rule_ids
        }
        ignored_by_line: dict[int, set[str]] = {}
        for directive_line, target_line, raw_tokens in directives:
            tokens = {token.strip().upper() for token in raw_tokens.split(",")}
            unknown = sorted(tokens - valid_tokens)
            if unknown:
                joined = ", ".join(unknown)
                raise ConfigError(
                    path,
                    f"line {directive_line}: unknown inline suppression token: {joined}",
                )
            ignored_by_line.setdefault(target_line, set()).update(tokens)

        return [
            issue
            for issue in issues
            if issue.rule_id not in ignored_by_line.get(issue.line, set())
            and issue.rule_id[0] not in ignored_by_line.get(issue.line, set())
        ]

    def check(self, paths: list[Path], *, verify_sources: bool = False) -> LintResults:
        """Check multiple paths for issues.

        Args:
            paths: Files or directories to check.
            verify_sources: Retain digests to verify baseline rereads.

        Returns:
            Results containing issues by file and the number of files checked.
        """
        return self.check_discovered(
            self.discover_files(paths), verify_sources=verify_sources
        )

    def check_discovered(
        self, files: list[Path], *, verify_sources: bool = False
    ) -> LintResults:
        """Scan a batch from discover_files without changing its scan roots."""
        if not files:
            return LintResults({}, files_checked=0)

        worker_count = min(32, (os.cpu_count() or 1) + 4)

        def scan(path: Path) -> tuple[Path, list[Issue], bytes]:
            if not verify_sources:
                return path, self.check_file(path), b""
            issues, text = self._scan_file(path)
            return (
                path,
                issues,
                hashlib.sha256(text.encode()).digest() if issues else b"",
            )

        project_rules = self._project_rules()
        for rule in project_rules:
            rule.begin_scan()
        try:
            if len(files) > 1 and worker_count > 1:
                with ThreadPoolExecutor(
                    max_workers=min(worker_count, len(files))
                ) as pool:
                    file_results = list(pool.map(scan, files))
            else:
                file_results = [scan(file) for file in files]
        finally:
            for rule in project_rules:
                rule.end_scan()

        file_results.sort(key=lambda item: str(item[0]))
        issues_by_file = {path: issues for path, issues, _ in file_results if issues}
        hashes = None
        if verify_sources:
            hashes = {path: digest for path, _, digest in file_results if digest}
        return LintResults(
            issues_by_file, files_checked=len(files), source_hashes=hashes
        )

    def _rule_enabled(self, rule: Rule, path: Path) -> bool:
        """Check if a rule is enabled for a file.

        Args:
            rule: Rule to check.
            path: File path.

        Returns:
            True if rule should run on file.
        """
        if not self._rule_applies_to_file(rule, path):
            return False

        prefix = rule.id[0]  # V, S, T, etc.
        if prefix not in self.config.select and rule.id not in self.config.select:
            return False

        # Check per-file ignores
        for per_file in self.config.per_file_ignores:
            pattern_matches = fnmatch.fnmatch(
                path.name, per_file.pattern
            ) or fnmatch.fnmatch(str(path), per_file.pattern)
            if pattern_matches and (
                rule.id in per_file.ignore or prefix in per_file.ignore
            ):
                return False

        # Check global ignore
        return rule.id not in self.config.ignore and prefix not in self.config.ignore

    def _rule_applies_to_file(self, rule: Rule, path: Path) -> bool:
        """Check if a rule applies to the file type."""
        applies = rule.applies_to
        if "any" in applies:
            return True
        return any(
            checker(path) for tag, checker in _FILE_TYPE_CHECKERS if tag in applies
        )
