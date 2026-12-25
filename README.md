# ProseProbe

A Unix-style linter for common prose, documentation, and Markdown problems.

[![CI](https://github.com/johnmulder/proseprobe/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/johnmulder/proseprobe/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://github.com/johnmulder/proseprobe/blob/main/LICENSE)

## Overview

**ProseProbe** flags wording and markup for review in documentation and code.
It shows the source location and offers a suggestion when one is available.
You decide which changes serve the reader.

## Features

- 🔍 **102 detection rules** across 6 categories
- 📝 Scans Markdown prose and source-mapped Python docstrings and comments
- 🎯 **Confidence levels** (high/medium/low) to reduce noise
- 🗂️ Built-in profiles for general, technical, academic, journalism, and business prose
- ⚙️ Configurable via `.proseprobe.toml`
- 📊 Multiple output formats (text, JSON, JSON Lines, SARIF)
- 🚀 Fast, parallel file processing
- 🧭 Directory discovery respects `.gitignore` patterns

## Current status

Current development uses `main`. The autonomous merge work finished on
`master`, with engineering evidence and evaluation limits in the
[completion record](https://github.com/johnmulder/proseprobe/blob/main/quality/reviews/2026-10-16-completion/README.md).

On October 25, 2026, the source preflight at
`2fff536944bb91dff0d5012625b337b2f6979bba` passed 3,996 tests, quality gates, and
isolated package checks. That commit also passed the
[hosted CI matrix](https://github.com/johnmulder/proseprobe/actions/runs/39544639711).

Independent human annotation and suggestion-usefulness evaluation remain
unfinished. Curated regressions and agent reviews do not establish those human
outcomes. Publication is also pending; the
[release status](https://github.com/johnmulder/proseprobe/blob/main/RELEASE_BLOCKERS.md)
separates verified preparation from the remaining release work.

## Installation

ProseProbe has not been published to PyPI. Install the current source revision
from GitHub:

```bash
python -m pip install "proseprobe @ git+https://github.com/johnmulder/proseprobe.git"
```

### After publication

Once version 0.1.0 is available on PyPI, choose one of these commands.
Use pip in a virtual environment or pipx for an isolated command-line tool.

```bash
python -m pip install "proseprobe==0.1.0"
```

```bash
pipx install "proseprobe==0.1.0"
```

When the `v0.1.0` tag exists, the corresponding entry in
`.pre-commit-config.yaml` will be

```yaml
repos:
  - repo: https://github.com/johnmulder/proseprobe
    rev: v0.1.0
    hooks:
      - id: proseprobe
```

## Quick Start

```bash
proseprobe check .
proseprobe check --profile technical-docs README.md docs/
proseprobe explain V001
```

With no configuration, `check` selects all categories and reports warnings and
errors at any confidence. Named profiles select a subset of rules and include
informational findings. Run `proseprobe check --show-config .` to inspect the
effective settings. A check exits with 0 for clean or info-only results, 1 for
warnings or errors, 2 for usage or configuration errors and 3 for read failures.

See the
[configuration guide](https://github.com/johnmulder/proseprobe/blob/main/docs/configuration.md)
for watch mode, standard input, baselines, filters, output formats, and
integrations.

### Editing a draft with a local model

Start with [one edit from the brief and draft](https://github.com/johnmulder/proseprobe/blob/main/docs/agent-integration.md#a-single-pass-with-a-local-model).
Check the facts and exact wording against the brief. Review ProseProbe
findings separately. An edit can clear a warning and still change the meaning.

## Detection Categories

<!-- rule-docs:categories:start -->

| Prefix | Category | Rules | Description |
|--------|----------|-------|-------------|
| `V` | Vocabulary | 16 | Overused and clichéd words and phrases |
| `S` | Structure | 25 | Organizational patterns |
| `T` | Style | 14 | Typographic issues |
| `G` | Grammar | 26 | Grammatical patterns |
| `C` | Code | 9 | Python docstring/comment issues |
| `M` | Markup | 12 | Markdown artifacts |
| **Total** | | **102** | |

<!-- rule-docs:categories:end -->

Most vocabulary, structure, style and grammar rules apply to Markdown prose
and source-mapped Python docstrings and comments. The Markdown-only rules
are `G015` for document openers, `S004`, `S016`, `S025`, `S028`, `S029`, `T001`,
`T002` and `M002`–`M012`. The `C` rules apply only to Python, as does `M001`,
which checks Markdown syntax in comments.
Wrapped prose is segmented once into cached sentences that retain start and end
line and column positions. Conservative standard-library handling keeps common
abbreviations, decimals, URLs, trailing quotes, and hard prose-block boundaries
without adding an NLP dependency.

### Example output

Suppose `docs/guide.md` starts with these lines.

```markdown
## Getting Started With The Project

Now delve further into the report.
```

A comment in `src/main.py` contains `I hope this helps` at line 45, column 8.
Check both files with informational findings enabled.

```bash
proseprobe check --select T001,V001,V002 --severity info docs/guide.md src/main.py
```

```text
docs/guide.md:1:4: T001 [info] Title case heading (consider sentence case)
docs/guide.md:3:5: V001 [high] [warning] Overused word: 'delve' → consider 'explore'
src/main.py:45:8: V002 [warning] Collaborative phrase: 'I hope this helps'

Found 3 issue(s) (0 error, 2 warning, 1 info) in 2 file(s)
Confidence: 1 high, 2 medium, 0 low
```

Confidence is a heuristic for prioritizing review. Text reports mark high and
low confidence and leave medium unmarked.

## Configuration

Add a `.proseprobe.toml` to the project root:

```toml
[tool.proseprobe]
profile = "technical-docs"
minimum_severity = "warning"
ignore = ["T001", "T005"]
```

To check title case headings with this configuration, run
`proseprobe check --select T001 --severity info .`. The selection overrides
the global ignore for `T001` and the severity flag admits its info findings.

The
[configuration reference](https://github.com/johnmulder/proseprobe/blob/main/docs/configuration.md)
documents every setting, profile, suppression, precedence rule, and exit code.

## Development

```bash
# Clone and install development dependencies
git clone https://github.com/johnmulder/proseprobe.git
cd proseprobe
make dev

# Full local check
make check

# Reject new curated quality mismatches under both reviewed policies
make rule-quality-regression
```

Rule classes are the source of truth for IDs, names, descriptions, default
severity and confidence, file contexts, and optional configuration keys. After
adding or changing a rule, register it in `get_all_rules()`, update its profile
membership, and run `make rule-docs`. Do not edit content between
`rule-docs` markers by hand; `make check` rejects stale generated content.

## Documentation

- [Technical specification](https://github.com/johnmulder/proseprobe/blob/main/SPEC.md)
- [Rule reference](https://github.com/johnmulder/proseprobe/blob/main/docs/rules.md)
- [Configuration reference](https://github.com/johnmulder/proseprobe/blob/main/docs/configuration.md)
- [Agent integration guide](https://github.com/johnmulder/proseprobe/blob/main/docs/agent-integration.md)
- [Portable Agent Skill](https://github.com/johnmulder/proseprobe/blob/main/skills/proseprobe/SKILL.md)

The `skills/proseprobe/` directory is the copyable distribution unit. Copy it
into the skills location documented by your agent.
Install the `proseprobe` executable separately before using the skill.
The Python wheel does not install the skill or add provider-specific plugin
metadata.

### Codex plugin marketplace

Codex users can install the same skill through the
[Codex plugin marketplace](https://github.com/johnmulder/proseprobe/blob/main/.agents/plugins/marketplace.json) checked into this
repository. From the root of a cloned checkout, run:

```bash
codex plugin marketplace add "$PWD/.agents/plugins"
codex plugin add proseprobe@proseprobe
```

Install the `proseprobe` executable separately before using the plugin.
The Codex wrapper is not included in the Python wheel.
Start a new Codex thread after installation so it loads the skill.

## License

MIT License. See the
[license text](https://github.com/johnmulder/proseprobe/blob/main/LICENSE)
for details.
