# Configuration Reference

ProseProbe can be configured via a `.proseprobe.toml` file or the `[tool.proseprobe]` section of `pyproject.toml`.

## Config File Discovery

Config files are discovered in this order:

1. `--config` CLI argument
2. `.proseprobe.toml` in current directory
3. `pyproject.toml` in current directory with `[tool.proseprobe]` section
4. `.proseprobe.toml` in parent directories (up to git root)
5. `~/.config/proseprobe/config.toml`

Search includes the Git root and stops there, including when launched at that
root. A `.git` directory or worktree marker file defines the boundary. Explicit
`--config` paths remain independent of automatic discovery. An unreadable or
malformed current-directory `pyproject.toml` produces a configuration error
with exit code 2, even if its tool section cannot be determined.

Directory scanning in Git worktrees also respects `.gitignore` patterns, including nested
`.gitignore` files in subdirectories. Patterns are applied in parent-to-child
order, and negation (`!pattern`) can re-include files that were ignored by
earlier matches.

## Configuration Options

Explicit Python paths and stdin virtual filenames recognize `.py` suffixes
regardless of casing. Directory discovery retains the configured glob behavior;
use an include pattern such as `*.PY` when that pattern is needed. Exclusions
and per-file ignore patterns keep their existing matching semantics.

### Built-in Profiles

Profiles are fixed presets for rule selection, minimum severity, and minimum
confidence:

```toml
[tool.proseprobe]
profile = "technical-docs"
```

| Profile | Selected rules | Minimum severity | Minimum confidence |
|---------|----------------|------------------|--------------------|
| `general` | General prose rules | `info` | `medium` |
| `technical-docs` | General plus technical-documentation rules | `info` | `low` |
| `academic` | General plus academic rules | `info` | `medium` |
| `journalism` | General plus journalism rules | `info` | `medium` |
| `business` | General plus business rules | `info` | `low` |

The exact classification is:

- general: `G001`-`G009`, `G015`, `S001`-`S016`, `T001`-`T007`, and
  `V001`-`V007`;
- technical documentation: `C001`-`C004`, `C007`-`C008`, `G016`-`G017`, `G019`, `G022`, `G024`-`G025`, `G029`, `G031`, `G037`,
  `M001`-`M010`, `S022`, `S025`, `S028`, `T010`, `T012`, `T014`-`T016`,
  `V009`-`V011`, `V013`-`V014`, and `V016`;
- academic: `G011`-`G013`, `S018`, and `T008`;
- journalism: `G010`, `S017`, and `V008`;
- business: `G014` and `S019`-`S021`.

Each specialized profile includes the general set plus its listed rules.
Running without a profile preserves the all-category selection, warning
minimum severity, and low minimum confidence.

`C006`, `C009`, `C010`, `G038`, `G039`, `M011`, `M012`, `S029`, `T013`, `V015`, and `V017`
are experimental and are not
included in any built-in profile. Enable an experimental rule explicitly,
including its informational severity and low confidence:

```toml
[tool.proseprobe]
select = ["G038"]
minimum_severity = "info"
min_confidence = "low"
```

### Explicit local-link context

`local_links` defaults to `false`; `project_root` defaults to absent and
`local_link_exclude` defaults to an empty path-pattern list. Enabling local
checks requires an explicit existing project directory. A relative root in a
configuration file resolves against that file's directory. Direct Python
`Config` construction requires an absolute root; no root is derived from cwd.
The declared root is validated even while the feature is off. `--show-config`
prints the effective flag, normalized root and exclusions. These settings are
the context prerequisite for experimental M012. A severity override alone does
not enable it while `local_links` is false.

```toml
[tool.proseprobe]
local_links = true
project_root = "."
local_link_exclude = ["generated/**"]
markdown_anchor_style = "github"
select = ["M012"]
minimum_severity = "info"
```

Literal relative `.md`/`.markdown` destinations resolve against the source file
inside this root. Exclusions match root-relative paths before and after static
symlink resolution. Queries, root-relative/generated routes and unsupported
renderers remain outside the check. Fragment checks require the explicit GitHub
policy; file existence checks also work with the anchor style off. Unreadable
or unsupported fragment targets produce a validation advisory. Each scan reads
repeated targets once and resets its target cache for the next scan.

Filesystem scans supply absolute source identity while preserving reported
paths. Virtual stdin supports local links only with an absolute `--filename`
inside the configured root. Target reads do not change files-checked counts
and can include targets omitted by source-file discovery. No network is used.

### Markdown fragment policy

`markdown_anchor_style` defaults to `"off"`. Set it to `"github"` to enable
experimental M011 same-document fragment checks, and include informational
findings or select M011 with an appropriate severity override. A severity
override alone cannot enable a renderer that remains off.

```toml
[tool.proseprobe]
markdown_anchor_style = "github"
minimum_severity = "info"
select = ["M011"]
```

Only the declared static GitHub anchor policy is supported. Generated Liquid
or MDX anchors and other renderer dialects require separate review. The rule
does not fetch destinations. `--show-config` displays the effective anchor style.

### File Patterns

```toml
[tool.proseprobe]
# Glob patterns for files to include
include = ["*.md", "*.mdx", "*.markdown", "*.py"]

# Glob patterns for files to exclude
exclude = ["venv/**", ".venv/**", "node_modules/**", ".git/**"]
```

`include` requires nonblank glob patterns relative to the scan root.
Use `**` as a whole path component, as in `docs/**/*.md`. A pattern
containing a NUL character is invalid.
The setting controls files discovered from directory arguments. An explicitly
named file bypasses `include` and `.gitignore`, but still respects `exclude`.
If a directory matches a file pattern, discovery skips the directory itself
and still considers matching files inside it.

`exclude` matches path components. `*`, `?`, and bracket expressions stay within
one component; `**` matches zero or more components. A trailing `/` excludes a
directory and its descendants. Patterns without a leading `/` match at any depth.
A leading `/` anchors the pattern to each supplied scan root: `/docs/**` excludes
root `docs/` descendants while retaining `nested/docs/` files. The parent directory
of an explicitly named file is a scan root.

### Rule Selection

```toml
[tool.proseprobe]
# Rule prefixes or specific rules to enable
select = ["V", "S", "T", "G", "C", "M"]

# Rules to disable
ignore = ["T001", "T005"]
```

Selectors are case-insensitive and must be an existing full rule ID or
one-letter category prefix. Unknown selectors are configuration errors and
likely typos include a close-match suggestion.

### Severity Configuration

```toml
[tool.proseprobe]
# Minimum severity to report
minimum_severity = "warning"  # error, warning, info
```

Per-rule severity overrides use a nested table:

```toml
# Per-rule severity overrides
[tool.proseprobe.severity]
V001 = "error"      # Upgrade to error
S003 = "info"       # Downgrade to info
```

Override keys must be full rule IDs. The legacy scalar form
`severity = "warning"` remains accepted for one deprecation cycle, but cannot
be combined with `minimum_severity`; use the form above for new configuration.

### Custom Vocabulary

These settings customize `V001`; `allowed` and `additional` also keep `C001`
from duplicating vocabulary findings owned by `V001`.

```toml
[tool.proseprobe.vocabulary]
# Additional words to flag
additional = ["actionable", "impactful"]

# Domain-specific words to allow
allowed = ["crucial", "comprehensive"]

# Exact phrases V001 should skip (case-insensitive substring match)
allowed_phrases = ["All notable changes", "Critical issue"]
```

Vocabulary entries must contain at least one non-whitespace character.

### Confidence Filtering

Confidence is a rule-specific heuristic for review. A high-confidence
pattern can still be intentional, especially in a quotation. Verify the
source before editing quoted language.

```toml
[tool.proseprobe]
# Minimum confidence to report (low, medium, high)
min_confidence = "low"  # default: show all
```

### Per-File Ignores

```toml
[[tool.proseprobe.per-file-ignores]]
pattern = "CHANGELOG.md"
ignore = ["S004"]

[[tool.proseprobe.per-file-ignores]]
pattern = "tests/**"
ignore = ["C001", "C002"]
```

### Inline Suppressions

Use a line-scoped directive when a single intentional finding should remain in
the source. Markdown targets the immediately following physical line:

```markdown
<!-- proseprobe-ignore-next-line V001,S010 -->
This documentation delves into three related concerns.
```

Python targets the same physical line as a real comment token:

```python
"""This documentation delves into the API."""  # proseprobe: ignore=V001,S010
```

Each token must be an existing rule ID or one-letter category prefix. Tokens
are case-insensitive. Empty, malformed, or unknown tokens are configuration
errors. Directives inside Markdown code fences or Python strings have no
effect. Wider regions should continue to use per-file ignores.

### Thresholds

```toml
[tool.proseprobe.thresholds]
# S001: Rule of three - max triads per document
rule_of_three = 3
# S004: Inline header lists - min consecutive inline headers to flag
inline_header_lists = 3
# T002: Bold overuse - max bold phrases per paragraph
bold_overuse = 3
# T003: Em dash overuse - max em dashes per document
em_dash_overuse = 5
# G011: Nominalization overload - min nominalizations to flag
nominalization_overload = 3
# G012: Passive voice overuse - min formulaic passives to flag
passive_voice_overuse = 5
# T008: Sentence length - max words per sentence
sentence_length_max = 40
# S018: Citation name-dropping - min consecutive citations to flag
citation_name_drop = 3
# S010: Anaphora abuse - min repeated sentence openings to flag
anaphora_abuse = 3
# S011: Gerund fragment litany - min consecutive gerund fragments to flag
gerund_fragment_litany = 3
# S013: Historical analogy stacking - min company name-drops to flag
historical_analogy_stacking = 3
# T007: Short punchy fragments - min consecutive short paragraphs to flag
short_punchy_fragments = 3
# V007: Invented concept labels - min pseudo-analytical labels to flag
invented_concept_labels = 2
# S022: Wall-of-text paragraph - min sentences per paragraph to flag
wall_of_text_sentences = 6
```

Every threshold must be a positive integer. Zero, negative values, booleans,
and unknown threshold keys are configuration errors.

### Validation

Only documented keys are accepted in the proseprobe configuration table and its
nested vocabulary, threshold, and per-file-ignore tables. Rule IDs and category
prefixes are normalized to uppercase; repeated references are collapsed.
Unknown profiles, keys, or rule references stop scan commands with exit code 2.
`--show-config` prints the effective policy, including vocabulary and
thresholds, and the explicit or discovered source path. It shows
`default` when no file was loaded. Vocabulary lists use lowercase and
omit duplicates. Allowed words take precedence over additional words.
Baseline selection is separate. Pass `--baseline PATH` on the scan itself.

## Example Configuration

```toml
[tool.proseprobe]
include = ["*.md", "*.mdx", "*.markdown", "*.py"]
exclude = [
    "venv/**",
    ".venv/**",
    "node_modules/**",
    ".git/**",
    "*.min.js",
    "docs/_build/**",
]

profile = "technical-docs"
ignore = ["T001", "T005"]
minimum_severity = "warning"

[tool.proseprobe.severity]
V001 = "error"

[tool.proseprobe.vocabulary]
additional = ["actionable", "impactful"]
allowed = ["comprehensive"]
allowed_phrases = ["All notable changes"]

[[tool.proseprobe.per-file-ignores]]
pattern = "CHANGELOG.md"
ignore = ["S004", "V004"]

[[tool.proseprobe.per-file-ignores]]
pattern = "tests/**"
ignore = ["C001", "C002", "C003"]
```

## Environment Variables

| Variable | Description |
|----------|-------------|
| `NO_COLOR` | Disable colored output |
| `FORCE_COLOR` | Force colored output |

## CLI Precedence

The example configuration ignores `T001` and sets a warning threshold.
`--select T001` overrides the global ignore. Add `--severity info` to see
the rule's informational findings. A file containing
`## Getting Started With The Project` produces a finding at column 4.

```bash
proseprobe check --select T001 --severity info .
```

All scan commands use the resulting policy in this order:

1. Start with legacy defaults, then apply a configured profile.
2. Apply explicit config `select`, `minimum_severity`, and `min_confidence` keys.
3. Apply a CLI `--profile`, then direct CLI selection, ignore, severity, and
   confidence flags.
4. Apply per-rule severity overrides and the effective minimum severity.
5. Scan files using include, exclude, `.gitignore`, and per-file ignore rules.
6. Remove findings covered by valid inline suppressions.
7. Remove findings below the effective confidence threshold.
8. Remove findings already present in an optional baseline.

Independent config overlays—global and per-file ignores, per-rule severity,
file patterns, vocabulary, and thresholds—remain active under a CLI profile.

The first watch iteration uses the same scan roots and filters as `check`.
Later iterations report only changed files. If a read or suppression error
interrupts a batch, watch retries the entire batch on the next poll, even
when only the file that caused the error changes.

## Baseline Lifecycle

Create a version 2 baseline and use it to report only new findings:

```bash
proseprobe baseline create --baseline .proseprobe-baseline.json .
proseprobe check --baseline .proseprobe-baseline.json .
```

Maintain it with one of three explicit actions:

```bash
# Report active, stale, and new counts without writing
proseprobe baseline summary --baseline .proseprobe-baseline.json .

# Accept new findings and retain stale entries
proseprobe baseline update --baseline .proseprobe-baseline.json .

# Remove stale entries without accepting new findings
proseprobe baseline prune --baseline .proseprobe-baseline.json .
```

The baseline command applies the normal configuration, rule selection,
severity, inline suppression, and confidence filters before comparing entries.
All successful maintenance actions return 0 and print active, stale, new, and
final entry counts.

If a file with findings changes or becomes unreadable between the scan and
the baseline comparison, the command reports the path and exits with code 3.
The previous baseline stays intact. Rerun once the file is stable.

Version 2 stores deterministic entries containing a repository-relative path,
rule ID, normalized matched source, and a hash of limited same-line context.
Baseline coordinates follow file scans. CRLF and CR become LF, while U+2028,
U+2029 and form feed stay within a physical line. Earlier entries for files
with these characters may point at the wrong text. Inspect stale and new
counts with `baseline summary` before deciding whether to change a baseline.
Concrete multiline findings include their complete matched source in the hash,
so a changed continuation cannot match an accepted first token alone. Earlier
first-token identities for multiline findings remain readable but become stale;
review those findings before accepting any replacement identity. Single-line
identities and version 1 compatibility remain unchanged.

Identity excludes line numbers, diagnostic messages, severity, confidence, and
lines outside the declared match and same-line context. A shared Git root is
preferred as the workspace; non-Git
inputs use their common scan root, independent of argument order.

Version 1 fingerprint files remain readable for one compatibility cycle. Their
opaque identity includes the diagnostic message; an intentional advice change
may make an old entry stale. Version 2 source identities exclude that advice.
For example, V001 can still flag `underscores` while withholding a
synonym. If that changes the message alone, version 2 retains the match.
A correction to the matched span can affect either version. Check
`baseline summary` with the same profile and inputs before accepting edits.
`update` or `prune` migrates observable active findings to version 2 and reports
unmatched opaque hashes as stale. Baseline writes use atomic replacement and
deterministic ordering. An explicitly requested missing, malformed, unreadable,
or unsupported file is a configuration error (exit code 2); it is never treated
as an optional warning.

`check --generate-baseline` remains a compatibility alias for creating a
version 2 file and retains its existing overwrite behavior.

## CLI Options Reference

| Option | Short | Commands | Description |
|--------|-------|----------|-------------|
| `--profile` | | all scans | Built-in profile: general, technical-docs, academic, journalism, business |
| `--select` | `-s` | all scans | Rules to enable (comma-separated) |
| `--ignore` | `-i` | all scans | Rules to disable (comma-separated) |
| `--config` | `-c` | all scans | Path to configuration file |
| `--severity` | | all scans | Minimum severity: error, warning, info |
| `--min-confidence` | | all scans | Minimum confidence: high, medium, low |
| `--hide-low` | | all scans | Shorthand for `--min-confidence medium` |
| `--baseline` | `-b` | all scans | Path to baseline file for incremental adoption |
| `--quiet` | `-q` | all scans | In text reports, output only errors |
| `--verbose` | `-v` | all scans | Show additional diagnostic info |
| `--show-config` | | check | Display configuration and exit |
| `--format` | `-f` | check | Output format: text, json, jsonl, sarif |
| `--format` | `-f` | rules, explain | Metadata output format: text, json |
| `--filename` | | check | Required virtual path and file type for standard input `-` |
| `--generate-baseline` | | check | Generate baseline file from current issues |
| `--interval` | `-n` | watch | Positive seconds within the platform timeout range |
| `--no-clear` | | watch | Do not clear the screen between checks |

Watch is text-only because its output is a continuous stream. For `check`,
grouped JSON and SARIF reports and JSON Lines records are written to stdout,
while operational errors and verbose status messages are written to stderr.

Watch compares each file's nanosecond modification time and size for changes,
including backward timestamps. Observed deletion clears its cached stamp so
recreated files are reconsidered. Changes that preserve both stamp fields and
occur without an observed deletion remain outside this polling contract.

## Standard Input

Both files and standard input use strict UTF-8 decoding. An invalid byte in
the document produces exit 3. Invalid UTF-8 or a malformed table in a
configuration file produces exit 2. Both errors go to stderr before any
structured result is written.

Lint one generated document without creating a temporary file:

```bash
generate-draft | proseprobe check - --filename docs/draft.md --format json
```

`--filename` is required and controls file-type rules, per-file ignores, and
the reported path. Standard input cannot be mixed with filesystem paths or used
with baseline filtering or generation. Configuration is discovered from the
current working directory.

## Output Formats

These examples use the [README sample guide](../README.md#example-output)
with no project configuration.

### Text (default)

Run `proseprobe check --select T001,V001 --severity info docs/guide.md`.
Text reports omit the medium-confidence label.

```
docs/guide.md:1:4: T001 [info] Title case heading (consider sentence case)
docs/guide.md:3:5: V001 [high] [warning] Overused word: 'delve' → consider 'explore'

Found 2 issue(s) (0 error, 1 warning, 1 info) in 1 file(s)
Confidence: 1 high, 1 medium, 0 low
```

### JSON

```bash
proseprobe check --select V001 --format json docs/guide.md > report.json
```

```json
{
  "schema_version": 1,
  "version": "0.1.0",
  "files": [
    {
      "path": "docs/guide.md",
      "issues": [
        {
          "rule_id": "V001",
          "message": "Overused word: 'delve' → consider 'explore'",
          "line": 3,
          "column": 5,
          "end_line": null,
          "end_column": 10,
          "severity": "warning",
          "confidence": "high",
          "suggestion": "explore"
        }
      ]
    }
  ],
  "summary": {
    "total_issues": 1,
    "files_checked": 1,
    "errors": 0,
    "warnings": 1,
    "info": 0
  }
}
```

`schema_version` identifies the machine-output contract; `version` identifies
the proseprobe package that produced the report. `line` and `column` are 1-based
start positions. `end_line` is the endpoint line, and `end_column` is a 1-based
exclusive endpoint. `end_line`, `end_column`, and `suggestion` are always
present and may be `null`. The schema version changes only for incompatible
contract changes.

### JSON Lines

Use JSON Lines for line-oriented subprocess and agent integrations:

```bash
proseprobe check --select V001 --format jsonl docs/guide.md > diagnostics.jsonl
```

Each line is one complete diagnostic object:

```json
{"schema_version":1,"version":"0.1.0","path":"docs/guide.md","rule_id":"V001","message":"Overused word: 'delve' → consider 'explore'","line":3,"column":5,"end_line":null,"end_column":10,"severity":"warning","confidence":"high","suggestion":"explore"}
```

Records use the same `schema_version`, package `version`, diagnostic fields,
position semantics, and nullable fields as grouped JSON. Files are ordered by
path, issue order within each file is preserved, and every record ends with one
newline. JSON Lines has no wrapper, summary, or metadata record; use grouped
JSON when run totals are required. A clean run writes no stdout. Operational
and configuration diagnostics stay on stderr. Exit `0` may include info
records, while warning or error records produce exit `1`.

### SARIF

For GitHub Code Scanning integration:

```bash
proseprobe check --format sarif . > results.sarif
```

### Rule Metadata JSON

`rules --format json` returns all canonical rule defaults in a deterministic
`rules` array. `explain RULE --format json` returns the same object shape for
one rule:

```json
{
  "schema_version": 1,
  "version": "0.1.0",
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
      "technical-docs"
    ],
    "config_key": null
  }
}
```

The `rules` envelope contains `schema_version`, package `version`, and `rules`.
Each rule object has the fields shown above. Enum values are lowercase, tuple
metadata is serialized as arrays, and `config_key` is nullable. These are
canonical defaults: project configuration and CLI severity overrides do not
affect them. Text remains the default format. An unknown explanation ID exits
with code 1, writes no stdout, and writes a diagnostic to stderr. The schema
version changes only for incompatible contract changes.

## Exit Codes

These codes apply to `check`. A warning hidden by `--quiet` still counts.
Watch continues after failed batches and exits with 0 on Ctrl+C.

| Code | Meaning |
|------|---------|
| `0` | No warning or error findings; info findings may still be reported |
| `1` | At least one warning or error after filtering |
| `2` | Configuration or usage error |
| `3` | Document read or UTF-8 decoding failure, or source changed during baseline comparison |

## Pre-commit Integration

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/johnmulder/proseprobe
    rev: a6cec0634952815ef770e0c857c16dedfc54832e  # Pinned commit from main
    hooks:
      - id: proseprobe
        args: [--select, "V001,V002,M002,M003"]
```

## GitHub Actions Integration

```yaml
# .github/workflows/lint.yml
name: Lint prose and documentation
on: [push, pull_request]

jobs:
  proseprobe:
    runs-on: ubuntu-latest
    permissions:
      contents: read
      security-events: write
    steps:
      - uses: actions/checkout@v6
      - uses: actions/setup-python@v6
        with:
          python-version: '3.12'
      - run: >-
          python -m pip install
          "proseprobe @ git+https://github.com/johnmulder/proseprobe.git@a6cec0634952815ef770e0c857c16dedfc54832e"
      - run: proseprobe check --format sarif docs/ > results.sarif || test $? -eq 1
      - uses: github/codeql-action/upload-sarif@v4
        with:
          sarif_file: results.sarif
```
