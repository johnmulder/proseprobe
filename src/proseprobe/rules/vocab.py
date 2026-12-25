"""Vocabulary detection rules (V001-V011 and V013-V017)."""

import re
from typing import ClassVar

from proseprobe.data.phrases import (
    COLLABORATIVE_PHRASES,
    GRANDIOSE_STAKES_PHRASES,
    INFLAMMATORY_CLICHE_PHRASES,
    KNOWLEDGE_CUTOFF_PATTERNS,
    NEEDLESS_INTENSIFIER_REPLACEMENTS,
    PROMOTIONAL_PHRASES,
    REDUNDANT_MODIFIER_REPLACEMENTS,
    REDUNDANT_PAIR_REPLACEMENTS,
    TREND_OVERCLAIM_PHRASES,
    VERBOSE_VERB_PHRASE_REPLACEMENTS,
    WEASEL_PHRASES,
    WORDY_PHRASE_REPLACEMENTS,
)
from proseprobe.data.vocabulary import (
    AI_VOCABULARY,
    AI_VOCABULARY_TIER1,
    AI_VOCABULARY_TIER2,
    AI_VOCABULARY_TIER3,
    VOCABULARY_SUGGESTIONS,
)
from proseprobe.parsers.markdown import is_example_line
from proseprobe.parsers.prose import (
    ProseSentence,
    iter_prose_sentences,
    matches_source_line,
)
from proseprobe.rules._phrases import (
    _FINITE_CLAUSE,
    _claim_scope,
    _quoted_word_positions,
    iter_prose_regex_matches,
    longest_literal_phrase_issues,
    original_prose_slice,
)
from proseprobe.rules.base import Confidence, Issue, Rule, Severity

_MONTH = re.compile(
    r"\b(?:January|February|March|April|May|June|July|August|September|"
    r"October|November|December)\b",
    re.IGNORECASE,
)
_NAMED_SOURCE = re.compile(r"\b[A-Z][a-z]+ [A-Z][a-z]+\b")
_NUMBER = re.compile(r"\b\d+(?:\.\d+)?%?\b")
_LINK = re.compile(r"https?://|\[[^\]]+\]\([^)]+\)")
_QUANTITY_EVIDENCE = re.compile(
    r"\b(?:benchmark|measurement|report|study|survey)s?\b", re.IGNORECASE
)
_TESTED_BOUND = re.compile(
    r"(?:\b(?:across|during|for|in|over)\s+(?:(?:the|these|those)\s+)?"
    r"\d[\d,]*(?:\.\d+)?\s+"
    r"(?:tests?|trials?|test runs?|runs?|requests?|operations?|cases?|hours?|days?)\b"
    r"|\bunder\s+(?:our|the|these|this)\s+tested\s+"
    r"(?:conditions?|configuration|environment|setup)\b)",
    re.IGNORECASE,
)
_UNCERTAIN_TEST_SCOPE = re.compile(
    r"\b(?:benchmarks?|tests?|tested|trials?|observed|conditions?)\b", re.IGNORECASE
)


def _sentence_window_source(
    content: str,
    sentences: list[ProseSentence],
    index: int,
) -> str:
    """Return the adjacent same-scope sentence window as original source."""
    sentence = sentences[index]
    window = [
        candidate
        for candidate in sentences[max(0, index - 1) : index + 2]
        if candidate.scope_id == sentence.scope_id
    ]
    return " ".join(candidate.source_text(content) for candidate in window)


def _has_sentence_evidence(
    content: str,
    sentences: list[ProseSentence],
    index: int,
) -> bool:
    source = _sentence_window_source(content, sentences, index)
    numbers = _NUMBER.findall(source)
    return bool(
        _LINK.search(source)
        or _MONTH.search(source)
        or _NAMED_SOURCE.search(source)
        or "%" in source
        or len(numbers) >= 2
    )


def _has_tested_bound(
    sentence: ProseSentence,
    source: str,
    filename: str,
    start: int,
    end: int,
) -> bool:
    """Require a source-backed bound to modify this particular observation."""
    first, last = _claim_scope(source, start, end)
    for bound in iter_prose_regex_matches(sentence, source, filename, _TESTED_BOUND):
        if not first <= bound.start() < bound.end() <= last:
            continue
        if bound.end() <= start and not original_prose_slice(
            sentence, source, filename, first, bound.start()
        ).strip(" \t\r\n,"):
            return True
        if bound.start() >= end and not _FINITE_CLAUSE.search(
            source[end : bound.start()]
        ):
            return True
    return False


def _has_quantity_evidence(
    content: str,
    sentences: list[ProseSentence],
    index: int,
) -> bool:
    """Return whether the local source supplies quantitative context."""
    source = _sentence_window_source(content, sentences, index)
    return bool(
        _NUMBER.search(source)
        or _LINK.search(source)
        or _MONTH.search(source)
        or _NAMED_SOURCE.search(source)
        or _QUANTITY_EVIDENCE.search(source)
    )


_DECISION_COMPOUND = re.compile(
    r"\s+(?:boundary|matrix|model|rule|table|tree)\b", re.IGNORECASE
)
_VERB_COMPLEMENT = re.compile(r"[*~]*\s+[*~]*(?:of|about|for|into)\b", re.IGNORECASE)
# A short inverted subject or intervening adverbs can separate auxiliary and verb.
_BEFORE_CAN = re.compile(
    r"\b(?:can(?:not)?|could|may|might|must|shall|should|will|would|to|do|does|did"
    r"|(?:do|does|did)\s+[\w-]+"
    r"|\w+n['\u2019]t|['\u2019]ll)"
    r"(?:\s+(?:I|you|we|he|she|it|they|(?:the|my|our|your|his|her|their)\s+\w+))?"
    r"(?:\s+(?:not|never|yet|still|always|also|even|ever|soon|quite|now|often|"
    r"then|sometimes|already|just|[\w-]+ly))*\s+$",
    re.IGNORECASE,
)


def _incompatible_prefix(prefix: str, suggestion: str) -> bool:
    """Avoid leaving an incompatible article or a second modal verb."""
    if suggestion == "can" and _BEFORE_CAN.search(re.sub(r"[*~_]", "", prefix)):
        return True
    article = re.search(r"\b(an?)\s+$", prefix, re.IGNORECASE)
    if not article:
        return False
    # These table entries start with a consonant sound despite the initial u.
    return any(
        (article.group(1).lower() == "an")
        != (
            choice[0] in "aeiou"
            and not choice.startswith(("use", "using", "unique", "unanimous"))
        )
        for choice in suggestion.split(", ")
    )


def _has_literal_suffix(
    sentence: ProseSentence,
    source: str,
    filename: str,
    offset: int,
    pattern: re.Pattern[str],
) -> bool:
    """Check the following prose without bridging masked source."""
    suffix = pattern.match(sentence.text, offset)
    return (
        suffix is not None
        and pattern.fullmatch(
            original_prose_slice(sentence, source, filename, offset, suffix.end())
        )
        is not None
    )


def _replacement_phrase_issues(
    rule: Rule,
    content: str,
    filename: str,
    replacements: dict[str, str],
) -> list[Issue]:
    """Return exact prose findings for a fixed replacement table."""
    issues: list[Issue] = []
    patterns = [
        (
            phrase,
            re.compile(
                r"\b" + r"\s+".join(re.escape(word) for word in phrase.split()) + r"\b",
                re.IGNORECASE,
            ),
            replacement,
        )
        for phrase, replacement in replacements.items()
    ]
    quoted = _quoted_word_positions(content, filename)
    for sentence in iter_prose_sentences(content, filename):
        if sentence.context == "heading":
            continue
        source = sentence.source_text(content)
        for phrase, pattern, replacement in patterns:
            for match in pattern.finditer(sentence.text):
                original = original_prose_slice(
                    sentence, source, filename, *match.span()
                )
                if pattern.fullmatch(original) is None:
                    continue
                # Exclude compounds before adjusting or withholding any advice.
                if phrase.endswith(" decision") and _has_literal_suffix(
                    sentence, source, filename, match.end(), _DECISION_COMPOUND
                ):
                    continue
                start_line, start_column = sentence.source_position(match.start())
                suggestion: str | None = replacement
                if (
                    (start_line, start_column) in quoted
                    or _incompatible_prefix(sentence.text[: match.start()], replacement)
                    or (
                        phrase.endswith((" analysis", " explanation"))
                        and _has_literal_suffix(
                            sentence, source, filename, match.end(), _VERB_COMPLEMENT
                        )
                    )
                ):
                    suggestion = None
                elif match.start() == 0 and match.group()[0].isupper():
                    suggestion = replacement.capitalize()
                end_line, end_column = sentence.source_position(match.end())
                issues.append(
                    Issue(
                        rule_id=rule.id,
                        message=f"{rule.name.capitalize()}: '{' '.join(match.group().split())}'",
                        line=start_line,
                        column=start_column,
                        end_line=end_line if end_line != start_line else None,
                        end_column=end_column,
                        severity=rule.severity,
                        confidence=rule.default_confidence,
                        suggestion=suggestion,
                    )
                )

    return sorted(issues, key=lambda issue: (issue.line, issue.column))


class AIVocabularyRule(Rule):
    """V001: Detect overused and clichéd vocabulary."""

    id = "V001"
    name = "Overused Vocabulary"
    description = "Detects overused and clichéd words"
    severity = Severity.WARNING

    applies_to: ClassVar[set[str]] = {"markdown", "python"}
    content_scope = "prose"

    # Patterns for words that need suffix matching (verbs, etc.)
    _WORD_PATTERNS: ClassVar[dict[str, str]] = {
        "delve": r"delv(?:e|es|ed|ing)",
        "embark": r"embark(?:s|ed|ing)?",
        "foster": r"foster(?:s|ed|ing)?",
        "garner": r"garner(?:s|ed|ing)?",
        "harness": r"harness(?:es|ed|ing)?",
        "leverage": r"leverag(?:e|es|ed)",
        "navigate": r"navigat(?:e|es|ed|ing)",
        "showcase": r"showcas(?:e|es|ed|ing)",
        "spearhead": r"spearhead(?:s|ed|ing)?",
        "streamline": r"streamlin(?:e|es|ed|ing)",
        "underscore": r"underscor(?:e|es|ed|ing)",
        "unravel": r"unravel(?:s|ed|ing)?",
        # Academic jargon (academic tropes)
        "problematize": r"problemati[zs](?:e|es|ed|ing)",
        "destabilize": r"destabili[zs](?:e|es|ed|ing)",
        "foreground": r"foreground(?:s|ed|ing)?",
        "situate": r"situate[sd]?|situating",
        "operationalize": r"operationali[zs](?:e|es|ed|ing)",
        "instantiate": r"instantiat(?:e|es|ed|ing)",
        "reconceptualize": r"reconceptuali[zs](?:e|es|ed|ing)",
        "facilitate": r"facilitat(?:e|es|ed|ing)",
        "utilize": r"utili[zs](?:e|es|ed|ing)",
        "demonstrate": r"demonstrat(?:e|es|ed|ing)",
        "implement": r"implement(?:s|ed|ing)?",
        # Narrow: only academic usage ("interrogate the assumptions"), not police/legal
        "interrogate": r"interrogat(?:e|es|ed|ing)\s+(?:the\s+)?(?:dominant|underlying|prevailing|assumed|notion|concept|assumption|premise|idea)s?",
        # Business jargon (business writing tropes)
        "incentivize": r"incentivi[zs](?:e|es|ed|ing)",
        "ideate": r"ideat(?:e|es|ed|ing)",
        "socialize": r"sociali[zs](?:e|es|ed|ing)\s+(?:the\s+)?(?:plan|idea|proposal|concept|strategy|approach|document|initiative|change|update|roadmap)",
        "best-in-class": r"best[- ]in[- ]class",
        "architect": r"architect(?:s|ed|ing)\s+(?:a|an|the|our|this|that|new|scalable|robust|modern|flexible)\s+\w+",
    }

    _TECHNICAL_KEY_PATTERNS: ClassVar[tuple[re.Pattern[str], ...]] = tuple(
        re.compile(pattern, re.IGNORECASE)
        for pattern in (
            r"\b(?:duplicate|record(?:\s+identity)?)\s+(?P<term>key)\b(?!\s+(?:(?:[*_~\[]|<[^>\n]+>)\s*)*(?:benefits?|features?|factors?|points?|ideas?|elements?|steps?|roles?|insights?)\b)",
            r"\b(?P<term>key)\s+paths?\b(?!\s+(?:(?:[*_~\[]|<[^>\n]+>)\s*)*(?:to|for|towards?)\b)",
        )
    )

    _TECHNICAL_PATTERNS: ClassVar[tuple[re.Pattern[str], ...]] = tuple(
        re.compile(pattern, re.IGNORECASE)
        for pattern in (
            # Preserve only explicit literal/named constructions, not whole sentences.
            r"\b(?P<term>tapestry)\s+(?:was|is|had\s+been|has\s+been)\s+(?:woven|embroidered|hung)\b",
            r"\b(?:woven|embroidered|medieval)\s+(?P<term>tapestry)\b",
            r"\b(?:Old|New)(?:\*\*|__)?\s+(?P<term>Testament)\b",
            r"\b(?P<term>dynamic)\s+(?:dispatch|typing|linking|programming|allocation)\b",
            r"\b(?P<term>ecosystem)\s+(?:biodiversity|restoration)\b",
            r"\b(?:network|memory|radio|channel)\s+(?P<term>bandwidth)\b",
            r"\b(?P<term>robust)\s+regressions?\b",
            r"\bstatistically\s+(?P<term>significant)\b",
            r"\b(?P<term>fundamental)\s+theorem\s+of\s+(?:calculus|algebra|arithmetic)\b",
            r"\b(?:hash[ -]table|dictionary|mapping|primary|foreign|cache|encryption|decryption|public|private|API|SSH)\s+(?P<term>key)\b(?!\s+(?:benefit|feature|factor|point|idea|element|step)\b)",
            r"\bhash[ -]tables?\s+(?:stores?|maps?|indexes?|contains?)\s+(?:(?:each|the|a|its|these|those)\s+)?(?P<term>key)\b(?!\s+(?:benefit|feature|factor|point|idea|element|step)\b)",
            r"\b(?P<term>key)[- ]value\b",
            r"\b(?P<term>implement(?:s|ed|ing)?)\s+(?:in|using)\s+(?P<quote>`{1,2})?(?:C\+\+|C#|C|Python|Rust|JavaScript|TypeScript|Java|Go|Ruby|Swift|Kotlin|Julia|Haskell)(?(quote)(?P=quote)|(?=[\s.,;:!?)]|$))",
            r"\b(?P<term>implement(?:s|ed|ing)?)\s+(?:(?:the|a|an|this|that|our)\s+)?(?:(?:same|buffer|iterator|iteration|mapping|sequence|network|binary|streaming)\s+)?(?:protocol|interface)\b",
        )
    )

    _LONG_OPTION: ClassVar[re.Pattern[str]] = re.compile(
        r"(?:^|(?<=[\s(\"'\[{]))--[a-z0-9]+(?:[-_][a-z0-9]+)*"
        r"(?=$|[\s=,;:!?)\]}'\"]|\.(?=\s|$))",
        re.IGNORECASE | re.ASCII,
    )
    _OPTION_KEY: ClassVar[re.Pattern[str]] = re.compile(
        r"\bkey\b", re.IGNORECASE | re.ASCII
    )

    _REVIEW_ONLY_PATTERNS: ClassVar[tuple[re.Pattern[str], ...]] = tuple(
        re.compile(pattern, re.IGNORECASE)
        for pattern in (
            r"\b(?P<term>delve)\s+into\b",
            r"\b(?P<term>dynamic)\s+(?:range\b|(?P<bold>\*\*|__)dispatch(?P=bold))",
            r"\bfilter\s+(?P<term>bandwidth)\b",
            r"\bunroll(?:s|ed|ing)?\s+(?:a|the)\s+(?P<term>tapestry)\b",
            r"\b(?P<term>groundbreaking|innovative)\b[*~]*,?\s+[*~]*new\b",
            r"\bnew\b[*~]*,?\s+[*~]*(?P<term>groundbreaking|innovative)\b",
        )
    )

    # These words also name punctuation, equipment or a physical process.
    # Require positive evidence for the sense that supports the synonym.
    _AMBIGUOUS: ClassVar[re.Pattern[str]] = re.compile(
        r"\b(?:underscores|harness|unraveling)\b", re.IGNORECASE
    )
    _FIGURATIVE: ClassVar[tuple[re.Pattern[str], ...]] = tuple(
        re.compile(pattern, re.IGNORECASE)
        for pattern in (
            r"\b(?:article|report|study|evidence|finding|result|example|case|this|it)"
            r"\s+(?P<term>underscores)\s+\w+",
            r"\b(?P<term>underscores)\s+the\s+(?:need|importance|risk)\b",
            r"(?:^|\b(?:we|they|you|to|can|will|should|must)\s+)(?P<term>harness)\s+(?:the\s+)?"
            r"(?:potential|expertise|data|(?:solar\s+|wind\s+)?(?:power|energy))\b",
            r"\b(?P<term>unraveling)\s+(?:the|a|this)\s+(?:mystery|puzzle|riddle)\b",
        )
    )

    _DEFINED_TERM_PATTERNS: ClassVar[tuple[re.Pattern[str], ...]] = tuple(
        re.compile(
            rf"{re.escape(opening)}(?P<term>\w+(?:-\w+)*){re.escape(closing)}"
            r"\s+(?:means|denotes|refers\s+to|is\s+defined\s+as)\s+\w",
            re.IGNORECASE,
        )
        for opening, closing in (
            ('"', '"'),
            ("'", "'"),
            ("“", "”"),
            ("\u2018", "\u2019"),
        )
    )

    @classmethod
    def _unsupported_suggestion_positions(
        cls, content: str, filename: str
    ) -> set[tuple[int, int]]:
        """Keep quoted words and incompatible literal uses available for review."""
        positions = _quoted_word_positions(content, filename)
        for sentence in iter_prose_sentences(content, filename):
            source = sentence.source_text(content)
            if cls._AMBIGUOUS.search(sentence.text):
                supported = {
                    match.start("term")
                    for pattern in cls._FIGURATIVE
                    for match in iter_prose_regex_matches(
                        sentence, source, filename, pattern
                    )
                }
                positions.update(
                    sentence.source_position(match.start())
                    for match in cls._AMBIGUOUS.finditer(sentence.text)
                    if match.start() not in supported
                )
            for pattern in cls._REVIEW_ONLY_PATTERNS:
                for match in iter_prose_regex_matches(
                    sentence, source, filename, pattern
                ):
                    positions.add(sentence.source_position(match.start("term")))
        return positions

    @classmethod
    def _preserved_positions(
        cls, content: str, filename: str
    ) -> set[tuple[int, int, int]]:
        """Find named technical uses and explicitly defined quoted headwords."""
        positions: set[tuple[int, int, int]] = set()
        for sentence in iter_prose_sentences(content, filename):
            raw = sentence.source_text(content)
            chars = list(raw)
            for prefix in re.finditer(r"(?m)^[ \t]*(?:>[ \t]*)*(?:#[ \t]*)?", raw):
                for index in range(prefix.start(), prefix.end()):
                    if chars[index] in {"#", ">"} and sentence.text[index].isspace():
                        chars[index] = " "
            context = "".join(chars)
            for pattern in cls._TECHNICAL_PATTERNS + cls._TECHNICAL_KEY_PATTERNS:
                for match in pattern.finditer(context):
                    start, end = match.span("term")
                    if (
                        sentence.text[start:end].casefold()
                        != match.group("term").casefold()
                    ):
                        continue
                    if (
                        pattern in cls._TECHNICAL_KEY_PATTERNS
                        and pattern.match(sentence.text, match.start()) is None
                    ):
                        continue
                    line, column = sentence.source_position(start)
                    end_line, end_column = sentence.source_position(end)
                    if line == end_line:
                        positions.add((line, column, end_column))
            for option in cls._LONG_OPTION.finditer(context):
                for match in cls._OPTION_KEY.finditer(option.group()):
                    start = option.start() + match.start()
                    end = option.start() + match.end()
                    if sentence.text[start:end].casefold() != match.group().casefold():
                        continue
                    line, column = sentence.source_position(start)
                    _, end_column = sentence.source_position(end)
                    positions.add((line, column, end_column))
            for pattern in cls._DEFINED_TERM_PATTERNS:
                for match in iter_prose_regex_matches(sentence, raw, filename, pattern):
                    start, end = match.span("term")
                    line, column = sentence.source_position(start)
                    _, end_column = sentence.source_position(end)
                    positions.add((line, column, end_column))
        return positions

    def __init__(
        self,
        allowed: set[str] | None = None,
        additional: set[str] | None = None,
        allowed_phrases: set[str] | None = None,
    ) -> None:
        super().__init__()
        self._allowed = {w.lower() for w in (allowed or set())}
        self._additional = {w.lower() for w in (additional or set())} - self._allowed
        self._vocabulary = AI_VOCABULARY | self._additional
        self._allowed_phrases = {p.lower() for p in (allowed_phrases or set())}
        self._patterns: list[tuple[str, re.Pattern[str]]] = []
        for word in sorted(self._vocabulary - self._allowed):
            if word in self._WORD_PATTERNS:
                pattern = rf"\b(?:{self._WORD_PATTERNS[word]})\b"
            else:
                pattern = rf"\b{re.escape(word)}\b"
            self._patterns.append((word, re.compile(pattern, re.IGNORECASE)))

    def check(self, content: str, filename: str) -> list[Issue]:
        """Check for overused vocabulary words."""
        issues: list[Issue] = []
        preserved_positions = self._preserved_positions(content, filename)
        unsupported_suggestions = self._unsupported_suggestion_positions(
            content, filename
        )
        sentence_starts = {
            (sentence.start_line, sentence.start_column)
            for sentence in iter_prose_sentences(content, filename)
        }
        for line_num, line in self.iter_lines(content, filename):
            line_lower = line.lower()

            # Skip entire line if it contains an allowed phrase
            if any(phrase in line_lower for phrase in self._allowed_phrases):
                continue

            for word, pattern in self._patterns:
                for match in pattern.finditer(line):
                    if not matches_source_line(content, line_num, match):
                        continue
                    if (
                        line_num,
                        match.start() + 1,
                        match.end() + 1,
                    ) in preserved_positions:
                        continue
                    suggestion = VOCABULARY_SUGGESTIONS.get(word)
                    matched_word = match.group().lower()
                    position = (line_num, match.start() + 1)
                    if suggestion is not None and (
                        (
                            word in self._WORD_PATTERNS
                            and matched_word not in {word, word.replace("ize", "ise")}
                        )
                        or position in unsupported_suggestions
                        or _NAMED_SOURCE.match(line, match.start())
                        or _incompatible_prefix(line[: match.start()], suggestion)
                        or any(
                            candidate.search(suggestion)
                            for _, candidate in self._patterns
                        )
                    ):
                        suggestion = None
                    message = f"Overused word: '{matched_word}'"
                    if suggestion:
                        if position in sentence_starts and match.group()[0].isupper():
                            suggestion = suggestion.capitalize()
                        message += f" → consider '{suggestion}'"

                    confidence = self._word_confidence(word)
                    if is_example_line(content, filename, line_num):
                        confidence = Confidence.LOW

                    issues.append(
                        Issue(
                            rule_id=self.id,
                            message=message,
                            line=line_num,
                            column=match.start() + 1,
                            end_column=match.end() + 1,
                            severity=self.severity,
                            confidence=confidence,
                            suggestion=suggestion,
                        )
                    )

        return issues

    @staticmethod
    def _word_confidence(word: str) -> Confidence:
        """Return confidence level based on vocabulary tier."""
        if word in AI_VOCABULARY_TIER1:
            return Confidence.HIGH
        if word in AI_VOCABULARY_TIER2:
            return Confidence.MEDIUM
        if word in AI_VOCABULARY_TIER3:
            return Confidence.LOW
        # Additional user-supplied words default to MEDIUM
        return Confidence.MEDIUM


class CollaborativePhrasesRule(Rule):
    """V002: Detect collaborative/chat-like phrases."""

    id = "V002"
    name = "Collaborative Phrases"
    description = "Detects chat-like communication patterns"
    severity = Severity.WARNING
    applies_to: ClassVar[set[str]] = {"markdown", "python"}
    content_scope = "prose"

    def check(self, content: str, filename: str) -> list[Issue]:
        """Check for collaborative phrases."""
        return longest_literal_phrase_issues(
            self, content, filename, COLLABORATIVE_PHRASES, "Collaborative phrase"
        )


class KnowledgeCutoffRule(Rule):
    """V003: Detect knowledge cutoff disclaimers."""

    id = "V003"
    name = "Knowledge Cutoff"
    description = "Detects temporal/knowledge cutoff disclaimers"
    severity = Severity.INFO
    applies_to: ClassVar[set[str]] = {"markdown", "python"}
    content_scope = "prose"

    def check(self, content: str, filename: str) -> list[Issue]:
        """Check for knowledge cutoff patterns."""
        issues: list[Issue] = []
        reported_line_patterns: set[tuple[int, str]] = set()
        for sentence in iter_prose_sentences(content, filename):
            source = sentence.source_text(content)
            for pattern in KNOWLEDGE_CUTOFF_PATTERNS:
                match = next(
                    iter_prose_regex_matches(
                        sentence, source, filename, re.compile(pattern, re.IGNORECASE)
                    ),
                    None,
                )
                if match:
                    line, column = sentence.source_position(match.start())
                    if (line, pattern) in reported_line_patterns:
                        continue
                    reported_line_patterns.add((line, pattern))
                    end_line, end_column = sentence.source_position(match.end())
                    phrase = " ".join(match.group().split())
                    issues.append(
                        Issue(
                            rule_id=self.id,
                            message=f"Knowledge cutoff phrase: '{phrase}'",
                            line=line,
                            column=column,
                            end_line=end_line if end_line != line else None,
                            end_column=end_column,
                            severity=self.severity,
                        )
                    )

        return issues


class PromotionalLanguageRule(Rule):
    """V004: Detect promotional/puffery language."""

    id = "V004"
    name = "Promotional Language"
    description = "Detects puffery and marketing speak"
    severity = Severity.WARNING
    applies_to: ClassVar[set[str]] = {"markdown", "python"}
    content_scope = "prose"

    def check(self, content: str, filename: str) -> list[Issue]:
        """Check for promotional language."""
        issues = longest_literal_phrase_issues(
            self, content, filename, PROMOTIONAL_PHRASES, "Promotional language"
        )
        issues.extend(
            longest_literal_phrase_issues(
                self,
                content,
                filename,
                INFLAMMATORY_CLICHE_PHRASES,
                "Inflammatory cliché",
            )
        )
        return sorted(issues, key=lambda issue: (issue.line, issue.column))


class WeaselWordsRule(Rule):
    """V005: Detect weasel words and vague attributions."""

    id = "V005"
    name = "Weasel Words"
    description = "Detects vague attributions and weasel phrases"
    severity = Severity.INFO
    applies_to: ClassVar[set[str]] = {"markdown", "python"}
    content_scope = "prose"

    def check(self, content: str, filename: str) -> list[Issue]:
        """Check for weasel words."""
        issues: list[Issue] = []
        sentences = iter_prose_sentences(content, filename)
        for index, sentence in enumerate(sentences):
            source = sentence.source_text(content)
            for pattern in WEASEL_PHRASES:
                match = next(
                    iter_prose_regex_matches(
                        sentence, source, filename, re.compile(pattern, re.IGNORECASE)
                    ),
                    None,
                )
                if match:
                    line, column = sentence.source_position(match.start())
                    end_line, end_column = sentence.source_position(match.end())
                    phrase = " ".join(match.group().split())
                    issues.append(
                        Issue(
                            rule_id=self.id,
                            message=f"Weasel phrase: '{phrase}'",
                            line=line,
                            column=column,
                            end_line=end_line if end_line != line else None,
                            end_column=end_column,
                            severity=self.severity,
                            confidence=(
                                Confidence.LOW
                                if _has_sentence_evidence(content, sentences, index)
                                else self.default_confidence
                            ),
                        )
                    )

        return issues


# ---------- Phase 10: V006-V007 ----------


class GrandioseStakesRule(Rule):
    """V006: Detect inflated importance claims."""

    id = "V006"
    name = "Grandiose Stakes"
    description = (
        "Detects inflated stakes ('fundamentally reshape', 'define the next era')"
    )
    severity = Severity.WARNING
    applies_to: ClassVar[set[str]] = {"markdown", "python"}
    content_scope = "prose"

    def check(self, content: str, filename: str) -> list[Issue]:
        """Check for inflated importance claims."""
        issues: list[Issue] = []
        reported_line_patterns: set[tuple[int, str]] = set()
        for sentence in iter_prose_sentences(content, filename):
            source = sentence.source_text(content)
            for pattern in GRANDIOSE_STAKES_PHRASES:
                match = next(
                    iter_prose_regex_matches(
                        sentence, source, filename, re.compile(pattern, re.IGNORECASE)
                    ),
                    None,
                )
                if match:
                    line, column = sentence.source_position(match.start())
                    if (line, pattern) in reported_line_patterns:
                        continue
                    reported_line_patterns.add((line, pattern))
                    end_line, end_column = sentence.source_position(match.end())
                    phrase = " ".join(match.group().split())
                    issues.append(
                        Issue(
                            rule_id=self.id,
                            message=f"Grandiose stakes: '{phrase}'",
                            line=line,
                            column=column,
                            end_line=end_line if end_line != line else None,
                            end_column=end_column,
                            severity=self.severity,
                        )
                    )
        return issues


class InventedConceptLabelsRule(Rule):
    """V007: Detect compound analytical labels used as established terms."""

    id = "V007"
    name = "Invented Concept Labels"
    description = "Detects '[noun] paradox/trap/creep' pseudo-analytical labels"
    severity = Severity.INFO
    config_key = "thresholds.invented_concept_labels"
    applies_to: ClassVar[set[str]] = {"markdown", "python"}
    content_scope = "prose"

    _suffixes: ClassVar[list[str]] = [
        "paradox",
        "trap",
        "creep",
        "divide",
        "vacuum",
        "inversion",
        "deficit",
        "gap",
        "spiral",
        "dilemma",
    ]
    _LITERAL_REFERENCE_HEADS: ClassVar[frozenset[str]] = frozenset(
        {
            "a",
            "an",
            "another",
            "any",
            "each",
            "either",
            "every",
            "her",
            "his",
            "its",
            "my",
            "neither",
            "no",
            "one",
            "other",
            "our",
            "some",
            "that",
            "the",
            "their",
            "these",
            "this",
            "those",
            "what",
            "which",
            "whose",
            "your",
        }
    )
    _LITERAL_REFERENCE_SUFFIXES: ClassVar[frozenset[str]] = frozenset(
        {"gap", "dilemma"}
    )

    def __init__(self, threshold: int = 2) -> None:
        super().__init__()
        self._threshold = threshold
        suffix_group = "|".join(self._suffixes)
        self._pattern = re.compile(rf"\b(\w+)\s+({suffix_group})\b", re.IGNORECASE)

    def check(self, content: str, filename: str) -> list[Issue]:
        """Check content for rule violations."""
        issues: list[Issue] = []
        matches: list[tuple[int, int, int, str]] = []

        for line_num, line in self.iter_lines(content, filename):
            for match in self._pattern.finditer(line):
                if not matches_source_line(content, line_num, match):
                    continue
                head = match.group(1).casefold()
                if (
                    head == "s"
                    and match.start(1) > 0
                    and line[match.start(1) - 1] in {"'", "\u2019"}
                ):
                    continue
                suffix = match.group(2).casefold()
                if (
                    head in self._LITERAL_REFERENCE_HEADS
                    and suffix in self._LITERAL_REFERENCE_SUFFIXES
                ):
                    continue
                matches.append(
                    (line_num, match.start() + 1, match.end() + 1, match.group())
                )

        if len(matches) >= self._threshold:
            for line_num, col, end_col, text in matches:
                issues.append(
                    Issue(
                        rule_id=self.id,
                        message=f"Invented concept label: '{text}'",
                        line=line_num,
                        column=col,
                        end_column=end_col,
                        severity=self.severity,
                    )
                )

        return issues


# ---------- Phase 1 (Journalism Tropes): V008 ----------


class TrendOverclaimRule(Rule):
    """V008: Detect unsubstantiated trend claims."""

    id = "V008"
    name = "Trend Overclaim"
    description = "Detects 'more and more people', 'a growing number of' trend claims"
    severity = Severity.INFO
    applies_to: ClassVar[set[str]] = {"markdown", "python"}
    content_scope = "prose"

    def check(self, content: str, filename: str) -> list[Issue]:
        """Check for unsubstantiated trend claims."""
        issues: list[Issue] = []
        sentences = iter_prose_sentences(content, filename)
        for index, sentence in enumerate(sentences):
            for pattern in TREND_OVERCLAIM_PHRASES:
                match = re.search(pattern, sentence.text, re.IGNORECASE)
                if match:
                    line, column = sentence.source_position(match.start())
                    end_line, end_column = sentence.source_position(match.end())
                    assert line == end_line
                    issues.append(
                        Issue(
                            rule_id=self.id,
                            message=f"Trend overclaim: '{match.group()}'",
                            line=line,
                            column=column,
                            end_column=end_column,
                            severity=self.severity,
                            confidence=(
                                Confidence.LOW
                                if _has_sentence_evidence(content, sentences, index)
                                else self.default_confidence
                            ),
                        )
                    )
        return issues


class WordyPhraseRule(Rule):
    """V009: Detect wordy phrases with direct replacements."""

    id = "V009"
    name = "Wordy Phrase"
    description = "Detects wordy phrases with concise replacements"
    severity = Severity.INFO
    default_confidence = Confidence.HIGH
    applies_to: ClassVar[set[str]] = {"markdown", "python"}
    content_scope = "prose"

    def check(self, content: str, filename: str) -> list[Issue]:
        """Check prose for wordy phrases."""
        return _replacement_phrase_issues(
            self, content, filename, WORDY_PHRASE_REPLACEMENTS
        )


class RedundantPairRule(Rule):
    """V010: Detect fixed redundant word pairs."""

    id = "V010"
    name = "Redundant Pair"
    description = "Detects fixed phrases containing redundant words"
    severity = Severity.INFO
    default_confidence = Confidence.HIGH
    applies_to: ClassVar[set[str]] = {"markdown", "python"}
    content_scope = "prose"

    def check(self, content: str, filename: str) -> list[Issue]:
        """Check prose for fixed redundant pairs."""
        return _replacement_phrase_issues(
            self, content, filename, REDUNDANT_PAIR_REPLACEMENTS
        )


class VerboseVerbPhraseRule(Rule):
    """V011: Detect verbose verb phrases with direct replacements."""

    id = "V011"
    name = "Verbose Verb Phrase"
    description = "Detects curated weak verbs with abstract-noun complements"
    severity = Severity.INFO
    default_confidence = Confidence.HIGH
    applies_to: ClassVar[set[str]] = {"markdown", "python"}
    content_scope = "prose"

    def check(self, content: str, filename: str) -> list[Issue]:
        """Check prose for verbose verb phrases."""
        return _replacement_phrase_issues(
            self, content, filename, VERBOSE_VERB_PHRASE_REPLACEMENTS
        )


class RedundantModifierRule(Rule):
    """V013: Detect strongly redundant modifier combinations."""

    id = "V013"
    name = "Redundant Modifier"
    description = "Detects modifiers redundant with the words they modify"
    severity = Severity.INFO
    default_confidence = Confidence.HIGH
    applies_to: ClassVar[set[str]] = {"markdown", "python"}
    content_scope = "prose"

    def check(self, content: str, filename: str) -> list[Issue]:
        """Check prose for redundant modifier combinations."""
        return _replacement_phrase_issues(
            self, content, filename, REDUNDANT_MODIFIER_REPLACEMENTS
        )


class ImpreciseQuantityRule(Rule):
    """V014: Detect narrow vague-quantity phrases without local evidence."""

    id = "V014"
    name = "Imprecise Quantity"
    description = "Detects vague quantity phrases lacking measured context"
    severity = Severity.INFO
    default_confidence = Confidence.MEDIUM
    applies_to: ClassVar[set[str]] = {"markdown", "python"}
    content_scope = "prose"

    _QUANTITY: ClassVar[re.Pattern[str]] = re.compile(
        r"\b(?:a\s+(?:considerable|large|small)\s+number\s+of"
        r"|a\s+handful\s+of)\b",
        re.IGNORECASE,
    )

    def check(self, content: str, filename: str) -> list[Issue]:
        """Check prose for imprecise quantity phrases."""
        issues: list[Issue] = []
        sentences = iter_prose_sentences(content, filename)
        for index, sentence in enumerate(sentences):
            if sentence.context == "heading" or is_example_line(
                content, filename, sentence.start_line
            ):
                continue

            confidence = (
                Confidence.LOW
                if _has_quantity_evidence(content, sentences, index)
                else self.default_confidence
            )
            for match in iter_prose_regex_matches(
                sentence, sentence.source_text(content), filename, self._QUANTITY
            ):
                line, column = sentence.source_position(match.start())
                end_line, end_column = sentence.source_position(match.end())
                quantity = " ".join(match.group().split())
                issues.append(
                    Issue(
                        rule_id=self.id,
                        message=f"Imprecise quantity: '{quantity}'",
                        line=line,
                        column=column,
                        end_line=end_line,
                        end_column=end_column,
                        severity=self.severity,
                        confidence=confidence,
                        suggestion="Use a measured quantity or cite the source",
                    )
                )

        return issues


class UnboundedSuperlativeRule(Rule):
    """V015: Detect narrow superlative claims without a comparison set."""

    id = "V015"
    name = "Unbounded Superlative"
    description = "Detects curated superlative claims lacking local comparison"
    severity = Severity.INFO
    default_confidence = Confidence.LOW
    applies_to: ClassVar[set[str]] = {"markdown", "python"}
    content_scope = "prose"

    _CLAIM: ClassVar[re.Pattern[str]] = re.compile(
        r"\b(?:is|are|was|were|remains?)\s+"
        r"(?P<claim>(?:the\s+)?(?:best(?![- ]in[- ]class\b)|worst|fastest|"
        r"slowest|largest|smallest|highest|lowest|"
        r"(?:most|least)\s+(?:accurate|efficient|reliable|scalable|secure)))\b",
        re.IGNORECASE,
    )
    _COMPARISON_SET: ClassVar[re.Pattern[str]] = re.compile(
        r"\b(?:among|between|compared\s+(?:to|with)|out\s+of|within)\b"
        r"(?=\s+\w)"
        r"|\bof\s+(?:all|our|the|these|those|\d+|one|two|three|four|five|"
        r"six|seven|eight|nine|ten)\b(?=\s+\w)"
        r"|\bin\s+(?:our|the|this)\s+"
        r"(?:benchmark|comparison|evaluation|test)s?\b",
        re.IGNORECASE,
    )
    _LITERAL_CONTEXT: ClassVar[re.Pattern[str]] = re.compile(
        r"\b(?:avoid|do not|don't)\s+"
        r"(?:claim(?:ing)?|say(?:ing)?|writ(?:e|ing))\b"
        r"|\bthe (?:label|phrase|wording)\b",
        re.IGNORECASE,
    )
    _HYPOTHETICAL: ClassVar[re.Pattern[str]] = re.compile(
        r"\b(?:if|whether)\b", re.IGNORECASE
    )

    @classmethod
    def _has_comparison(
        cls, sentence: ProseSentence, source: str, filename: str, start: int, end: int
    ) -> bool:
        first, last = _claim_scope(source, start, end)
        for comparison in iter_prose_regex_matches(
            sentence, source, filename, cls._COMPARISON_SET
        ):
            if not first <= comparison.start() < comparison.end() <= last:
                continue
            if comparison.end() <= start and not _FINITE_CLAUSE.search(
                source[first : comparison.start()]
            ):
                return True
            if comparison.start() >= end and not _FINITE_CLAUSE.search(
                source[end : comparison.start()]
            ):
                return True
        return False

    def check(self, content: str, filename: str) -> list[Issue]:
        """Check prose for curated superlatives without a local comparison."""
        issues: list[Issue] = []
        sentences = iter_prose_sentences(content, filename)
        for sentence in sentences:
            if (
                sentence.context == "heading"
                or is_example_line(content, filename, sentence.start_line)
                or sentence.text.rstrip().endswith("?")
            ):
                continue

            source = sentence.source_text(content)
            if any(
                iter_prose_regex_matches(
                    sentence, source, filename, self._LITERAL_CONTEXT
                )
            ):
                continue
            for match in iter_prose_regex_matches(
                sentence, source, filename, self._CLAIM
            ):
                if self._HYPOTHETICAL.search(sentence.text[: match.start()]):
                    continue
                if self._has_comparison(
                    sentence, source, filename, match.start(), match.end()
                ):
                    continue
                claim_match = match.span("claim")
                line, column = sentence.source_position(claim_match[0])
                end_line, end_column = sentence.source_position(claim_match[1])
                claim = " ".join(match.group("claim").split())
                issues.append(
                    Issue(
                        rule_id=self.id,
                        message=f"Unbounded superlative: '{claim}'",
                        line=line,
                        column=column,
                        end_line=end_line,
                        end_column=end_column,
                        severity=self.severity,
                        confidence=self.default_confidence,
                        suggestion="Name the comparison set and supporting evidence",
                    )
                )

        return issues


class AbsoluteReliabilityClaimRule(Rule):
    """V016: Detect narrow absolute reliability claims without tested bounds."""

    id = "V016"
    name = "Absolute Reliability Claim"
    description = "Detects absolute reliability and security claims"
    severity = Severity.INFO
    default_confidence = Confidence.MEDIUM
    applies_to: ClassVar[set[str]] = {"markdown", "python"}
    content_scope = "prose"

    _CLAIM: ClassVar[re.Pattern[str]] = re.compile(
        r"\b(?:never\s+fails|always\s+succeeds|eliminates\s+all\s+errors)\b"
        r"|(?<!\w)100%\s+secure\b",
        re.IGNORECASE,
    )
    _LITERAL_CONTEXT: ClassVar[re.Pattern[str]] = re.compile(
        r"\b(?:avoid|do not|don't)\s+"
        r"(?:claim(?:ing)?|say(?:ing)?|writ(?:e|ing))\b"
        r"|\bthe (?:phrase|wording)\b",
        re.IGNORECASE,
    )

    def check(self, content: str, filename: str) -> list[Issue]:
        """Check prose for unbounded absolute reliability claims."""
        issues: list[Issue] = []
        sentences = iter_prose_sentences(content, filename)
        for sentence in sentences:
            if is_example_line(content, filename, sentence.start_line):
                continue
            source = sentence.source_text(content)
            if any(
                iter_prose_regex_matches(
                    sentence, source, filename, self._LITERAL_CONTEXT
                )
            ):
                continue

            for match in iter_prose_regex_matches(
                sentence, source, filename, self._CLAIM
            ):
                first, last = _claim_scope(source, match.start(), match.end())
                if _has_tested_bound(
                    sentence, source, filename, match.start(), match.end()
                ):
                    continue
                line, column = sentence.source_position(match.start())
                end_line, end_column = sentence.source_position(match.end())
                claim = " ".join(match.group().split())
                issues.append(
                    Issue(
                        rule_id=self.id,
                        message=f"Absolute reliability claim: '{claim}'",
                        line=line,
                        column=column,
                        end_line=end_line,
                        end_column=end_column,
                        severity=self.severity,
                        confidence=(
                            Confidence.LOW
                            if any(
                                first <= context.start() < context.end() <= last
                                for pattern in (_TESTED_BOUND, _UNCERTAIN_TEST_SCOPE)
                                for context in iter_prose_regex_matches(
                                    sentence, source, filename, pattern
                                )
                            )
                            else self.default_confidence
                        ),
                        suggestion="State the tested scope and observed result",
                    )
                )

        return issues


class NeedlessIntensifierRule(Rule):
    """V017: Detect a narrow set of debatable intensifier combinations."""

    id = "V017"
    name = "Needless Intensifier"
    description = "Detects curated intensifier combinations with direct edits"
    severity = Severity.INFO
    default_confidence = Confidence.LOW
    applies_to: ClassVar[set[str]] = {"markdown", "python"}
    content_scope = "prose"

    def check(self, content: str, filename: str) -> list[Issue]:
        """Check prose for curated needless intensifiers."""
        return _replacement_phrase_issues(
            self, content, filename, NEEDLESS_INTENSIFIER_REPLACEMENTS
        )
