"""Structural detection rules (S001-S022, S025, S028, and S029)."""

import re
from itertools import groupby, pairwise
from typing import ClassVar

from proseprobe.data.patterns import (
    ANECDOTE_EVIDENCE_PATTERNS,
    CHALLENGE_CONCLUSION_PATTERNS,
    CITATION_NAME_DROP_PATTERN,
    INLINE_HEADER_LIST_PATTERN,
    LISTICLE_PROSE_PATTERNS,
    NEGATIVE_PARALLELISM_PATTERNS,
    PARTICIPLE_CHAIN_PATTERNS,
    RULE_OF_THREE_PATTERNS,
    SIGNIFICANCE_PATTERNS,
    SLIDE_DECK_BUZZWORDS,
)
from proseprobe.data.phrases import (
    ALIGNMENT_RITUAL_PHRASES,
    CORPORATE_EUPHEMISM_PHRASES,
    FRACTAL_SUMMARY_PHRASES,
    SIGNPOSTED_CONCLUSION_PHRASES,
)
from proseprobe.parsers.markdown import (
    MarkdownSection,
    _get_cached_parser,
    is_example_line,
    is_markdown_file,
)
from proseprobe.parsers.prose import (
    ProseSentence,
    iter_prose_block_lines,
    iter_prose_blocks,
    iter_prose_scopes,
    iter_prose_sentences,
    matches_source_line,
)
from proseprobe.rules._phrases import (
    iter_prose_regex_matches,
    longest_literal_phrase_issues,
)
from proseprobe.rules.base import Confidence, Issue, Rule, Severity


class RuleOfThreeRule(Rule):
    """S001: Detect excessive triadic patterns."""

    id = "S001"
    name = "Rule of Three"
    description = "Detects excessive 'X, Y, and Z' patterns"
    severity = Severity.INFO
    config_key = "thresholds.rule_of_three"
    applies_to: ClassVar[set[str]] = {"markdown", "python"}
    content_scope = "prose"

    def __init__(self, threshold: int = 3) -> None:
        """Initialize rule with configurable threshold.

        Args:
            threshold: Flag if more than N triads in content.
        """
        super().__init__()
        self._threshold = threshold

    def check(self, content: str, filename: str) -> list[Issue]:
        """Check for rule of three patterns."""
        issues: list[Issue] = []
        for block in iter_prose_scopes(content, filename):
            triads_found: list[tuple[int, int, int, str]] = []
            for line_num, line in block.lines:
                for pattern in RULE_OF_THREE_PATTERNS:
                    for match in re.finditer(pattern, line, re.IGNORECASE):
                        if not matches_source_line(content, line_num, match):
                            continue
                        triads_found.append(
                            (
                                line_num,
                                match.start() + 1,
                                match.end() + 1,
                                match.group(),
                            )
                        )

            if len(triads_found) > self._threshold:
                for line_num, col, end_col, text in triads_found:
                    issues.append(
                        Issue(
                            rule_id=self.id,
                            message=f"Triadic pattern (rule of three): '{text}'",
                            line=line_num,
                            column=col,
                            end_column=end_col,
                            severity=self.severity,
                        )
                    )

        return issues


class NegativeParallelismRule(Rule):
    """S002: Detect contrastive constructions."""

    id = "S002"
    name = "Negative Parallelism"
    description = "Detects 'Not only... but also...' patterns"
    severity = Severity.INFO
    applies_to: ClassVar[set[str]] = {"markdown", "python"}
    content_scope = "prose"

    def check(self, content: str, filename: str) -> list[Issue]:
        """Check for negative parallelism."""
        issues: list[Issue] = []
        for line_num, line in iter_prose_block_lines(content, filename):
            for pattern in NEGATIVE_PARALLELISM_PATTERNS:
                match = re.search(pattern, line, re.IGNORECASE)
                if match:
                    issues.append(
                        Issue(
                            rule_id=self.id,
                            message=f"Negative parallelism: '{match.group()}'",
                            line=line_num,
                            column=match.start() + 1,
                            end_column=match.end() + 1,
                            severity=self.severity,
                        )
                    )

        return issues


class ChallengeConclusionsRule(Rule):
    """S003: Detect formulaic challenge conclusions."""

    id = "S003"
    name = "Challenge Conclusions"
    description = "Detects 'Despite its... faces challenges...' patterns"
    severity = Severity.WARNING
    applies_to: ClassVar[set[str]] = {"markdown", "python"}
    content_scope = "prose"

    def check(self, content: str, filename: str) -> list[Issue]:
        """Check for challenge conclusions."""
        issues: list[Issue] = []
        for line_num, line in iter_prose_block_lines(content, filename):
            for pattern in CHALLENGE_CONCLUSION_PATTERNS:
                match = re.search(pattern, line, re.IGNORECASE)
                if match:
                    issues.append(
                        Issue(
                            rule_id=self.id,
                            message=f"Formulaic conclusion: '{match.group()}'",
                            line=line_num,
                            column=match.start() + 1,
                            end_column=match.end() + 1,
                            severity=self.severity,
                        )
                    )

        return issues


class InlineHeaderListsRule(Rule):
    """S004: Detect bold headers in bullet lists."""

    id = "S004"
    name = "Inline-Header Lists"
    description = "Detects '- **Header:** Description' pattern"
    severity = Severity.INFO
    config_key = "thresholds.inline_header_lists"
    applies_to: ClassVar[set[str]] = {"markdown"}
    content_scope = "non_code"

    def __init__(self, threshold: int = 3) -> None:
        """Initialize rule with configurable threshold.

        Args:
            threshold: Flag if >= N consecutive inline headers.
        """
        super().__init__()
        self._threshold = threshold

    def check(self, content: str, filename: str) -> list[Issue]:
        """Check for inline header lists."""
        issues: list[Issue] = []
        consecutive_count = 0
        consecutive_start = 0

        for line_num, line in self.iter_lines(content, filename):
            if re.match(INLINE_HEADER_LIST_PATTERN, line.strip()):
                if consecutive_count == 0:
                    consecutive_start = line_num
                consecutive_count += 1
            else:
                # End of consecutive block
                if consecutive_count >= self._threshold:
                    issues.append(
                        Issue(
                            rule_id=self.id,
                            message=(
                                f"Inline header list pattern "
                                f"({consecutive_count} items)"
                            ),
                            line=consecutive_start,
                            column=1,
                            severity=self.severity,
                        )
                    )
                consecutive_count = 0

        # Check final block
        if consecutive_count >= self._threshold:
            issues.append(
                Issue(
                    rule_id=self.id,
                    message=f"Inline header list pattern ({consecutive_count} items)",
                    line=consecutive_start,
                    column=1,
                    severity=self.severity,
                )
            )

        return issues


class SignificanceEmphasisRule(Rule):
    """S005: Detect undue importance claims."""

    id = "S005"
    name = "Significance Emphasis"
    description = "Detects 'pivotal moment', 'key turning point' patterns"
    severity = Severity.WARNING
    applies_to: ClassVar[set[str]] = {"markdown", "python"}
    content_scope = "prose"

    def check(self, content: str, filename: str) -> list[Issue]:
        """Check for significance emphasis."""
        issues: list[Issue] = []
        for line_num, line in self.iter_lines(content, filename):
            for pattern in SIGNIFICANCE_PATTERNS:
                for match in re.finditer(pattern, line, re.IGNORECASE):
                    issues.append(
                        Issue(
                            rule_id=self.id,
                            message=f"Significance emphasis: '{match.group()}'",
                            line=line_num,
                            column=match.start() + 1,
                            end_column=match.end() + 1,
                            severity=self.severity,
                        )
                    )

        return issues


class SuperficialAnalysisRule(Rule):
    """S006: Detect present participle chains."""

    id = "S006"
    name = "Superficial Analysis"
    description = "Detects 'highlighting...underscoring...' chains"
    severity = Severity.WARNING
    applies_to: ClassVar[set[str]] = {"markdown", "python"}
    content_scope = "prose"

    def check(self, content: str, filename: str) -> list[Issue]:
        """Check for superficial analysis patterns."""
        issues: list[Issue] = []
        for line_num, line in iter_prose_block_lines(content, filename):
            for pattern in PARTICIPLE_CHAIN_PATTERNS:
                for match in re.finditer(pattern, line, re.IGNORECASE):
                    if not matches_source_line(content, line_num, match):
                        continue
                    issues.append(
                        Issue(
                            rule_id=self.id,
                            message=f"Participle chain: '{match.group()}'",
                            line=line_num,
                            column=match.start() + 1,
                            end_column=match.end() + 1,
                            severity=self.severity,
                        )
                    )
                    break

        return issues


class FalseRangesRule(Rule):
    """S007: Detect incoherent scales."""

    id = "S007"
    name = "False Ranges"
    description = "Detects 'from X to Y' with incoherent extremes"
    severity = Severity.INFO
    applies_to: ClassVar[set[str]] = {"markdown", "python"}
    content_scope = "prose"

    # Common false range patterns
    _patterns: ClassVar[list[str]] = [
        r"from\s+(\w+)\s+to\s+(\w+)",
        r"ranging from\s+(\w+)\s+to\s+(\w+)",
    ]

    # Known incoherent pairs (both should be flagged)
    _incoherent_pairs: ClassVar[set[tuple[str, str]]] = {
        ("small", "large"),
        ("simple", "complex"),
        ("basic", "advanced"),
        ("local", "global"),
        ("personal", "professional"),
        ("ancient", "modern"),
        ("traditional", "contemporary"),
    }

    def check(self, content: str, filename: str) -> list[Issue]:
        """Check for false ranges."""
        issues: list[Issue] = []
        for line_num, line in self.iter_lines(content, filename):
            for pattern in self._patterns:
                for match in re.finditer(pattern, line, re.IGNORECASE):
                    if not matches_source_line(content, line_num, match):
                        continue
                    word1 = match.group(1).lower()
                    word2 = match.group(2).lower()

                    # Check if this is a known incoherent pair
                    for pair in self._incoherent_pairs:
                        if (word1, word2) == pair or (word2, word1) == pair:
                            issues.append(
                                Issue(
                                    rule_id=self.id,
                                    message=f"Vague range: '{match.group()}'",
                                    line=line_num,
                                    column=match.start() + 1,
                                    end_column=match.end() + 1,
                                    severity=self.severity,
                                )
                            )
                            break

        return issues


# ---------- Phase 10: S008-S016 ----------


class DramaticCountdownRule(Rule):
    """S008: Detect 'Not X. Not Y. Just Z.' countdown pattern."""

    id = "S008"
    name = "Dramatic Countdown"
    description = "Detects 'Not X. Not Y. Just Z.' dramatic countdown"
    severity = Severity.INFO
    applies_to: ClassVar[set[str]] = {"markdown", "python"}
    content_scope = "prose"

    _pattern = re.compile(
        r"Not\s+[^.!?\n]+[.!]\s*Not\s+[^.!?\n]+[.!]\s*"
        r"(?:Just|But|Only|Simply)\s+[^.!?\n]+[.!]",
        re.IGNORECASE,
    )

    def check(self, content: str, filename: str) -> list[Issue]:
        """Check for dramatic countdown patterns."""
        issues: list[Issue] = []
        for line_num, line in iter_prose_block_lines(content, filename):
            match = self._pattern.search(line)
            if match:
                issues.append(
                    Issue(
                        rule_id=self.id,
                        message=f"Dramatic countdown: '{match.group().strip()}'",
                        line=line_num,
                        column=match.start() + 1,
                        end_column=match.end() + 1,
                        severity=self.severity,
                    )
                )
        return issues


class RhetoricalSelfAnswerRule(Rule):
    """S009: Detect 'The X? A Y.' rhetorical self-answer."""

    id = "S009"
    name = "Rhetorical Self-Answer"
    description = "Detects 'The X? Y.' self-posed rhetorical question"
    severity = Severity.INFO
    applies_to: ClassVar[set[str]] = {"markdown", "python"}
    content_scope = "prose"

    # Short question (<60 chars) followed by short answer (<60 chars)
    _pattern = re.compile(
        r"([A-Z][^.!?\n]{0,60}\?)\s+([A-Z][^.!?\n]{0,50}[.!])",
    )

    def check(self, content: str, filename: str) -> list[Issue]:
        """Check for rhetorical self-answers."""
        issues: list[Issue] = []
        for line_num, line in iter_prose_block_lines(content, filename):
            for match in self._pattern.finditer(line):
                answer = match.group(2)
                # Only flag if the answer is short (< 8 words) — fragment
                if len(answer.split()) < 8:
                    issues.append(
                        Issue(
                            rule_id=self.id,
                            message=f"Rhetorical self-answer: '{match.group().strip()}'",
                            line=line_num,
                            column=match.start() + 1,
                            end_column=match.end() + 1,
                            severity=self.severity,
                        )
                    )
        return issues


class AnaphoraAbuseRule(Rule):
    """S010: Detect 3+ consecutive sentences with the same opening."""

    id = "S010"
    name = "Anaphora Abuse"
    description = "Detects repeated sentence openings (anaphora)"
    severity = Severity.WARNING
    config_key = "thresholds.anaphora_abuse"
    applies_to: ClassVar[set[str]] = {"markdown", "python"}
    content_scope = "prose"

    def __init__(self, threshold: int = 3) -> None:
        super().__init__()
        self._threshold = threshold

    def check(self, content: str, filename: str) -> list[Issue]:
        """Check for three consecutive sentences with the same opening."""
        issues: list[Issue] = []
        records = iter_prose_sentences(content, filename)
        for _scope, group in groupby(records, key=lambda sentence: sentence.scope_id):
            sentences = [
                sentence
                for sentence in group
                if sentence.context in {"body", "blockquote"}
            ]
            if not sentences:
                continue
            run_start = 0
            for index in range(1, len(sentences) + 1):
                same_opening = index < len(sentences) and (
                    sentences[index].text.split()[0].casefold()
                    == sentences[index - 1].text.split()[0].casefold()
                )
                if same_opening:
                    continue
                run_len = index - run_start
                if run_len >= self._threshold:
                    first = sentences[run_start]
                    issues.append(
                        Issue(
                            rule_id=self.id,
                            message=(
                                f"Anaphora: {run_len} consecutive sentences "
                                f"starting with '{first.text.split()[0]}'"
                            ),
                            line=first.start_line,
                            column=first.start_column,
                            severity=self.severity,
                        )
                    )
                run_start = index

        return issues


class GerundFragmentLitanyRule(Rule):
    """S011: Detect 3+ consecutive gerund-phrase fragments."""

    id = "S011"
    name = "Gerund Fragment Litany"
    description = "Detects consecutive gerund fragments ('Fixing X. Writing Y.')"
    severity = Severity.INFO
    config_key = "thresholds.gerund_fragment_litany"
    applies_to: ClassVar[set[str]] = {"markdown", "python"}
    content_scope = "prose"

    _gerund_fragment = re.compile(r"^[A-Z][a-z]*ing\b[^.!?]{0,60}[.!?]$")

    def __init__(self, threshold: int = 3) -> None:
        super().__init__()
        self._threshold = threshold

    def check(self, content: str, filename: str) -> list[Issue]:
        """Check for three consecutive gerund-phrase fragments."""
        issues: list[Issue] = []
        records = iter_prose_sentences(content, filename)
        for _scope, group in groupby(records, key=lambda sentence: sentence.scope_id):
            sentences = [
                sentence
                for sentence in group
                if sentence.context in {"body", "blockquote"}
            ]
            run_start = 0
            run_count = 0
            for index, sentence in enumerate(sentences):
                if self._gerund_fragment.fullmatch(sentence.text):
                    if run_count == 0:
                        run_start = index
                    run_count += 1
                    continue
                if run_count >= self._threshold:
                    first = sentences[run_start]
                    issues.append(
                        Issue(
                            rule_id=self.id,
                            message=(
                                f"Gerund fragment litany: {run_count} consecutive "
                                "gerund fragments"
                            ),
                            line=first.start_line,
                            column=first.start_column,
                            severity=self.severity,
                        )
                    )
                run_count = 0
            if run_count >= self._threshold:
                first = sentences[run_start]
                issues.append(
                    Issue(
                        rule_id=self.id,
                        message=(
                            f"Gerund fragment litany: {run_count} consecutive "
                            "gerund fragments"
                        ),
                        line=first.start_line,
                        column=first.start_column,
                        severity=self.severity,
                    )
                )

        return issues


class ListicleInProseRule(Rule):
    """S012: Detect 'The first... The second... The third...' in prose."""

    id = "S012"
    name = "Listicle in Prose"
    description = "Detects ordinal-based listicle disguised as prose"
    severity = Severity.INFO
    applies_to: ClassVar[set[str]] = {"markdown", "python"}
    content_scope = "prose"

    _ordinals: ClassVar[list[str]] = ["first", "second", "third", "fourth", "fifth"]
    _sequential_opener = re.compile(r"^(first|second|third)(?:ly)?,", re.IGNORECASE)

    def check(self, content: str, filename: str) -> list[Issue]:
        """Check for ordinal progressions in prose."""
        issues: list[Issue] = []
        for _scope, group in groupby(
            iter_prose_sentences(content, filename),
            key=lambda sentence: sentence.scope_id,
        ):
            sentences = [
                sentence
                for sentence in group
                if sentence.context in {"body", "blockquote"}
            ]
            for index in range(len(sentences) - 2):
                sequence = sentences[index : index + 3]
                matches = [
                    self._sequential_opener.match(sentence.text)
                    for sentence in sequence
                ]
                if [
                    match.group(1).casefold() if match else None for match in matches
                ] != ["first", "second", "third"]:
                    continue
                first_match = matches[0]
                if first_match is None:  # pragma: no cover - narrowed above
                    continue
                issue_line, issue_column = sequence[0].source_position()
                end_line, end_column = sequence[0].source_position(first_match.end())
                issues.append(
                    Issue(
                        rule_id=self.id,
                        message="Listicle in prose: 'First... Second... Third...'",
                        line=issue_line,
                        column=issue_column,
                        end_line=end_line,
                        end_column=end_column,
                        severity=self.severity,
                        suggestion="Use an explicit numbered list",
                    )
                )
                break

        for block in iter_prose_blocks(content, filename):
            if block.context not in {"body", "blockquote"}:
                continue
            if any(
                block.start_line <= issue.line <= block.end_line for issue in issues
            ):
                continue
            lines = block.lines
            full_text = " ".join(line for _, line in lines).lower()
            found_ordinals: list[str] = []
            for ordinal in self._ordinals:
                if re.search(rf"\bthe {ordinal}\b", full_text):
                    found_ordinals.append(ordinal)
                else:
                    break
            if len(found_ordinals) >= 3:
                for line_num, line in lines:
                    if re.search(rf"\bthe {found_ordinals[0]}\b", line, re.IGNORECASE):
                        issues.append(
                            Issue(
                                rule_id=self.id,
                                message=f"Listicle in prose: 'the {found_ordinals[0]}... the {found_ordinals[1]}... the {found_ordinals[2]}...'",
                                line=line_num,
                                column=1,
                                severity=self.severity,
                            )
                        )
                        break
                continue

            for line_num, line in lines:
                for pattern in LISTICLE_PROSE_PATTERNS:
                    match = re.search(pattern, line, re.IGNORECASE)
                    if match is None:
                        continue
                    issues.append(
                        Issue(
                            rule_id=self.id,
                            message="Listicle in prose pattern",
                            line=line_num,
                            column=match.start() + 1,
                            end_column=match.end() + 1,
                            severity=self.severity,
                        )
                    )
                    break

        return issues


class HistoricalAnalogyStackingRule(Rule):
    """S013: Detect rapid-fire company/product name-drops."""

    id = "S013"
    name = "Historical Analogy Stacking"
    description = "Detects rapid-fire historical company analogies"
    severity = Severity.INFO
    config_key = "thresholds.historical_analogy_stacking"
    applies_to: ClassVar[set[str]] = {"markdown", "python"}
    content_scope = "prose"

    _tech_companies: ClassVar[set[str]] = {
        "apple",
        "google",
        "microsoft",
        "amazon",
        "meta",
        "facebook",
        "netflix",
        "uber",
        "airbnb",
        "spotify",
        "stripe",
        "shopify",
        "twitter",
        "tesla",
        "openai",
        "anthropic",
        "discord",
        "slack",
        "dropbox",
        "github",
        "aws",
        "ibm",
        "oracle",
        "salesforce",
        "snapchat",
        "tiktok",
        "linkedin",
        "pinterest",
        "zoom",
    }

    def __init__(self, threshold: int = 3) -> None:
        super().__init__()
        self._threshold = threshold

    def check(self, content: str, filename: str) -> list[Issue]:
        """Check content for rule violations."""
        issues: list[Issue] = []
        lines = self.iter_lines(content, filename)

        # Check for company mentions per paragraph/nearby lines
        window: list[tuple[int, str]] = []
        for line_num, line in lines:
            words = {w.lower().rstrip(".,;:!?'\"") for w in line.split()}
            companies_in_line = words & self._tech_companies
            if companies_in_line:
                window.append((line_num, line))
            else:
                self._check_window(window, issues)
                window = []

        self._check_window(window, issues)
        return issues

    def _check_window(self, window: list[tuple[int, str]], issues: list[Issue]) -> None:
        if not window:
            return
        all_text = " ".join(line for _, line in window)
        words = {w.lower().rstrip(".,;:!?'\"") for w in all_text.split()}
        unique_companies = words & self._tech_companies
        if len(unique_companies) >= self._threshold:
            issues.append(
                Issue(
                    rule_id=self.id,
                    message=f"Historical analogy stacking: {len(unique_companies)} companies ({', '.join(sorted(unique_companies))})",
                    line=window[0][0],
                    column=1,
                    severity=self.severity,
                )
            )


class SignpostedConclusionRule(Rule):
    """S014: Detect 'In conclusion', 'To sum up' signposted conclusions."""

    id = "S014"
    name = "Signposted Conclusion"
    description = "Detects explicitly signposted conclusions"
    severity = Severity.INFO
    applies_to: ClassVar[set[str]] = {"markdown", "python"}
    content_scope = "prose"

    def check(self, content: str, filename: str) -> list[Issue]:
        """Check for signposted conclusions."""
        return longest_literal_phrase_issues(
            self,
            content,
            filename,
            SIGNPOSTED_CONCLUSION_PHRASES,
            "Signposted conclusion",
        )


class FractalSummaryRule(Rule):
    """S015: Detect 'In this section, we'll explore...' framing."""

    id = "S015"
    name = "Fractal Summary"
    description = "Detects section intro/outro summary framing"
    severity = Severity.INFO
    applies_to: ClassVar[set[str]] = {"markdown", "python"}
    content_scope = "prose"

    def check(self, content: str, filename: str) -> list[Issue]:
        """Check for section-summary framing."""
        issues: list[Issue] = []
        for line_num, line in self.iter_lines(content, filename):
            for pattern in FRACTAL_SUMMARY_PHRASES:
                match = re.search(pattern, line, re.IGNORECASE)
                if match:
                    issues.append(
                        Issue(
                            rule_id=self.id,
                            message=f"Fractal summary: '{match.group()}'",
                            line=line_num,
                            column=match.start() + 1,
                            end_column=match.end() + 1,
                            severity=self.severity,
                        )
                    )
        return issues


class ContentDuplicationRule(Rule):
    """S016: Detect repeated paragraphs and exact signposted restatements."""

    id = "S016"
    name = "Content Duplication"
    description = "Detects duplicate paragraphs and exact repeated conclusions"
    severity = Severity.WARNING
    applies_to: ClassVar[set[str]] = {"markdown"}
    content_scope = "raw"

    _MIN_WORDS = 8  # Don't flag very short paragraphs
    _CONCLUSION_PREFIX = re.compile(
        rf"^(?:{'|'.join(re.escape(phrase) for phrase in SIGNPOSTED_CONCLUSION_PHRASES)})"
        r"\b\s*[,;:—-]?\s*",
        re.IGNORECASE,
    )

    def check(self, content: str, filename: str) -> list[Issue]:
        """Check for repeated paragraphs within a document."""
        issues: list[Issue] = []
        paragraphs: list[tuple[int, int, int, int, str]] = []
        current_lines: list[tuple[int, str]] = []

        def flush() -> None:
            if not current_lines:
                return
            first_line_num, first_line = current_lines[0]
            last_line_num, last_line = current_lines[-1]
            start_column = len(first_line) - len(first_line.lstrip()) + 1
            end_column = len(last_line.rstrip()) + 1
            paragraphs.append(
                (
                    first_line_num,
                    start_column,
                    last_line_num,
                    end_column,
                    " ".join(line.strip() for _, line in current_lines),
                )
            )

        for line_num, line in enumerate(content.split("\n"), start=1):
            if line.strip():
                current_lines.append((line_num, line))
            else:
                flush()
                current_lines = []
        flush()

        # Compare paragraphs by normalized word content
        seen: dict[str, int] = {}
        for line_num, column, end_line, end_column, text in paragraphs:
            words = text.casefold().split()
            if len(words) < self._MIN_WORDS:
                continue
            key = " ".join(words)
            first_line = seen.get(key)
            repeated_conclusion = False
            if first_line is None and (prefix := self._CONCLUSION_PREFIX.match(key)):
                first_line = seen.get(key[prefix.end() :])
                repeated_conclusion = first_line is not None
            if first_line is not None:
                issues.append(
                    Issue(
                        rule_id=self.id,
                        message=(
                            f"Repeated conclusion (first seen at line {first_line})"
                            if repeated_conclusion
                            else f"Duplicate paragraph (first seen at line {first_line})"
                        ),
                        line=line_num,
                        column=column,
                        end_line=end_line,
                        end_column=end_column,
                        severity=self.severity,
                    )
                )
            else:
                seen[key] = line_num

        return issues


# ---------- Phase 1 (Journalism Tropes): S017 ----------


class AnecdoteAsEvidenceRule(Rule):
    """S017: Detect single-anecdote generalizations."""

    id = "S017"
    name = "Anecdote As Evidence"
    description = (
        "Detects 'For [Name] of [Location]', 'Take [Name]', 'Meet [Name]' patterns"
    )
    severity = Severity.INFO
    applies_to: ClassVar[set[str]] = {"markdown", "python"}
    content_scope = "prose"

    _example_context = re.compile(
        r"\b(?:example|dateline|format|quoted sentence)\b",
        re.IGNORECASE,
    )
    _generalization = re.compile(
        r"\b(?:shows?|proves?|demonstrates?|illustrates?|every|all|broader|"
        r"nationwide|generally)\b",
        re.IGNORECASE,
    )

    def check(self, content: str, filename: str) -> list[Issue]:
        """Check for single-anecdote generalizations."""
        issues: list[Issue] = []
        sentences = iter_prose_sentences(content, filename)
        for index, sentence in enumerate(sentences):
            if self._example_context.search(sentence.text):
                continue
            window = sentence.text
            if (
                index + 1 < len(sentences)
                and sentences[index + 1].scope_id == sentence.scope_id
            ):
                window = f"{window} {sentences[index + 1].text}"
            if not self._generalization.search(window):
                continue
            for pattern in ANECDOTE_EVIDENCE_PATTERNS:
                match = re.search(pattern, sentence.text)
                if match:
                    line, column = sentence.source_position(match.start())
                    end_line, end_column = sentence.source_position(match.end())
                    assert line == end_line
                    issues.append(
                        Issue(
                            rule_id=self.id,
                            message=f"Anecdote as evidence: '{match.group()}'",
                            line=line,
                            column=column,
                            end_column=end_column,
                            severity=self.severity,
                        )
                    )
        return issues


class CitationNameDroppingRule(Rule):
    """S018: Detect consecutive 'Author (Year) verb' citation patterns."""

    id = "S018"
    name = "Citation Name-Dropping"
    description = "Detects 3+ consecutive 'Author (Year) verb' sentences"
    severity = Severity.INFO
    config_key = "thresholds.citation_name_drop"
    _OPENER = re.compile("^" + CITATION_NAME_DROP_PATTERN)
    applies_to: ClassVar[set[str]] = {"markdown", "python"}
    content_scope = "prose"

    def __init__(self, threshold: int = 3) -> None:
        super().__init__()
        self.threshold = threshold

    def check(self, content: str, filename: str) -> list[Issue]:
        """Check for consecutive citation name-drops."""
        issues: list[Issue] = []
        records = iter_prose_sentences(content, filename)

        def flush(run: list[ProseSentence]) -> None:
            if len(run) < self.threshold:
                return
            first = run[0]
            issues.append(
                Issue(
                    rule_id=self.id,
                    message=(
                        f"Citation name-dropping: {len(run)} consecutive "
                        "'Author (Year) verb' sentences"
                    ),
                    line=first.start_line,
                    column=first.start_column,
                    severity=self.severity,
                )
            )

        for _scope, group in groupby(records, key=lambda sentence: sentence.scope_id):
            run: list[ProseSentence] = []
            for sentence in group:
                if next(
                    iter_prose_regex_matches(
                        sentence, sentence.source_text(content), filename, self._OPENER
                    ),
                    None,
                ):
                    run.append(sentence)
                    continue
                flush(run)
                run = []
            flush(run)
        return issues


# ---------- Business Writing Tropes: S019-S021 ----------


class CorporateEuphemismRule(Rule):
    """S019: Detect corporate euphemisms that obscure meaning."""

    id = "S019"
    name = "Corporate Euphemism"
    description = "Detects euphemistic reframing of negative events"
    severity = Severity.INFO
    applies_to: ClassVar[set[str]] = {"markdown", "python"}
    content_scope = "prose"

    _AMBIGUOUS_PHRASES: ClassVar[frozenset[str]] = frozenset(
        {"restructuring", "resource optimization", "realignment"}
    )
    _ORGANIZATIONAL_CONTEXT: ClassVar[re.Pattern[str]] = re.compile(
        r"\b(?:company|corporate|departments?|employees?|headcount|jobs?|"
        r"organization(?:al)?|personnel|positions?|roles?|staff(?:ing)?|"
        r"teams?|workforce)\b"
    )

    def check(self, content: str, filename: str) -> list[Issue]:
        """Check for corporate euphemisms that obscure meaning."""
        issues: list[Issue] = []
        for sentence in iter_prose_sentences(content, filename):
            sentence_lower = sentence.text.casefold()
            source = sentence.source_text(content)
            for phrase in CORPORATE_EUPHEMISM_PHRASES:
                if (
                    phrase in self._AMBIGUOUS_PHRASES
                    and not self._ORGANIZATIONAL_CONTEXT.search(sentence_lower)
                ):
                    continue
                pattern = re.compile(
                    r"\s+".join(re.escape(word) for word in phrase.split()),
                    re.IGNORECASE,
                )
                for match in pattern.finditer(sentence.text):
                    original = source[match.start() : match.end()]
                    if filename.lower().endswith(".py"):
                        original = re.sub(r"(?m)^[ \t]*#[ \t]?", "", original)
                    elif sentence.context == "blockquote":
                        original = re.sub(r"(?m)^(?: {0,3}>[ \t]?)+", "", original)
                    if pattern.fullmatch(original) is None:
                        continue
                    line_num, column = sentence.source_position(match.start())
                    end_line, end_column = sentence.source_position(match.end())
                    issues.append(
                        Issue(
                            rule_id=self.id,
                            message=f"Corporate euphemism: '{phrase}' \u2014 consider stating the action directly",
                            line=line_num,
                            column=column,
                            end_line=end_line if end_line != line_num else None,
                            end_column=end_column,
                            severity=self.severity,
                        )
                    )
                    break
        return issues


class AlignmentRitualRule(Rule):
    """S020: Detect alignment-signaling without substance."""

    id = "S020"
    name = "Alignment Ritual"
    description = "Detects statements that signal agreement without conveying substance"
    severity = Severity.INFO
    applies_to: ClassVar[set[str]] = {"markdown", "python"}
    content_scope = "prose"

    def check(self, content: str, filename: str) -> list[Issue]:
        """Check for alignment signaling without substance."""
        issues: list[Issue] = []
        for line_num, line in self.iter_lines(content, filename):
            for pattern in ALIGNMENT_RITUAL_PHRASES:
                match = re.search(pattern, line, re.IGNORECASE)
                if match:
                    issues.append(
                        Issue(
                            rule_id=self.id,
                            message=f"Alignment ritual: '{match.group()}' \u2014 consider specifying what was agreed and what happens next",
                            line=line_num,
                            column=match.start() + 1,
                            end_column=match.end() + 1,
                            severity=self.severity,
                        )
                    )
        return issues


class SlideDeckFragmentRule(Rule):
    """S021: Detect verbless buzzword-heavy fragments from slide-deck writing."""

    id = "S021"
    name = "Slide Deck Fragment"
    description = "Detects verbless noun-phrase fragments with stacked buzzwords"
    severity = Severity.INFO
    default_confidence = Confidence.LOW
    applies_to: ClassVar[set[str]] = {"markdown", "python"}
    content_scope = "prose"

    _MIN_BUZZWORDS = 2

    # Simple heuristic for a conjugated main verb (not gerund/participle-only)
    _FINITE_VERB: ClassVar[re.Pattern[str]] = re.compile(
        r"^(?:i|we|you|he|she|it|they)(?:"
        r"['\u2019](?:m|re|s|ve|d|ll)\b|\s+(?![a-z-]+ing\b)[a-z-]+\b)"
        r"|\b(?:is|are|was|were|has|have|had|do|does|did|will|shall|can|could"
        r"|would|should|may|might|must)\b",
        re.IGNORECASE,
    )
    _RELATIVE_CLAUSE: ClassVar[re.Pattern[str]] = re.compile(
        r"\b(?:that|which|who)\b", re.IGNORECASE
    )
    _GERUND_LED: ClassVar[re.Pattern[str]] = re.compile(r"^[a-z-]+ing\b", re.IGNORECASE)

    def check(self, content: str, filename: str) -> list[Issue]:
        """Check for verbless, buzzword-heavy slide-deck fragments."""
        issues: list[Issue] = []
        for line_num, line in iter_prose_block_lines(content, filename):
            stripped = line.strip()
            start = len(line) - len(line.lstrip())
            end = len(line.rstrip())
            # Skip very short or very long lines
            if len(stripped.split()) < 4 or len(stripped.split()) > 20:
                continue
            # Must end with a period (sentence-like fragment)
            if not stripped.endswith("."):
                continue
            # Skip if it has a conjugated main verb
            words_lower = {w.lower().rstrip(".,;:!?'\"") for w in stripped.split()}
            main_clause = stripped
            relative_clause = self._RELATIVE_CLAUSE.search(stripped)
            if relative_clause is not None and relative_clause.start() > 0:
                prefix = stripped[: relative_clause.start()].rstrip()
                prefix_words = {
                    word.casefold().strip(".,;:!?'\"") for word in prefix.split()
                }
                fragment_prefix = (
                    self._GERUND_LED.match(prefix)
                    or len(prefix_words & SLIDE_DECK_BUZZWORDS) >= self._MIN_BUZZWORDS
                )
                final_word = (
                    stripped.rsplit(maxsplit=1)[-1].casefold().strip(".,;:!?'\"")
                )
                if fragment_prefix and final_word in SLIDE_DECK_BUZZWORDS:
                    main_clause = prefix
            if self._FINITE_VERB.search(main_clause):
                continue
            # Count buzzwords
            buzzword_count = len(words_lower & SLIDE_DECK_BUZZWORDS)
            if buzzword_count >= self._MIN_BUZZWORDS:
                issues.append(
                    Issue(
                        rule_id=self.id,
                        message=f"Slide deck fragment: '{stripped}' \u2014 consider adding a subject and verb",
                        line=line_num,
                        column=start + 1,
                        end_column=end + 1,
                        severity=self.severity,
                        confidence=self.default_confidence,
                    )
                )
        return issues


class WallOfTextParagraphRule(Rule):
    """S022: Detect paragraphs with unusually many sentences."""

    id = "S022"
    name = "Wall-of-Text Paragraph"
    description = "Detects paragraphs with unusually many sentences"
    severity = Severity.INFO
    config_key = "thresholds.wall_of_text_sentences"
    applies_to: ClassVar[set[str]] = {"markdown", "python"}
    content_scope = "prose"

    def __init__(self, threshold: int = 6) -> None:
        """Initialize the rule with the minimum sentence count to flag."""
        super().__init__()
        self._threshold = threshold

    def check(self, content: str, filename: str) -> list[Issue]:
        """Report body and blockquote paragraphs meeting the threshold."""
        issues: list[Issue] = []
        sentences = iter_prose_sentences(content, filename)
        for _, scope in groupby(sentences, key=lambda sentence: sentence.scope_id):
            paragraph = list(scope)
            first = paragraph[0]
            if first.context not in {"body", "blockquote"} or is_example_line(
                content, filename, first.start_line
            ):
                continue
            if len(paragraph) < self._threshold:
                continue
            last = paragraph[-1]
            issues.append(
                Issue(
                    rule_id=self.id,
                    message=(
                        f"Wall-of-text paragraph: {len(paragraph)} sentences "
                        f"(threshold {self._threshold})"
                    ),
                    line=first.start_line,
                    column=first.start_column,
                    end_line=last.end_line,
                    end_column=last.end_column,
                    severity=self.severity,
                    confidence=self.default_confidence,
                    suggestion="Split the paragraph into shorter paragraphs",
                )
            )
        return issues


class HeadingWithoutBodyRule(Rule):
    """S025: Detect headings without content before a peer or ancestor."""

    id = "S025"
    name = "Heading Without Body"
    description = "Detects headings without body content"
    severity = Severity.WARNING
    default_confidence = Confidence.HIGH
    applies_to: ClassVar[set[str]] = {"markdown"}
    content_scope = "raw"

    _BLOCKQUOTE_PREFIX = re.compile(r"^(?:\s{0,3}>\s?)+")
    _ATX_HEADING = re.compile(r"^ {0,3}#{1,6}(?:[ \t]+|$)")
    _SETEXT_UNDERLINE = re.compile(r"^ {0,3}(?:=+|-+)\s*$")

    def check(self, content: str, filename: str) -> list[Issue]:
        """Check for headings with no body before a peer or ancestor."""
        if not is_markdown_file(filename):
            return []

        lines = content.split("\n")
        parser = _get_cached_parser(content)
        headings = parser.get_headings()
        issues: list[Issue] = []

        for current, following in pairwise(headings):
            if following.level > current.level:
                continue

            body_start = current.start_line
            heading_line = self._BLOCKQUOTE_PREFIX.sub(
                "", lines[current.start_line - 1]
            )
            if not self._ATX_HEADING.match(heading_line) and body_start < len(lines):
                underline = self._BLOCKQUOTE_PREFIX.sub("", lines[body_start])
                if self._SETEXT_UNDERLINE.fullmatch(underline):
                    body_start += 1

            body_end = following.start_line - 1
            if any(
                self._BLOCKQUOTE_PREFIX.sub("", line).strip()
                for line in lines[body_start:body_end]
            ):
                continue

            column, end_column = parser.heading_diagnostic_span(current)
            issues.append(
                Issue(
                    rule_id=self.id,
                    message=f"Heading without body: '{current.title}'",
                    line=current.start_line,
                    column=column,
                    end_column=end_column,
                    severity=self.severity,
                    confidence=self.default_confidence,
                    suggestion="Add content under this heading or remove it",
                )
            )

        return issues


class ExcessiveHeadingDepthRule(Rule):
    """S028: Detect Markdown headings deeper than level four."""

    id = "S028"
    name = "Excessive Heading Depth"
    description = "Detects level-5 and level-6 Markdown headings"
    severity = Severity.INFO
    applies_to: ClassVar[set[str]] = {"markdown"}
    content_scope = "raw"

    def check(self, content: str, filename: str) -> list[Issue]:
        """Report visible Markdown headings deeper than level four."""
        if not is_markdown_file(filename):
            return []
        parser = _get_cached_parser(content)
        issues: list[Issue] = []
        for heading in parser.get_headings():
            if heading.level <= 4:
                continue
            column, end_column = parser.heading_diagnostic_span(heading)
            issues.append(
                Issue(
                    rule_id=self.id,
                    message=(
                        f"Excessive heading depth: level {heading.level} "
                        f"heading '{heading.title}'"
                    ),
                    line=heading.start_line,
                    column=column,
                    end_column=end_column,
                    severity=self.severity,
                    confidence=self.default_confidence,
                    suggestion="Use a level-4 or shallower heading",
                )
            )
        return issues


class TinySectionRule(Rule):
    """S029: Detect runs of sibling sections with tiny plain-text bodies."""

    id = "S029"
    name = "Tiny Section"
    description = "Detects runs of tiny sibling Markdown sections"
    severity = Severity.INFO
    default_confidence = Confidence.LOW
    applies_to: ClassVar[set[str]] = {"markdown"}
    content_scope = "raw"

    _MAX_WORDS = 5
    _MIN_RUN = 3
    _WORDS = re.compile(r"[\w'-]+")
    _STRUCTURED_LINE = re.compile(
        r"^(?: {4}\S|\t\S|\s*(?:[-*+>]\s+|\d+[.)]\s+|.*\|.*|```|~~~|<[!/A-Za-z]))",
        re.MULTILINE,
    )
    _LINK = re.compile(
        r"https?://|!?\[[^]]+\](?:\([^)]+\)|\[[^]]*\])|^\s*\[[^]]+\]:\s*\S+",
        re.MULTILINE,
    )
    _EXCLUDED_TITLE_WORDS = frozenset(
        {"api", "changelog", "example", "examples", "faq", "faqs", "reference"}
    )

    @classmethod
    def _excluded_title(cls, title: str) -> bool:
        words = set(re.findall(r"[a-z]+", title.casefold()))
        return bool(
            title.rstrip().endswith("?")
            or words & cls._EXCLUDED_TITLE_WORDS
            or {"release", "notes"} <= words
            or {"frequently", "asked", "questions"} <= words
        )

    def check(self, content: str, filename: str) -> list[Issue]:
        """Report qualifying runs of tiny sibling sections."""
        if not is_markdown_file(filename):
            return []

        lines = content.split("\n")
        headings = _get_cached_parser(content).get_headings()
        ancestors: list[tuple[int, bool]] = []
        run: list[MarkdownSection] = []
        issues: list[Issue] = []

        def flush() -> None:
            if len(run) >= self._MIN_RUN:
                first = run[0]
                issues.append(
                    Issue(
                        rule_id=self.id,
                        message=(
                            f"Tiny-section run: {len(run)} consecutive "
                            f"level-{first.level} sections"
                        ),
                        line=first.start_line,
                        column=first.column,
                        end_column=first.end_column,
                        severity=self.severity,
                        confidence=self.default_confidence,
                        suggestion="Merge related sections or expand their content",
                    )
                )
            run.clear()

        for heading in headings:
            while ancestors and ancestors[-1][0] >= heading.level:
                ancestors.pop()
            excluded = self._excluded_title(heading.title) or any(
                ancestor_excluded for _, ancestor_excluded in ancestors
            )
            raw_body = "\n".join(lines[heading.start_line : heading.end_line])
            body = heading.content.strip()
            tiny = bool(
                heading.level > 1
                and not excluded
                and body
                and len(self._WORDS.findall(body)) <= self._MAX_WORDS
                and not re.search(r"\n\s*\n", raw_body)
                and not self._STRUCTURED_LINE.search(raw_body)
                and "`" not in raw_body
                and not self._LINK.search(raw_body)
            )
            if tiny and (not run or run[-1].level == heading.level):
                run.append(heading)
            else:
                flush()
                if tiny:
                    run.append(heading)
            ancestors.append((heading.level, excluded))

        flush()
        return issues
