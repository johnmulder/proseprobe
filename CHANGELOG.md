# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## 0.1.0 - Unreleased

This alpha includes 102 rules for reviewing Markdown, MDX and Python.
It runs on Python 3.11 or later without third-party runtime dependencies.
The [quick start](README.md#quick-start) shows how to run the CLI. Existing
source users should review stale baseline entries after upgrading.

### Added

- An offline benchmark for comparing edits to drafts from local models.
  It exports requests and blinded reading packets and scores saved responses.
- [Guidance for editing with local models](docs/agent-integration.md#a-single-pass-with-a-local-model)
  covers one edit from the brief and draft, a source check and a separate
  review of findings. The five profiles retain their existing selections.
- Experimental C010 explicit return-documentation conflicts and opt-in M012
  local Markdown files/fragments under an explicit project root.
- Source-bound review packets, actual runtime/diagnostic benchmark identities,
  and an explicit reviewed regression gate that preserves known mismatches.
- Separate human suggestion questions, explicitly reviewed revision-pair reports
  and conditional source-group uncertainty with unavailable-support reasons.
- A separately frozen 24-unit Python/Markdown source extension and licensed
  CommonMark extraction/masking conformance fixtures. Human claims are deferred.
- Experimental G039 repeated function-word and C009 stale Sphinx parameter
  checks, plus optional M011 same-document fragment checks under an explicit
  GitHub anchor policy that remains disabled by default.

- Production scan and cold-CLI benchmarks with cache/workload provenance,
  measured byte/file rates, and deterministic timing-calculation tests.

- Evaluation-only dataset adapters, pinned provenance and split validation,
  and a 300-unit external pilot prepared for blind human annotation.

- The ProseProbe CLI with `check`, `watch`, `rules`, `explain`, `init`, `version`,
  and `baseline` commands.
- 102 detection rules across vocabulary, structure, style, grammar, Python code,
  and Markdown markup categories.
- Markdown, MDX, and Python scanning with source-mapped prose blocks, sentences,
  docstrings, comments, and exact diagnostic spans.
- Built-in `general`, `technical-docs`, `academic`, `journalism`, and `business`
  profiles.
- Confidence levels, configurable severity, per-rule overrides, per-file ignores,
  custom vocabulary, thresholds, and validated rule selection.
- `.proseprobe.toml`, `[tool.proseprobe]`, and user-level configuration discovery.
- Line-scoped Markdown and Python suppression directives with rule-ID and
  category-prefix validation.
- Version 2 baselines with `create`, `update`, `prune`, and `summary` maintenance
  actions; version 1 baselines remain readable and migrate when written.
- Text, JSON, JSON Lines, and SARIF output with versioned structured schemas.
- Standard-input scanning with a virtual filename for generated documents.
- Parallel, deterministic directory scanning that respects nested `.gitignore`
  rules and negation.
- Canonical rule metadata plus generated rule-reference tables checked by CI.
- A portable Agent Skill, provider-neutral agent integration guide, and
  repo-local Codex marketplace plugin.
- A pre-commit hook definition and GitHub Actions checks for Python
  3.11, 3.12, and 3.13.
- Property-based tests, a reviewed rule-quality corpus, coverage enforcement,
  throughput benchmarks, startup and memory probes, and TDD Makefile targets.
- A `py.typed` marker for PEP 561 type checking support.

### Changed

- V001 preserves additional explicit literal and technical constructions and
  omits six potentially meaning-changing synonym suggestions.
- Agent integration guidance now defines an advisory review with intentional
  and uncertain dispositions, paragraph-level edit reasons, and a stopping rule.

- Limited C004 executable placeholders to a finite set of complete literal
  messages; specific rejection instructions no longer qualify. Bare comment
  markers now highlight the marker token without comment syntax or punctuation.
- Validated full prose predicates and attached comparison evidence against
  original source; classified executable placeholders through Python syntax
  and recognized narrow abstract/typing contracts.
- Checked explicit variadic parameter kinds and withheld unsupported vocabulary
  replacements without changing their detections or rewriting files.
- Reported automatic configuration errors, stopped discovery at the starting
  Git root, aligned explicit Python filename casing, and declared SARIF Unicode
  code-point columns. Watch detects nanosecond/size changes in either direction.
- Counted reviewed clean source coverage separately from detection denominators.
- Precomputed configured vocabulary patterns and hoisted replacement patterns
  after profiling. Complete finding records are preserved with less scan work.

- Deferred rule catalog imports until registry construction so version/help
  avoid loading detection implementations while scans retain the complete catalog.

- Separated evaluation coverage, exact starts, full spans, and reviewed semantic
  detection; added sparse external annotation regions and denominator-aware reports.

- Shared explicit scan policy between the CLI and quality evaluation, with
  isolated production-policy measurements and JSON corpus provenance.

- Renamed the project, distribution, import package, executable, configuration,
  directives, baseline, integrations, and metadata to ProseProbe/`proseprobe`.
- Shared and bounded Python and Markdown parsing caches across applicable rules.
- Preserved Markdown paragraph, heading, list, block-quote, code, HTML, table,
  front-matter, and MDX/JSX boundaries during prose analysis.
- Applied vocabulary, grammar, structure, and style rules to source-mapped Python
  docstrings and comments while keeping Python-specific rule ownership narrow.
- Unified `check` and `watch` selection, severity, confidence, baseline, and text
  reporting behavior.
- Based baseline identity on repository-relative paths and normalized source
  context instead of diagnostic wording or line numbers.
- Made configuration reject unknown keys and rules, invalid thresholds, blank
  patterns, and ambiguous severity settings.
- Expanded rule metadata, help output, and effective-configuration reporting.

### Fixed

- S002 now finds valid pairs after a hard break or code span and stops at
  sentence endings inside Markdown emphasis. G003 can detect a later chain
  on the same line as a task list. V009 avoids suggesting `can` in questions
  such as “Do users have the ability to retry?”
- `make clean` and `make build` preserve local trials under `.cache/` and
  downloaded inputs under `downloads/`.

- G002 checks word boundaries. G003 recognizes common lists with a shared
  verb. S002 respects sentence and code boundaries. G011 and G012 retain
  phrases across soft wraps. Literal contraction checks accept curly apostrophes.
- V001, V009, V011 and G029 withhold more suggestions that would change
  meaning or break a sentence. G029 can ask about certainty. Review stale
  entries with `baseline summary` after upgrading.
- Markdown fences and raw HTML no longer hide later prose through nested
  syntax. Phrase checks respect masked code and real word boundaries.
- Baselines and evaluation use scanner line boundaries. File changes or read
  failures during baseline comparison stop the scan before a write.
- Directory discovery skips matching folders and reports unreadable files.
  Watch retries failed batches and keeps the original exclusion roots.
- Malformed configuration and invalid UTF-8 input now return the documented
  exit codes. Configuration display includes vocabulary and thresholds.
- Mixed quote detection skips internal apostrophes. Vocabulary suggestions
  preserve sentence-initial capitals and omit unsafe substitutions in recognized
  contexts, including some quotations and technical terms.

- Preserved V001 technical `key` occurrences in supported duplicate and record
  phrases, `key path`, and complete ASCII long-option names. Generic or ambiguous
  uses, option values, and nearby vocabulary remain reviewable. Matching stays
  within one prose region; existing profiles, baselines, and corpus contracts
  are unchanged.

- Preserved explicitly defined single quoted headwords in V001 without
  exempting ordinary quotations, nearby vocabulary, or unrelated technical uses.

- Preserved fixed separators in copula, hedge, cutoff, attribution, and stakes
  regex phrases across wrapping while retaining evidence and clause policy.

- Preserved supported literal catalog phrases across wrapping in grammar,
  promotional, conclusion, and corporate-context checks with complete spans.

- Required claim-local comparisons and tested bounds for V015/V016 exemptions.
- Preserved reviewed technical vocabulary spans while retaining generic uses,
  literal-quotation alerts, and explicit whole-line vocabulary configuration.
- Selected longest V002/G009 phrases per occurrence across wrapping while
  preserving independently selected rule IDs and structured output contracts.

- Distinguished independent qualified clauses from hedge stacks, retaining
  high confidence for precise redundant pairs and medium confidence for ambiguity.

- Matched supported replacement phrases across layout wrapping without joining
  masked content, and included complete multiline matches in baseline identity.

- Parsed Markdown fence information strings with attributes while preserving
  code masking and closing-delimiter validation.

- Converted Python AST byte offsets to character positions for Unicode
  docstrings and string-literal locations.

- Applied Git ignores consistently to relative directory scans while preserving
  caller-facing paths and explicit-file overrides.

- Preserved the statistical term `robust regression` in V001 and omitted
  base-form replacement suggestions for inflected forms of `implement`.
- Removed duplicate same-rule findings from overlapping patterns.
- Reduced false positives for progressive verbs, technical gerunds, ordinary
  release dates, literal gap or dilemma references, restructuring terms, and
  evidence-backed claims.
- Reported malformed Markdown links, reference definitions, templates, unclosed
  fences, and skipped heading levels at their source locations.
- Preserved source columns and sentence boundaries through wrapped Markdown and
  Python prose.

### Removed

- Auto-fix behavior and its `--fix`, `--dry-run`, and `--interactive` options.
- The fixer module and `fixable` rule metadata.
- All third-party runtime dependencies; ProseProbe uses the Python standard
  library at runtime.
