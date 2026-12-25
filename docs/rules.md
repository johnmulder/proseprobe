# Rule Reference

This document describes all detection rules available in ProseProbe.

Most prose-scoped `V`, `S`, `T`, and `G` rules inspect Markdown prose and
source-mapped Python docstrings and comments; `G015` examines only Markdown
document openers. `C` rules handle Python-specific documentation issues.
`M001` checks Markdown syntax in Python comments, while `M002`-`M010` and
`S025`, `S028`, and `S029` are Markdown-only.

Wrapped Markdown and Python prose is segmented into cached, source-mapped
sentences. Records retain exact start and end positions while conservative
standard-library handling preserves common abbreviations, decimals, URLs,
trailing quotes, and hard prose-block boundaries without an NLP dependency.

## Rule Inventory

Fixed phrase checks in V002/V004/V009/V010/V011/V013/V017,
G001/G002 metadiscourse/G004/G005/G006/G009/G029, V003/V005/V006, and
S014/S019 accept layout wrapping within one prose region. G011, G012
and S002 allow soft wraps within a sentence. Source spans include the complete wrapped match. Code gaps,
separate paragraphs, and other prose boundaries cannot create a phrase.
Existing heading and organizational-context exclusions still apply.
Literal contraction checks such as G009 and V002 accept straight and curly
apostrophes. They report positions in the original spelling.

This inventory is generated from rule classes and the registry. Update the
implementation metadata, then run `make rule-docs`; do not edit the marked
block by hand. The examples and guidance below remain hand-maintained.

<!-- rule-docs:inventory:start -->

| ID | Name | Category | Severity | Confidence | Context | Configuration |
|----|------|----------|----------|------------|---------|---------------|
| `V001` | Overused Vocabulary | Vocabulary | warning | medium | markdown, python / prose | — |
| `V002` | Collaborative Phrases | Vocabulary | warning | medium | markdown, python / prose | — |
| `V003` | Knowledge Cutoff | Vocabulary | info | medium | markdown, python / prose | — |
| `V004` | Promotional Language | Vocabulary | warning | medium | markdown, python / prose | — |
| `V005` | Weasel Words | Vocabulary | info | medium | markdown, python / prose | — |
| `V006` | Grandiose Stakes | Vocabulary | warning | medium | markdown, python / prose | — |
| `V007` | Invented Concept Labels | Vocabulary | info | medium | markdown, python / prose | `thresholds.invented_concept_labels` |
| `V008` | Trend Overclaim | Vocabulary | info | medium | markdown, python / prose | — |
| `V009` | Wordy Phrase | Vocabulary | info | high | markdown, python / prose | — |
| `V010` | Redundant Pair | Vocabulary | info | high | markdown, python / prose | — |
| `V011` | Verbose Verb Phrase | Vocabulary | info | high | markdown, python / prose | — |
| `V013` | Redundant Modifier | Vocabulary | info | high | markdown, python / prose | — |
| `V014` | Imprecise Quantity | Vocabulary | info | medium | markdown, python / prose | — |
| `V015` | Unbounded Superlative | Vocabulary | info | low | markdown, python / prose | — |
| `V016` | Absolute Reliability Claim | Vocabulary | info | medium | markdown, python / prose | — |
| `V017` | Needless Intensifier | Vocabulary | info | low | markdown, python / prose | — |
| `S001` | Rule of Three | Structure | info | medium | markdown, python / prose | `thresholds.rule_of_three` |
| `S002` | Negative Parallelism | Structure | info | medium | markdown, python / prose | — |
| `S003` | Challenge Conclusions | Structure | warning | medium | markdown, python / prose | — |
| `S004` | Inline-Header Lists | Structure | info | medium | markdown / non_code | `thresholds.inline_header_lists` |
| `S005` | Significance Emphasis | Structure | warning | medium | markdown, python / prose | — |
| `S006` | Superficial Analysis | Structure | warning | medium | markdown, python / prose | — |
| `S007` | False Ranges | Structure | info | medium | markdown, python / prose | — |
| `S008` | Dramatic Countdown | Structure | info | medium | markdown, python / prose | — |
| `S009` | Rhetorical Self-Answer | Structure | info | medium | markdown, python / prose | — |
| `S010` | Anaphora Abuse | Structure | warning | medium | markdown, python / prose | `thresholds.anaphora_abuse` |
| `S011` | Gerund Fragment Litany | Structure | info | medium | markdown, python / prose | `thresholds.gerund_fragment_litany` |
| `S012` | Listicle in Prose | Structure | info | medium | markdown, python / prose | — |
| `S013` | Historical Analogy Stacking | Structure | info | medium | markdown, python / prose | `thresholds.historical_analogy_stacking` |
| `S014` | Signposted Conclusion | Structure | info | medium | markdown, python / prose | — |
| `S015` | Fractal Summary | Structure | info | medium | markdown, python / prose | — |
| `S016` | Content Duplication | Structure | warning | medium | markdown / raw | — |
| `S017` | Anecdote As Evidence | Structure | info | medium | markdown, python / prose | — |
| `S018` | Citation Name-Dropping | Structure | info | medium | markdown, python / prose | `thresholds.citation_name_drop` |
| `S019` | Corporate Euphemism | Structure | info | medium | markdown, python / prose | — |
| `S020` | Alignment Ritual | Structure | info | medium | markdown, python / prose | — |
| `S021` | Slide Deck Fragment | Structure | info | low | markdown, python / prose | — |
| `S022` | Wall-of-Text Paragraph | Structure | info | medium | markdown, python / prose | `thresholds.wall_of_text_sentences` |
| `S025` | Heading Without Body | Structure | warning | high | markdown / raw | — |
| `S028` | Excessive Heading Depth | Structure | info | medium | markdown / raw | — |
| `S029` | Tiny Section | Structure | info | low | markdown / raw | — |
| `T001` | Title Case Headings | Style | info | medium | markdown / raw | — |
| `T002` | Bold Overuse | Style | info | medium | markdown / raw | `thresholds.bold_overuse` |
| `T003` | Em Dash Overuse | Style | info | medium | markdown, python / prose | `thresholds.em_dash_overuse` |
| `T004` | Quote Inconsistency | Style | info | medium | markdown, python / prose | — |
| `T005` | Emoji in Prose | Style | info | medium | markdown, python / prose | — |
| `T006` | Elegant Variation | Style | info | medium | markdown, python / prose | — |
| `T007` | Short Punchy Fragments | Style | info | medium | markdown, python / prose | `thresholds.short_punchy_fragments` |
| `T008` | Sentence Length | Style | info | medium | markdown, python / prose | `thresholds.sentence_length_max` |
| `T010` | Repeated or Mixed Punctuation | Style | info | high | markdown, python / prose | — |
| `T012` | Rhetorical Ellipsis | Style | info | medium | markdown, python / prose | — |
| `T013` | ALL-CAPS Emphasis | Style | info | low | markdown, python / prose | — |
| `T014` | Parenthetical Overload | Style | info | medium | markdown, python / prose | — |
| `T015` | Nested Parenthetical | Style | info | high | markdown, python / prose | — |
| `T016` | Slash Alternative | Style | info | medium | markdown, python / prose | — |
| `G001` | Copula Avoidance | Grammar | info | medium | markdown, python / prose | — |
| `G002` | Excessive Hedging | Grammar | info | medium | markdown, python / prose | — |
| `G003` | Participle Chains | Grammar | warning | medium | markdown, python / prose | — |
| `G004` | False Suspense Transition | Grammar | info | medium | markdown, python / prose | — |
| `G005` | Patronizing Analogy | Grammar | info | medium | markdown, python / prose | — |
| `G006` | Futurist Invitation | Grammar | info | medium | markdown, python / prose | — |
| `G007` | False Vulnerability | Grammar | info | medium | markdown, python / prose | — |
| `G008` | Asserted Simplicity | Grammar | info | medium | markdown, python / prose | — |
| `G009` | Pedagogical Voice | Grammar | info | medium | markdown, python / prose | — |
| `G010` | False Balance | Grammar | info | medium | markdown, python / prose | — |
| `G011` | Nominalization Overload | Grammar | info | medium | markdown, python / prose | `thresholds.nominalization_overload` |
| `G012` | Passive Voice Overuse | Grammar | info | medium | markdown, python / prose | `thresholds.passive_voice_overuse` |
| `G013` | Gap Ritual | Grammar | info | medium | markdown, python / prose | — |
| `G014` | Impersonal Corporate Passive | Grammar | info | medium | markdown, python / prose | — |
| `G015` | Generic Scene-Setting Opener | Grammar | info | medium | markdown / prose | — |
| `G016` | Existential Opener | Grammar | info | medium | markdown, python / prose | — |
| `G017` | Empty "It" Opener | Grammar | info | high | markdown, python / prose | — |
| `G019` | Ambiguous "This" | Grammar | info | medium | markdown, python / prose | — |
| `G022` | Former/Latter Reference | Grammar | info | medium | markdown, python / prose | — |
| `G024` | Unclear Actor in Requirement | Grammar | info | medium | markdown, python / prose | — |
| `G025` | Weak Instruction Verb | Grammar | info | medium | markdown, python / prose | — |
| `G029` | Double Negative | Grammar | info | high | markdown, python / prose | — |
| `G031` | Clause/Coordination Overload | Grammar | info | medium | markdown, python / prose | — |
| `G037` | Hedged Requirement | Grammar | info | medium | markdown, python / prose | — |
| `G038` | Undefined Comparative | Grammar | info | low | markdown, python / prose | — |
| `G039` | Repeated Function Word | Grammar | info | high | markdown, python / prose | — |
| `C001` | Docstring-Only Vocabulary | Code | warning | medium | python / raw | — |
| `C002` | Verbose Comments | Code | info | medium | python / raw | — |
| `C003` | Collaborative Comments | Code | warning | medium | python / raw | — |
| `C004` | Formulaic Placeholders | Code | info | medium | python / raw | — |
| `C006` | Comment Restates Code | Code | info | low | python / raw | — |
| `C007` | Docstring Repeats Signature | Code | info | medium | python / raw | — |
| `C008` | Commented-Out Code | Code | info | low | python / raw | — |
| `C009` | Stale Docstring Parameter | Code | info | high | python / raw | — |
| `C010` | Explicit Return Type Conflict | Code | info | medium | python / raw | — |
| `M001` | Wrong Markup | Markup | warning | low | python / raw | — |
| `M002` | ChatGPT Markers | Markup | error | medium | markdown / prose | — |
| `M003` | UTM Parameters | Markup | warning | medium | markdown / raw | — |
| `M004` | Broken References | Markup | error | medium | markdown / prose | — |
| `M005` | Unresolved Markdown References | Markup | error | high | markdown / non_code | — |
| `M006` | Template Residue | Markup | warning | high | markdown / prose | — |
| `M007` | Unclosed Code Fence | Markup | error | high | markdown / raw | — |
| `M008` | Skipped Heading Level | Markup | warning | high | markdown / raw | — |
| `M009` | Bare URL in Prose | Markup | info | high | markdown / prose | — |
| `M010` | Non-Descriptive Link Text | Markup | warning | high | markdown / non_code | — |
| `M011` | Unresolved Same-Document Fragment | Markup | info | high | markdown / non_code | `markdown_anchor_style` |
| `M012` | Unresolved Local Markdown Target | Markup | info | medium | markdown / non_code | `local_links` |

<!-- rule-docs:inventory:end -->

---

## Vocabulary Rules (V)

### V001: Overused Vocabulary

Detects overused and clichéd words that weaken writing.

V001 matches whole words. A multiword expression cannot cross inline
code, a link destination or a gap between Python prose regions.

Built-in technical exceptions preserve only the matched word in recognized
constructions: statistical significance, named `fundamental theorem` forms, typed or
hash-table keys, and implementation in a recognized language or of a protocol
or interface. Case and wrapping preserve these exceptions. Other occurrences
and generic claims in the same sentence still receive review prompts. The
existing `robust regression` exception remains span-specific; configured
`allowed_phrases` retains its documented whole-line exemption.

Technical uses of `key` also include `duplicate key`, `record key`,
`record identity key`, and `key path`. The first three forms remain reviewable
when `key` modifies `benefit`, `feature`, `factor`, `point`, `idea`, `element`,
`step`, `role`, or `insight`, including plurals. `key path` followed by `to`,
`for`, `toward`, or `towards` remains reviewable as ambiguous or figurative.
Complete ASCII long-option names preserve only a whole `key` segment, as in
`--key`, `--array-key`, or `--key-path`; option values and nearby prose are not
exempt. Matching is case-insensitive and allows ordinary wrapping within one
prose region, without joining separate paragraphs, list items, or code gaps.
Bare unqualified uses such as `ignore key` and generic importance claims such
as `key benefit` still receive review prompts. Other V001 matches in the same
sentence remain reviewable.

An explicitly defined, single quoted headword is also preserved: for example,
“implemented” means working functionality. Supported definition predicates are
`means`, `denotes`, `refers to`, and `is defined as`, followed by prose. Straight
or curly single/double quotes must pair, and ordinary wrapping is allowed.
Only the headword is exempt; vocabulary in its definition remains reviewable.
Code, paragraph boundaries, or separate list items cannot supply the predicate.
This recognizes a word being defined; it does not validate the definition.

Generic uses of `implement` and `demonstrate` still receive review prompts,
including when the surrounding subject is technical. A vocabulary match alone
does not require an edit: preserve wording whose meaning or precision would be
lost by the suggested alternative.

At the start of a sentence, a capitalized match gets a capitalized suggestion.
A comma between alternatives separates choices. Check each choice against the
whole sentence. V001 keeps the prompt but omits a literal suggestion for
`dynamic range`, `dynamic **dispatch**`, `filter bandwidth` and phrases such
as `unrolled the tapestry`. V001 and the fixed phrase tables also withhold
replacements inside recognized pairs of quotation marks within one prose block.
A plural possessive inside single quotes can look like the closing mark.
Nested and multi-paragraph quotations also need a source check.

For `underscores`, `harness` and `unraveling`, V001 needs a clue to the
figurative sense before offering a synonym. The finding remains visible
when the sense is uncertain. V001 also avoids suggesting `new` beside an
existing `new` in phrases such as `groundbreaking new calendar`.

V001 withholds a suggestion at the start of a possible two-word name such
as `Dynamic Press`. A headline can have the same capitalization. Literal
suggestions also have limited checks for a conflicting article or auxiliary
verb. For example, substituting `can` in `will have the ability to` would
leave two modal verbs.

Ordinary blockquotes remain linted. Preserve an exact quotation with an explicit
line-scoped suppression when its wording must remain unchanged. Inflected
forms with an unsupported literal base-form replacement retain their finding
without that suggestion. The same applies to `delve into`, whose complement
would not fit `explore`, and to a replacement flagged by the effective configured
vocabulary. Five cyclic alternatives are omitted: `crucial`, `pivotal`,
`transformative`, `paramount`, and `explosive`. Contextual review guidance remains
available. These checks do not establish meaning preservation or rewrite prose.

**Examples include:**
- `delve`, `tapestry`, `multifaceted`, `nuanced`, `pivotal`, `testament`
- `interplay`, `vibrant`, `embark`, `landscape`, `synergy`, `leverage`
- `cutting-edge`, `facilitate`, `robust`, `streamline`, `utilize`

**Example (bad):**
```markdown
This article delves into the intricate tapestry of modern software architecture.
```

**Example (good):**
```markdown
This article explores the complex structure of modern software architecture.
```

Literal/named exceptions also preserve woven or embroidered tapestries, Old/New
Testament, dynamic dispatch/typing/linking/programming/allocation, ecosystem
biodiversity/restoration, and network/memory/radio/channel bandwidth. These are
narrow matched-span exceptions; figurative uses elsewhere still receive prompts.
V001 omits synonym suggestions for `nuanced`, `testament`, `quietly`, `deeply`,
`arguably`, and `stakeholders`: a literal substitution can change meaning or
certainty. Their findings remain review prompts. Vocabulary confidence is a
heuristic priority, not an independently calibrated error probability.

---

### V002: Collaborative Phrases

Detects chat-like communication patterns that don't belong in documentation.

Overlapping catalog entries produce one longest phrase per occurrence, including
wrapped prose. Repeated nonoverlapping occurrences remain separate findings.
Masked code gaps cannot supply layout whitespace. Five phrases also belong to
G009: `let's break this down`, `let's dive in`, `let's dive into`,
`let's explore this`, and `let's unpack this`. V002 diagnoses chat language
with warning severity; G009 diagnoses teaching tone with informational severity.
When both are selected, their two rule records describe one editing decision.
Selecting, ignoring, or suppressing either preserves the other's contract.
Text, JSON Lines, and SARIF retain their existing issue representation.

**Detected patterns:**
- "I hope this helps!"
- "Let me know if..."
- "Certainly!"
- "Absolutely!"
- "Great question!"
- "Feel free to..."

**Example (bad):**
```markdown
Here's the code you requested. I hope this helps! Let me know if you need anything else.
```

**Example (good):**
```markdown
Here's the code for the requested feature.
```

---

### V003: Knowledge Cutoff

Detects model-qualified temporal disclaimers about training data or access.
Ordinary dated release and publication statements do not count.

**Detected patterns:**
- "As of my last update/training/cutoff…"
- "Based on my/available information…"
- "My training data only goes/extends/covers…"
- Statements that model knowledge is limited or real-time/web access is unavailable

**Example (bad):**
```markdown
As of my last update, Python 3.12 was the latest version.
```

**Example (good):**
```markdown
As of August 2026, version 1.4.0 is the supported release.
```

---

### V004: Promotional Language

Detects puffery and marketing speak.

**Detected patterns:**
- "world-class", "state-of-the-art", "groundbreaking"
- "boasts a", "nestled in", "in the heart of"
- "renowned", "industry-leading", "unparalleled"

**Example (bad):**
```markdown
Our groundbreaking solution boasts world-class performance.
```

**Example (good):**
```markdown
Our solution provides high performance for typical workloads.
```

---

### V005: Weasel Words

Detects vague attributions without sources.

A match becomes low confidence when its sentence or one adjacent sentence in
the same prose block supplies a named source, date, link, percentage, or
comparative figures.

**Detected patterns:**
- "Experts say...", "Studies show..."
- "It is widely believed...", "Many researchers argue..."
- "Industry analysts suggest..."

**Example (bad):**
```markdown
Experts argue that this approach is best.
```

**Example (good):**
```markdown
Martin Fowler recommends this approach in "Refactoring" (2018).
```

---

### V006: Grandiose Stakes

Detects inflated importance claims that overstate significance.

**Detected patterns:**
- "fundamentally reshape", "will define the next era"
- "entirely new paradigm", "will change everything"

**Example (bad):**
```markdown
AI will fundamentally reshape how society functions.
```

**Example (good):**
```markdown
AI is changing several industries, particularly customer service and logistics.
```

---

### V007: Invented Concept Labels

Detects compound pseudo-analytical labels ("the X paradox", "the Y trap")
when 2+ appear in the same document.

Determiner-led references such as "a gap", "that gap", or "the dilemma" do
not count toward the threshold and are not reported after other labels cross it.

**Detected suffixes:** paradox, trap, creep, divide, vacuum, inversion,
deficit, gap, spiral, dilemma

**Example (bad):**
```markdown
This creates the automation paradox. Teams also face the innovation trap.
Meanwhile, the complexity creep threatens progress.
```

**Example (good):**
```markdown
Automating too aggressively can backfire when teams lose the skills to
intervene manually. This experiment addresses a gap in the available data.
```

---

### V008: Trend Overclaim

Detects unsubstantiated trend claims without evidence.

Trend language is downgraded to low confidence when a bounded neighboring
sentence in the same prose block provides attribution, a date, a link, a
percentage, or before-and-after figures.

**Detected patterns:**
- "more and more people", "a growing number of"
- "the latest trend sweeping", "increasingly popular"
- "everyone is talking about"

**Example (bad):**
```markdown
More and more people are switching to this framework.
```

**Example (good):**
```markdown
According to the 2025 Stack Overflow survey, 34% of respondents use this framework, up from 21% in 2024.
```

---

### V009: Wordy Phrase

Review the entire verb phrase before substituting `can`. V009 withholds
it after common auxiliaries, including in `we do not yet have the ability to`.
Unusual word order and longer subjects can defeat this check.

Detects fixed wordy phrases that have shorter, direct replacements. Matching is
case-insensitive and applies to Markdown prose plus Python comments and
docstrings; headings and code are excluded.

**Detected patterns:**
- "at this point in time" → "now"
- "due to the fact that" → "because"
- "during the course of" → "during"
- "enable(s) the ability to" → "allow(s)"
- "has/have the ability to" → "can"
- "in close proximity to" → "near"
- "in order to" → "to"
- "in the event that" → "if"
- "on the basis of" → "based on"
- "with regard to" → "about"

**Example (bad):**
```markdown
At this point in time, the service retries in order to recover.
```

**Example (good):**
```markdown
The service now retries to recover.
```

---

### V010: Redundant Pair

Detects fixed word pairs where removing one term preserves the meaning.
Matching is case-insensitive and applies to Markdown prose plus Python comments
and docstrings; headings and code are excluded.

**Detected patterns:**
- "each and every" → "each"
- "past history" → "history"
- "merge together" → "merge" (including inflected forms)
- "repeat again" → "repeat" (including inflected forms)
- "revert back" → "revert" (including inflected forms)

**Example (bad):**
```markdown
Review each and every request before the client reverts back.
```

**Example (good):**
```markdown
Review each request before the client reverts.
```

---

### V011: Verbose Verb Phrase

Detects a small set of verbose verb phrases with direct replacements. Findings
are high-confidence informational diagnostics with exact spans and concise
suggestions.

V011 is the single owner for these curated weak-verb plus abstract-noun
combinations; no separate grammar rule emits a duplicate finding.

**Detected patterns:**
- "make a decision" → "decide"
- "conduct an analysis" → "analyze"
- "provide an explanation" → "explain"
- "give consideration to" → "consider"

Common present, past, and continuous inflections receive matching replacement
forms. When `of`, `about`, `for` or `into` follows `analysis` or `explanation`, V011 keeps the
finding but withholds the suggestion. A direct substitution would leave a
stray preposition. Decision compounds such as `decision tree`, `decision table`, and
`decision boundary` are excluded.

**Example (bad):**
```markdown
The team must make a decision after conducting an analysis.
```

**Example (good):**
```markdown
The team must decide after analyzing the results.
```

V011 matches across wrapped Markdown prose and Python documentation, and reports
both source endpoints. Decision-compound exceptions follow the wrapped sentence;
headings and code remain excluded.

---

### V013: Redundant Modifier

Detects modifier–noun combinations whose modifier repeats meaning already
carried by the noun. Findings are high-confidence informational diagnostics
with exact spans and direct deletion suggestions.

**Detected patterns:**
- "advance planning" → "planning"
- "basic fundamental(s)" → "fundamental(s)"
- "joint collaboration(s)" → "collaboration(s)"
- "negative drawback(s)" → "drawback(s)"
- "positive benefit(s)" → "benefit(s)"
- "true fact(s)" → "fact(s)"
- "unexpected surprise(s)" → "surprise(s)"

The debatable intensifiers `very unique` and `completely unanimous` belong to
experimental V017. Other context-dependent combinations—including `final
outcome`, `future plans`, and `past experience`—are intentionally omitted.

**Example (bad):**
```markdown
Advance planning produced a positive benefit for the rollout.
```

**Example (good):**
```markdown
Planning benefited the rollout.
```

Matching is case-insensitive and applies to Markdown prose plus Python comments
and docstrings; headings and code are excluded.

---

### V014: Imprecise Quantity

Detects four multiword phrases that state a quantity without measuring it:
`a considerable number of`, `a large number of`, `a small number of`, and `a
handful of`. Findings are medium-confidence informational diagnostics with
exact spans and a suggestion to measure or cite the quantity.

**Example (unsupported):**
```markdown
A large number of requests failed during deployment.
```

**Example (supported):**
```markdown
The benchmark found a large number of failures across 500 requests.
```

A number, benchmark/report term, date, named source, or link in the same or an
adjacent sentence lowers confidence. Evidence does not cross prose scope
boundaries. Headings, demonstration sections, and code are excluded.

Noisy single-word quantifiers such as `many`, `some`, and `several` are omitted.
`A significant number of` and `a substantial number of` remain under V001's
existing vocabulary ownership rather than producing a second finding.

The rule applies to Markdown prose and Python comments and docstrings.

---

### V015: Unbounded Superlative

Detects curated superlative claims such as `is the best`, `was fastest`, and
`remains the most reliable` when the matched claim does not name a comparison
set or scope. Findings are low-confidence informational
diagnostics on the exact superlative phrase.
For `remains the best`, the highlight is `the best`, including its article and
excluding the predicate verb. Wrapped phrases retain their original whitespace.

**Example (unbounded):**
```markdown
Atlas is the fastest.
```

**Example (bounded):**
```markdown
Among the three parsers in our benchmark, Atlas is the fastest.
```

Questions, hypothetical and literal mentions, headings, examples, and
`best-in-class` are excluded. Recognized comparison markers must qualify that
claim. A release number, date, named person, link, or nearby measurement alone
does not establish a comparison set and retains a review prompt.
The rule applies to Markdown prose and Python comments and docstrings.

V015 is experimental and is not included in any built-in profile. Select it
explicitly with informational severity and low confidence to evaluate it.

---

### V016: Absolute Reliability Claim

Detects the absolute claims `never fails`, `always succeeds`, `eliminates all
errors`, and `100% secure`. Findings are medium-confidence informational
diagnostics on the exact claim and suggest stating the tested scope and
observed result.

**Example (bad):**
```markdown
The deployment always succeeds.
```

**Example (good):**
```markdown
Across 10,000 test runs, the deployment completed without a failure.
```

A claim is suppressed only when its own leading or trailing modifier states
a numbered test population or explicitly tested configuration. Finite testing
in a neighboring sentence or independent clause cannot qualify a universal
assertion. Vague local testing scope retains a low-confidence review prompt.
Code, demonstration sections, and sentences discussing the
literal wording are also excluded. The rule applies to Markdown prose and
Python comments and docstrings.

---

### V017: Needless Intensifier

Detects the exact combinations `completely unanimous` and `very unique`.
Findings are low-confidence informational diagnostics with direct suggestions
to use `unanimous` or `unique`.

**Example (flagged):**
```markdown
The review ended with a completely unanimous decision.
```

**Example (not flagged):**
```markdown
The reviewers were almost unanimous.
```

The rule intentionally does not flag intensifiers in general. Matching is
case-insensitive and applies to Markdown prose plus Python comments and
docstrings; headings and code are excluded.

V017 is experimental and is not included in any built-in profile. Select it
explicitly with informational severity and low confidence to evaluate it.

---

## Structural Rules (S)

### S001: Rule of Three

Detects excessive triadic patterns ("X, Y, and Z").

**Example (bad):**
```markdown
This provides speed, efficiency, and reliability.
It offers flexibility, scalability, and maintainability.
The system ensures security, stability, and performance.
The API supports retries, timeouts, and cancellation.
```

**Example (good):**
```markdown
This provides fast and reliable performance.
The system is designed for security and horizontal scaling.
```

---

### S002: Negative Parallelism

Detects paired contrasts within one sentence, including `but it also`.
A soft wrap can separate the two halves. A hard break, a code span or
a new sentence ends the match.

**Example (bad):**
```markdown
It's not just about the code, it's about the people.
Not only does it improve speed, but it also enhances reliability.
```

**Example (good):**
```markdown
Both the code and the team matter.
It improves both speed and reliability.
```

---

### S003: Challenge Conclusions

Detects formulaic "despite X, faces challenges" patterns.

**Example (bad):**
```markdown
Despite its popularity, the framework faces several challenges.
```

**Example (good):**
```markdown
The framework has some known limitations: performance degrades with large datasets.
```

---

### S004: Inline-Header Lists

Detects "- **Header**: Description" bullet patterns.

**Example (bad):**
```markdown
- **Performance**: Very fast execution
- **Scalability**: Handles millions of requests
- **Security**: Enterprise-grade protection
```

**Example (good):**
```markdown
## Performance
Very fast execution under typical loads.

## Scalability
Handles millions of requests per second.
```

---

### S005: Significance Emphasis

Detects undue importance claims.

**Detected patterns:**
- "pivotal moment", "key turning point"
- "marks a significant", "reflects broader trends"

**Example (bad):**
```markdown
This release marks a pivotal moment in the project's history.
```

**Example (good):**
```markdown
This release adds async support and improves memory usage by 40%.
```

---

### S006: Superficial Analysis

Detects present participle chains suggesting filler text.

**Detected patterns:**
- `highlighting ... underscoring/emphasizing/showcasing`
- `fostering/encouraging/promoting ... while [verb]-ing`

**Example (bad):**
```markdown
The update improves performance, highlighting its importance and underscoring its value.
```

**Example (good):**
```markdown
The update reduces API latency by 30%.
```

---

### S007: False Ranges

Detects "from X to Y" with incoherent extremes.

**Example (bad):**
```markdown
Used in settings from basic to advanced.
```

**Example (good):**
```markdown
Suitable for both new and experienced developers.
```

---

### S008: Dramatic Countdown

Detects "Not X. Not Y. Just/But Z." dramatic negation patterns.

**Example (bad):**
```markdown
Not faster hardware. Not better algorithms. Just cleaner data.
```

**Example (good):**
```markdown
The improvement came from cleaning the data, not from hardware or algorithms.
```

---

### S009: Rhetorical Self-Answer

Detects "The X? A Y." patterns where a question is immediately answered
with a short fragment.

**Example (bad):**
```markdown
The result? A complete transformation of the industry.
```

**Example (good):**
```markdown
The result was a measurable improvement in delivery times.
```

---

### S010: Anaphora Abuse

Detects 3+ consecutive sentences starting with the same word.

Runs stay within one body or block-quote paragraph; headings, lists, blank
paragraphs, and skipped Markdown constructs reset them. Wrapped source lines
remain part of the same sentence.

**Example (bad):**
```markdown
Every team needs this. Every manager should know this. Every company benefits.
```

**Example (good):**
```markdown
Teams, managers, and companies all benefit from this approach.
```

---

### S011: Gerund Fragment Litany

Detects 3+ consecutive gerund-phrase fragments used for rhythmic effect.

A run cannot cross a paragraph, heading, list, block quote, or skipped Markdown
construct. Wrapped source lines remain part of the same sentence.

**Example (bad):**
```markdown
Building faster. Shipping sooner. Iterating constantly.
```

**Example (good):**
```markdown
The team focused on faster builds, shorter ship cycles, and constant iteration.
```

---

### S012: Listicle in Prose

Detects ordinal progressions ("The first… The second… The third…" or
"First, … Second, … Third, …") disguised as continuous prose.

Ordinal sequences are evaluated within one body or block-quote paragraph, not
across headings, lists, blank paragraphs, or skipped Markdown constructs. The
sequential-opener form requires three consecutive sentences in order and also
accepts `Firstly`, `Secondly`, and `Thirdly`.

**Example (bad):**
```markdown
First, install the client. Second, select its configuration.
Third, run the validation command.
```

**Example (good):**
```markdown
1. Install the client.
2. Select its configuration.
3. Run the validation command.
```

---

### S013: Historical Analogy Stacking

Detects 3+ tech company/product name-drops in rapid succession.

**Example (bad):**
```markdown
Like Google, Amazon, and Netflix before them, these companies
are following the path blazed by Apple and Microsoft.
```

**Example (good):**
```markdown
Several large tech companies have adopted this pattern.
```

---

### S014: Signposted Conclusion

Detects formulaic conclusion markers.

**Detected patterns:**
- "In conclusion", "To sum up", "As we've seen"
- "In closing", "As we have seen"

**Example (bad):**
```markdown
In conclusion, the framework provides significant benefits.
```

**Example (good):**
```markdown
The framework reduces build times by 40% and eliminates flaky tests.
```

---

### S015: Fractal Summary

Detects "In this section, we'll explore" / "As we've seen in this
section" intro/outro framing.

**Detected patterns:**
- "in this section, we'll explore"
- "as we've seen in this section"
- "this section will cover"
- "let's now turn to"
- "as noted/mentioned earlier/above/below"
- "as discussed"

**Example (bad):**
```markdown
In this section, we'll explore how caching improves performance.
```

**Example (good):**
```markdown
Caching improves performance by reducing database round-trips.
```

---

### S016: Content Duplication

Detects repeated paragraphs within the same document using normalized exact
comparison. S016 also detects a signposted conclusion when removing an existing
S014 conclusion marker leaves an exact match for an earlier paragraph.

**Example (bad):**
```markdown
The system processes data in real time for immediate insights.

[several paragraphs later]

The system processes data in real time for immediate insights.
```

**Example (good):**
```markdown
State each idea once. Refer back with cross-references if needed.
```

Paragraphs shorter than eight words are excluded. Comparison is
case-insensitive and ignores whitespace differences, but it does not use token
overlap, stemming, or semantic similarity. Paraphrased conclusions and concise
synthesis therefore remain unflagged.

---

### S017: Anecdote As Evidence

Detects single-anecdote openings used as evidence for broad claims.

The rule requires a generalization in the anecdote sentence or the next
sentence in the same prose block. Explicit examples, quoted-sentence
discussion, and dateline-format discussion are ignored.

**Detected patterns:**
- "For [Name] of [Location], the…"
- "Take [Name], a [descriptor]…"
- "Meet [Name]"

**Example (bad):**
```markdown
For Sarah of Ohio, the new policy meant losing her healthcare. Her case proves the policy harms every family.
```

**Example (good):**
```markdown
A 2024 Kaiser Family Foundation survey found that 12% of respondents in Ohio lost coverage after the policy change.
```

---

### S018: Citation Name-Dropping

Detects 3+ consecutive "Author (Year) verb" sentences that list citations
without synthesizing them.

Consecutive runs use wrapped, source-mapped sentences and reset when ordinary
prose or a hard prose-block boundary interrupts the citations.

**Detected patterns:**
- "Smith (2012) argues that..."
- "Jones (2014) claims that..."
- "Patel (2018) suggests that..."

**Example (bad):**
```markdown
Smith (2012) argues that technology reshapes communities. Jones (2014) claims that digital tools empower users. Patel (2018) suggests that platforms mediate interactions. Lee (2020) finds that algorithms reinforce bias.
```

**Example (good):**
```markdown
Several scholars have examined the impact of technology on communities. Smith (2012) and Jones (2014) both argue that digital tools reshape and empower communities, while Patel (2018) emphasizes the mediating role of platforms.
```

---

### S019: Corporate Euphemism

Detects corporate euphemisms that obscure plain meaning — language designed
to soften layoffs, budget cuts, or organisational failure.

The ambiguous terms "restructuring", "realignment", and "resource
optimization" require company, workforce, staffing, or organizational context.
Unambiguous phrases such as "right-sizing" and explicit headcount reductions
remain findings without that extra gate.

**Detected patterns:**
- "restructuring", "right-sizing", "resource optimization"
- "headcount reduction", "workforce reduction"
- "sunsetting", "streamlining operations"
- "exploring strategic alternatives", "transitioning out"

**Example (bad):**
```markdown
The company is undergoing a strategic restructuring and right-sizing initiative.
```

**Example (good):**
```markdown
The database restructuring moves two indexes to the reporting tablespace.
```

---

### S020: Alignment Ritual

Detects phrases that signal performative consensus-seeking rather than
substantive agreement.

**Detected patterns:**
- "fully aligned on", "on the same page"
- "cross-functional alignment", "in lockstep"
- "aligned around", "shared understanding"

**Example (bad):**
```markdown
We need cross-functional alignment before we can move forward.
```

**Example (good):**
```markdown
We need the marketing and engineering teams to agree on the launch date before we proceed.
```

---

### S021: Slide Deck Fragment

Detects verbless, buzzword-heavy fragments that read like bullet points
from a slide deck rather than prose.

Lines with a finite auxiliary or an explicit pronoun-led predicate are complete
clauses, even when they contain two or more buzzwords.

**Detected patterns:**
Lines that contain 2+ buzzwords (alignment, synergy, strategic, impact,
scalable, etc.) plus lack a conjugated main verb.

**Example (bad):**
```markdown
Driving alignment across strategic initiatives for scalable impact.
```

**Example (good):**
```markdown
The team will coordinate across three initiatives to improve scalability.
```

---

### S022: Wall-of-Text Paragraph

Detects body and blockquote paragraphs containing six or more sentences by
default. The `thresholds.wall_of_text_sentences` setting changes the minimum
sentence count.

Separate paragraphs are counted independently. Headings, list items, example
sections, code, tables, and other non-prose content are excluded.

**Example (bad):**
```markdown
The cache warms at startup. Workers load configuration next. Validation checks required fields. The client opens its connection. Requests begin after readiness. Metrics record the completed startup.
```

**Example (good):**
```markdown
The cache warms at startup. Workers load configuration next. Validation checks required fields.

The client then opens its connection. Requests begin after readiness. Metrics record the completed startup.
```

---

### S025: Heading Without Body

Detects a Markdown heading followed by a peer or ancestor heading with no body
content between them. A parent heading followed immediately by a child heading
is valid.

Prose, lists, tables, blockquotes, raw HTML, and fenced code all count as body
content. The final heading in a document is not flagged because there is no
following boundary that proves the section is empty.

**Example (bad):**
```markdown
## Installation

## Configuration
```

**Example (good):**
```markdown
## Installation

Choose the package for your operating system.

## Configuration
```

---

### S028: Excessive Heading Depth

Reports level-5 and level-6 Markdown headings as informational maintainability
signals. Deep heading trees are harder to scan and often indicate that the
section hierarchy should be flattened.

Fenced code, HTML blocks, and front matter are excluded by the Markdown parser.

**Example (bad):**
```markdown
##### Retry state details
```

**Example (good):**
```markdown
#### Retry state details
```

---

### S029: Tiny Section

Detects runs of at least three consecutive sibling Markdown sections whose
bodies are each a single plain paragraph of five words or fewer. The rule emits
one informational, low-confidence issue on the first heading in the run.

Lists, tables, blockquotes, links, inline or fenced code, raw HTML, multiple
paragraphs, and longer prose break a run. Level-1 titles and question headings
are excluded, as are sections under API/reference, changelog/release-note, FAQ,
and example headings, where short sections are commonly intentional.

This experimental rule is not enabled by a profile. Select it explicitly with
`--select S029` while evaluating whether it fits the document type.

**Example (bad):**
```markdown
## Start

Starts the worker.

## Stop

Stops the worker.

## Retry

Retries failed work.
```

**Example (good):**
```markdown
## Start

Start the worker with `worker start`.

## Stop

Stop the worker with `worker stop`.
```

---

## Style Rules (T)

### T001: Title Case Headings

Detects improper capitalization in Markdown headings.

**Example (bad):**
```markdown
## Getting Started With The Project
```

**Example (good):**
```markdown
## Getting started with the project
```

---

### T002: Bold Overuse

Detects excessive **bold** usage per paragraph.

**Example (bad):**
```markdown
The **quick** brown **fox** jumps over the **lazy** dog **today**.
```

**Example (good):**
```markdown
The quick brown fox jumps over the lazy dog.
```

---

### T003: Em Dash Overuse

Detects excessive em dashes (—) for dramatic effect.

**Example (bad):**
```markdown
The solution—designed in January—tested in March—revised in April—shipped in May—and monitored in June—worked.
```

**Example (good):**
```markdown
The solution, which took months to develop, was finally ready and worked.
```

---

### T004: Quote Inconsistency

Detects mixed curly and straight quote styles. T004 reports the first curly
quotation mark once per document. It counts double quotes and pairs of single
quotes within a prose block, including across soft line breaks. It skips
apostrophes inside words. An elision and a possessive in the same paragraph
can still look like a pair of single quotes.

**Example (bad):**
```markdown
He said “hello” and she replied "goodbye".
```

**Example (good):**
```markdown
He said "hello" and she replied "goodbye".
```

---

### T005: Emoji in Prose

Detects non-technical emoji in documentation.

**Example (bad):**
```markdown
## Getting Started 🚀

This guide will help you ✨ build amazing things! 📌
```

**Example (good):**
```markdown
## Getting Started

This guide covers installation and basic usage.
```

---

### T006: Elegant Variation

Detects unnatural synonyms to avoid repetition.

Synonym pairs are compared only within one prose block, not across unrelated
paragraphs or skipped constructs.

**Example (bad):**
```markdown
Use the parser for CSV files. Employ the parser for TSV files.
```

**Example (good):**
```markdown
Use the parser for CSV and TSV files.
```

---

### T007: Short Punchy Fragments

Detects 3+ consecutive very short paragraphs (≤ 5 words each) used for
manufactured dramatic emphasis.

Only body paragraphs count. Headings, lists, block quotes, code, HTML, tables,
front matter, and MDX/JSX barriers reset a run.

**Example (bad):**
```markdown
It worked.

Every single time.

Without fail.

No exceptions.
```

**Example (good):**
```markdown
It worked every single time without exception.
```

---

### T008: Sentence Length

Detects excessively long sentences that exceed a word count threshold.

Checks apply to body text, list items, and block quotes. Headings and skipped
Markdown constructs are excluded. Word counts use wrapped, source-mapped
sentences rather than physical lines.

**Example (bad):**
```markdown
In considering the implications of the findings which themselves arise from a complex interaction of factors that are not easily reducible to simple causal explanations we must also consider the broader context in which these results were obtained and the various methodological limitations that constrain our interpretations.
```

**Example (good):**
```markdown
The findings arise from a complex interaction of factors. We must also consider the broader context and the methodological limitations that constrain our interpretations.
```

---

### T010: Repeated or Mixed Punctuation

At high confidence, detects repeated question or exclamation marks, mixed
question/exclamation runs, and ASCII or Unicode ellipses followed by terminal
punctuation. Code, link destinations, Python strings, and example prose are
excluded.

**Example (bad):**
```markdown
Did the final health check pass...?!
```

**Example (good):**
```markdown
Did the final health check pass?
```

---

### T012: Rhetorical Ellipsis

At medium confidence, detects an exact three-period ellipsis used as a
rhetorical pause. Numeric sequences, punctuation clusters owned by T010,
explicit omission or truncation explanations, labeled output, code, link
destinations, Python strings, and example prose are excluded.

**Example (bad):**
```markdown
The background migration may eventually finish...
```

**Example (good):**
```markdown
The background migration may eventually finish.
```

---

### T013: ALL-CAPS Emphasis

At low confidence, detects line-local runs of at least three uppercase prose
words when the run contains a strong emphasis cue such as `MUST`, `NOT`,
`NEVER`, `WARNING`, or `IMPORTANT`. The rule reports the exact uppercase run.

Isolated acronyms, acronym sequences without an emphasis cue,
identifier-shaped tokens, two-word normative keywords, headings, blockquotes,
code, Markdown link destinations, Python strings, and example prose are
excluded.

This experimental rule is not enabled by a profile. Select it explicitly with
`--select T013` while evaluating whether it fits the document type.

**Example (bad):**
```markdown
You MUST NOT DELETE local state during recovery.
```

**Example (good):**
```markdown
You must not delete local state during recovery.
```

---

### T014: Parenthetical Overload

At medium confidence, detects sentences with at least three balanced,
top-level parentheticals whose contents each contain at least three words. The
rule reports one source-mapped span from the first qualifying parenthetical to
the last. Headings, code, Markdown link destinations, Python strings, and
example prose are excluded.

**Example (bad):**
```markdown
Retry (after the first timeout) (while the replica recovers) (before traffic resumes).
```

**Example (good):**
```markdown
Retry after the first timeout while the replica recovers, before traffic resumes.
```

---

### T015: Nested Parenthetical

At high confidence, detects a balanced parenthetical nested inside another
balanced prose parenthetical. Wrapped parentheticals remain one source-mapped
span; code and Markdown link destinations are excluded.

**Example (bad):**
```markdown
Configure the cache (for example (on Linux)) before startup.
```

**Example (good):**
```markdown
For example, configure the cache on Linux before startup.
```

---

### T016: Slash Alternative

At medium confidence, detects standalone `and/or` in rendered prose and
reports each occurrence at its exact source span. Case variants are included;
URLs, paths, code, Markdown link destinations, Python strings, and example
prose are excluded. Other slash constructions remain outside this rule.

**Example (bad):**
```markdown
Select the primary and/or standby node.
```

**Example (good):**
```markdown
Select the primary node, the standby node, or both.
```

---

## Grammar Rules (G)

### G001: Copula Avoidance

Detects "serves as" instead of simpler "is".

**Detected patterns:**
- "serves as", "stands as", "acts as"
- "functions as", "operates as"

**Example (bad):**
```markdown
This module serves as the main entry point.
```

**Example (good):**
```markdown
This module is the main entry point.
```

---

### G002: Excessive Hedging

Detects over-qualification metadiscourse, exact redundant possibility modals,
and broader hedge stacking.

G002 matches `possibly` as a word and leaves `impossibly` alone. When
shortening `may possibly`, keep `may` to preserve the uncertainty.

Hedge stacking uses wrapped, source-mapped clauses. Semicolons and recognized
coordinated subjects separate independently qualified claims. Ambiguous counts
remain medium-confidence review prompts; source-adjacent stacks and exact
redundant pairs receive high confidence.

Exact modal pairs emit one high-confidence G002 finding in place of overlapping
generic adverb and two-hedge stack findings.

**Detected patterns:**
- "It is important to note that..."
- "It's worth mentioning that..."
- "It should be noted that..."
- Redundant modal hedges: `may`, `might`, or `could` followed by `possibly`,
  `potentially`, or `perhaps` → keep the modal
- Hedge stacking: 2+ hedges (may, might, potentially, arguably, possibly, perhaps, appears to, suggests that, could be) in one qualifying clause

**Example (bad):**
```markdown
It is important to note that the function may throw an exception.
```

**Example (good):**
```markdown
The function may throw an exception.
```

---

### G003: Participle Chains

Detects possible dangling modifier chains. G003 skips some coordinated
lists after a shared verb, as in `involves writing reports, reviewing
invoices, and training interns`. It checks the current line and one
preceding line in the same block for a lead-in.

**Example (bad):**
```markdown
Leveraging modern techniques, enhancing performance, the system delivers results.
```

**Example (good):**
```markdown
The system uses modern techniques to deliver fast results.
```

---

### G004: False Suspense Transition

Detects manufactured dramatic tension in transitions.

**Detected patterns:**
- "Here's the thing", "Here's the kicker"
- "Here's where it gets interesting"
- "Here's what most people miss"
- "But here's the catch"

**Example (bad):**
```markdown
Here's the thing: most teams don't need microservices.
```

**Example (good):**
```markdown
Most teams don't need microservices.
```

---

### G005: Patronizing Analogy

Detects condescending "think of it as" explanatory patterns.

**Detected patterns:**
- "Think of it as", "Think of it like"
- "Imagine a world where", "Imagine a future where"
- "Imagine a scenario where"

**Example (bad):**
```markdown
Think of it as a digital librarian that organizes your data.
```

**Example (good):**
```markdown
The service indexes and organizes data automatically.
```

---

### G006: Futurist Invitation

Detects speculative "imagine a world" framing.

**Detected patterns:**
- "Imagine a world where"
- "In that world,"
- "Picture a world where"
- "Imagine a future where"

**Example (bad):**
```markdown
Imagine a world where deployments never fail.
```

**Example (good):**
```markdown
Zero-downtime deployments are achievable with blue-green strategies.
```

---

### G007: False Vulnerability

Detects performative honesty or faux-candid phrasing.

**Detected patterns:**
- "I'll be honest", "if I'm being honest"
- "and yes, since we're being honest", "this is not a rant"
- "let me be frank", "I'll be the first to admit"

**Example (bad):**
```markdown
I'll be honest: most startups fail because of bad hiring.
```

**Example (good):**
```markdown
Most startups fail because of bad hiring.
```

---

### G008: Asserted Simplicity

Detects claims of simplicity that mask complexity or assert authority.

**Detected patterns:**
- "The reality is simpler", "The truth is"
- "History is clear", "The answer is simple"
- "Put simply", "It really is that simple"

**Example (bad):**
```markdown
The reality is simpler than you think.
```

**Example (good):**
```markdown
The main factor is cache hit rate, which accounts for 80% of latency reduction.
```

---

### G009: Pedagogical Voice

Detects overly instructional "let's explore" tone.

**Detected patterns:**
- "Let's break this down", "Let's unpack this"
- "Let's explore this", "Let's dive in"
- "Let's take a closer look", "Let's step back"

**Example (bad):**
```markdown
Let's break this down. First, we need to understand the basics.
```

**Example (good):**
```markdown
The system has three components: ingestion, processing, and storage.
```

---

### G010: False Balance

Detects false-balance framing that presents opposing views as equally
valid without evidence.

**Detected patterns:**
- "Supporters say X. Critics say Y."
- "the truth lies somewhere in the middle"
- "both sides of the debate"
- "on the other hand, opponents argue"

**Example (bad):**
```markdown
Supporters say it will create jobs, but critics say it will destroy them.
The truth likely lies somewhere in the middle.
```

**Example (good):**
```markdown
The Bureau of Labor Statistics projects a net gain of 12,000 jobs in the sector by 2028, though some roles will be displaced.
```

---

### G011: Nominalization Overload

Detects overuse of "the [nominalization] of" constructions that make prose
unnecessarily abstract.

G011 and G012 find each phrase within a sentence, including across soft
wraps. Counts accumulate across sentences in a Markdown document or
within a single Python prose block. The default thresholds remain three
for G011 and five for G012.

**Detected patterns:**
- "the implementation of", "the utilization of"
- "the identification of", "the examination of"
- "the establishment of", "the facilitation of"
- "the conceptualization of", "the operationalization of"

**Example (bad):**
```markdown
The implementation of the analysis led to the identification of patterns. The examination of the data confirmed the establishment of a baseline.
```

**Example (good):**
```markdown
We analyzed the data, identified patterns, and confirmed a baseline.
```

---

### G012: Passive Voice Overuse

Detects overuse of formulaic academic passive constructions.

**Detected patterns:**
- "It is/was/has been suggested/argued/noted that..."
- "It can/could/may be argued/suggested that..."
- "is/are/was/were considered/regarded/viewed/seen as/to be"

**Example (bad):**
```markdown
It is suggested that the results indicate a trend. It was found that the method performs well. It has been shown that this approach works. It could be argued that alternatives exist. It should be noted that limitations apply.
```

**Example (good):**
```markdown
The results indicate a trend. The method performs well, and this approach works. However, alternatives exist and limitations apply.
```

---

### G013: Gap Ritual

Detects formulaic "gap in the literature" phrases common in academic writing.

**Detected patterns:**
- "the literature has overlooked"
- "few scholars have examined/explored/addressed"
- "this study fills that/the gap"
- "has received little attention"
- "remains under-explored/understudied"
- "a gap in the literature/research"

**Example (bad):**
```markdown
Few scholars have examined this intersection. This study fills that gap by exploring the overlooked variables.
```

**Example (good):**
```markdown
Prior work by Smith (2020) and Jones (2021) examined related aspects, but did not address variable X. We extend their analysis to include X.
```

---

### G014: Impersonal Corporate Passive

Detects impersonal passive constructions that erase the actor, creating a
sense of corporate inevitability where no one is responsible.

**Detected patterns:**
- "It has been determined that…"
- "A decision has been made…"
- "Steps will be taken…"
- "Changes will be implemented…"
- "Adjustments will be made…"

**Example (bad):**
```markdown
It has been determined that adjustments will be made to the compensation structure.
```

**Example (good):**
```markdown
The finance team decided to reduce bonuses by 10% starting in Q3.
```

---

### G015: Generic Scene-Setting Opener

At medium confidence, detects a generic scene-setting clause in the first
substantive Markdown body sentence. Headings, block quotes, lists, code, and
content under example-style headings do not become the document opener.

**Detected patterns:**
- `In today's rapidly evolving digital landscape…`
- `In the modern world…`
- `In a rapidly evolving landscape…`
- `In an era defined by constant change…`

Replace the generic opener with the concrete subject or change the document
actually addresses.

**Example (bad):**
```markdown
In today's rapidly evolving digital landscape, reliable payments matter more than ever.
```

**Example (good):**
```markdown
The payment API now retries one timed-out request after 200 milliseconds.
```

---

### G016: Existential Opener

At medium confidence, detects sentence-opening `There is`, `There are`,
`There was`, and `There were` when at least five words follow the opener. The
rule checks body, list-item, and blockquote prose but excludes headings, code,
Python strings, short fragments, unsupported forms, and example sections.

**Example (bad):**
```markdown
There are two retry queues for failed requests.
```

**Example (good):**
```markdown
Failed requests enter one of two retry queues.
```

---

### G017: Empty "It" Opener

At high confidence, detects three empty sentence openers: `It is clear that`,
`It is obvious that`, and `It is evident that`. The rule checks body, list-item,
and blockquote prose but excludes headings, code, and example sections. It does
not infer other empty-pronoun constructions.

**Example (bad):**
```markdown
It is obvious that the cache is stale.
```

**Example (good):**
```markdown
The two failed lookups show that the cache is stale.
```

---

### G019: Ambiguous "This"

At medium confidence, detects only sentence-opening `This causes`,
`This means`, and `This shows`. The rule checks body, list-item, and blockquote
prose but excludes headings, code, Python strings, hyphenated near-misses, and
example sections. It does not infer arbitrary verbs or resolve antecedents.

**Example (bad):**
```markdown
This shows the timeout repeats under load.
```

**Example (good):**
```markdown
The load test shows the timeout repeats under load.
```

---

### G022: Former/Latter Reference

At medium confidence and informational severity, detects exact uses of
`the former` and `the latter` in body, list-item, and blockquote prose. The
rule excludes headings, code, Python strings, and example sections. It does
not resolve antecedents or decide whether a short comparison is already clear.

**Example (bad):**
```markdown
The local and remote runners differ; the latter needs a token.
```

**Example (good):**
```markdown
The local and remote runners differ; the remote runner needs a token.
```

---

### G024: Unclear Actor in Requirement

At medium confidence, detects two fixed impersonal requirement openers:
`It must be ensured that` and `Care should be taken to`. The rule asks the
author to name who must act; it does not attempt general passive-voice or actor
inference.

**Example (bad):**
```markdown
It must be ensured that every archive has a checksum.
```

**Example (good):**
```markdown
The release operator must ensure that every archive has a checksum.
```

---

### G025: Weak Instruction Verb

At medium confidence and informational severity, detects only
`You will need to` and `You can proceed to` in body, list-item, and blockquote
prose. The rule excludes headings, code, Python strings, and example sections.
It does not flag other second-person instructions or infer whether permission
language is appropriate in context.

**Example (bad):**
```markdown
You will need to restart the worker after changing the token.
```

**Example (good):**
```markdown
Restart the worker after changing the token.
```

---

### G029: Double Negative

At high confidence, detects three fixed double-negative forms with direct
positive replacements. The rule does not attempt to infer arbitrary logical
negation.

G029 keeps findings inside recognized quotations and withholds advice.
With common qualifiers, it asks whether the edit would change the writer's
degree of certainty. Check the nuance even when a replacement appears.

**Detected patterns:**
- `not uncommon` → `common`
- `not unlikely` → `likely`
- `not impossible` → `possible`

**Example (bad):**
```markdown
A retry is not unlikely after a network timeout.
```

**Example (good):**
```markdown
A retry is likely after a network timeout.
```

---

### G031: Clause/Coordination Overload

At medium confidence and informational severity, reports a sentence with four
or more conservative complexity boundaries. The rule counts semicolons,
coordinators (`and`, `but`, `nor`, `or`, `so`, `yet`), and the explicit
subordinators `although`, `because`, `even if`, `even though`, `if`, `unless`,
`whereas`, and `while`. It excludes `because of`, avoids double-counting a
coordinator after a semicolon, and does not attempt syntax parsing.

**Example (bad):**
```markdown
The parser reads and validates and normalizes and writes and logs each record.
```

**Example (good):**
```markdown
The parser reads and validates each record. It then normalizes, writes, and logs the result.
```

---

### G037: Hedged Requirement

At medium confidence and informational severity, detects only `must normally`
and `should generally`. The rule excludes headings, code, Python strings, and
example sections. It also suppresses a quoted or emphasized term immediately
followed by `means`, `refers to`, `is defined as`, or `denotes`, so standards
can define their normative vocabulary without a finding.

**Example (bad):**
```markdown
The service must normally reject an unsigned archive.
```

**Example (good):**
```markdown
The service must reject an unsigned archive.
```

---

### G038: Undefined Comparative

At low confidence, detects curated predicate comparatives such as `is faster`,
`was worse`, and `remains more reliable` without an attached comparison target.
The rule reports only the exact comparative phrase. A standalone number, figure
reference, ordinal or single-row table does not name a comparator.
For `is faster`, the highlight is `faster`; the predicate verb is recognition
context. Wrapped phrases retain their original internal whitespace.

Direct named/set comparisons qualify. Two narrow context forms also qualify:
an immediately preceding `Comparison target: NAME` or `Compared with NAME`
heading followed by a named subject, and an immediately preceding
`We compared NAME and NAME` sentence whose named subject matches the claim.
Intervening code, headings, list boundaries and unrelated owners break that
attachment. Pronouns and ambiguous cross-sentence references remain advisory.
Headings, blockquotes, questions, hypotheticals, literal discussions, code,
Python strings and example prose are excluded from claim detection.

This experimental rule is not enabled by a profile. Select it explicitly with
`--select G038` while evaluating whether it fits the document type.

**Example (bad):**
```markdown
The new parser is faster.
```

**Example (good):**
```markdown
The new parser is faster than the legacy parser.
```

---

### G039: Repeated Function Word

Flags adjacent repeated words from this closed set: `a`, `an`, `the`, `and`,
`or`, `but`, `for`, `to`, `of`, `in`, `on`, `at`, `by`, `from`, and `with`.
Each run produces one high-confidence informational finding on its duplicated
tail. Case and layout wrapping do not change detection; punctuation, prose
boundaries, and masked source gaps separate runs. Legitimate `had had` and
`that that` constructions remain outside this vocabulary.

The rule is experimental and has no named profile membership. Normal
informational category scans include it. Preserve intentional names and exact
quotations through the existing narrow suppression policy; typography alone
does not establish intent.

**Example (bad):**
```markdown
Read the the configuration before starting the service.
```

**Example (good):**
```markdown
Read the configuration before starting the service.
```

---

## Code Rules (C)

### C001: Docstring-Only Vocabulary

Detects Python docstring terms not covered by `V001`. Its built-in terms are
`bespoke`, `holistic`, and `paradigm`; configured vocabulary additions belong
to `V001` so the two rules do not report the same match.

**Example (bad):**
```python
def process(data):
    """Use a bespoke parser for the data."""
    pass
```

**Example (good):**
```python
def process(data):
    """Parse the data and extract structured fields."""
    pass
```

---

### C002: Verbose Comments

Detects over-explained code comments.

**Example (bad):**
```python
# This function is designed to calculate the sum of two numbers,
# which is a fundamental operation in mathematics that adds
# the first number to the second number
def add(a, b):
    return a + b
```

**Example (good):**
```python
def add(a, b):
    """Return the sum of a and b."""
    return a + b
```

---

### C003: Collaborative Comments

Detects chat phrases in code comments.

**Example (bad):**
```python
# I hope this helps! Let me know if you need anything else.
def helper():
    pass
```

**Example (good):**
```python
def helper():
    """Helper function for data processing."""
    pass
```

---

### C004: Formulaic Placeholders

Detects context-free `TODO`, `FIXME`, and `XXX` comments, formulaic TODO
patterns, and placeholder code. Specific maintenance comments remain valid.

Code-only findings require a parsed `raise NotImplementedError(...)` with exactly
one positional string literal and no keyword arguments. Its complete message
must match `todo`, `fixme`, `xxx`, `add logic here`, `unfinished`, or
`not implemented yet` after ASCII whitespace is collapsed and trimmed, case is
folded, and at most one final period is removed. No further trimming occurs.
Substring matches, bare/empty errors, computed messages and other call shapes
remain outside this branch. Implicitly joined and escaped literals use their
decoded value; the highlight retains the complete original raise/call and
excludes any `from` cause. Recognition is syntactic and does not prove a runtime
exception binding or an author's intent.

A `NotImplementedError` alone does not establish unfinished work. Detailed
rejection messages such as `Use add_unredirected_header() for cookie headers`
and issue-specific work descriptions remain outside the finite message set.
A nonmatch does not prove a complete implementation. Strings and comments that
mention a raise remain valid. Inline `pass` and ellipsis checks require
the actual statement beside the comment. Source spans use character columns
and cover multiline calls. Malformed source retains recognized comment markers
without guessing executable placeholders.

An otherwise empty method body may be a declared abstract or typing stub when
literal imports prove `abc.abstractmethod`, `typing.overload`, or an undecorated
`typing.Protocol` owner. Imported aliases and unshadowed built-in class/static
method wrappers are supported. Rebinding, type-parameter shadowing, namespace mutations, unknown decorators
and computed bases prevent the exemption. Generic TODO comments still receive
normal comment-marker checks; concrete incomplete methods remain eligible.

Context-free comment findings highlight only the original `TODO`, `FIXME` or
`XXX` marker token. The span omits `#`, whitespace and a trailing colon.
Code-attached marker hints keep their existing token spans. Other formulaic
comment patterns retain their matched-phrase spans.

**Example (bad):**
```python
# TODO: Implement
# TODO: Add logic here
# FIXME:
# XXX
```

**Example (good):**
```python
# TODO: Add retry logic for network failures (issue #42)
# FIXME: Remove the compatibility path after issue #43 is resolved
```

---

### C006: Comment Restates Code

Detects a few exact full-line comments that merely name the immediately
following statement: `Return <name>`, `Set|Assign <name>`, or `Call <name>`.
The comment and statement must be adjacent and have the same indentation;
inline comments, compound targets, added explanations, and fuzzy matches are
excluded. Findings start at low confidence, and the experimental rule is not
enabled by any built-in profile.

**Example (bad):**
```python
# Return cached value
return cached_value
```

**Example (good):**
```python
# Preserve object identity for reference comparison.
return cached_value
```

---

### C007: Docstring Repeats Signature

Detects function and async-function docstrings whose opening sentence contains
only words already present in the function name and parameters. It ignores
single-word signatures and does not use stemming or fuzzy similarity.

**Example (bad):**
```python
def calculate_total(items):
    """Calculate the total for items."""
```

**Example (good):**
```python
def calculate_total(items):
    """Return the total after applying discounts."""
```

---

### C008: Commented-Out Code

Detects full-line comments that parse as one assignment, call, import, or
supported control statement. Inline comments, prose near-misses, labels,
type-only annotations, and multi-statement lines are excluded. Findings start
at low confidence.

**Example (bad):**
```python
# result = load_cache()
# if ready:
```

**Example (good):**
```python
# Cache loading is deferred until the first request.
result = load_cache()
```

---

### C009: Stale Docstring Parameter

Reports a Sphinx `:param name:` declaration when that name is absent from its
owning function's source signature. Explicit `*` and `**` must agree with the
variadic positional or variadic keyword kind in that signature. Unstarred fields
remain valid for ordinary and variadic names; forwarded unstarred keywords through
`**kwargs` remain conservative. Simple typed fields are supported, with the
finding on the declared name. Source parameter kinds are
preserved separately from C007's existing normalized tuple. A normal parameter
named `self` or `cls` is valid.
The highlight excludes attached `*` or `**` even for a kind conflict; the
diagnostic names the complete starred declaration and both conflicting kinds.
For `:param **extras:`, the highlight is `extras`. The owning signature is
required evidence rather than part of the highlighted source unit.

This experimental rule uses informational severity and high confidence.
Delegated keywords through `**kwargs`, unknown decorators, module/class
documentation, and unsupported fields are handled conservatively. Recognized
literal examples, fences, and doctests are masked. Google and NumPy sections
remain deferred until their own boundaries and independent samples are tested.
The rule checks stale declarations; it does not require missing documentation.

**Example (bad):**
```python
def read(path):
    """Read a file.

    :param retries: Number of attempts.
    """
```

**Example (good):**
```python
def read(path):
    """Read a file.

    :param path: File to read.
    """
```

---

### C010: Explicit Return Type Conflict

Reports the supported explicit contradiction between an unquoted `-> None`
annotation and a physical Sphinx `:rtype: int` field. The finding covers the
field's type and asks the author to check both declarations; it does not infer
an intended return value. This rule is experimental INFO/MEDIUM and belongs to
no built-in profile.

The initial contract excludes other scalar pairs, unions, aliases, generics,
quoted annotations, generators, unknown decorators, duplicate or continued
fields, malformed source and unresolved built-in bindings. Literal examples,
doctests and other owners' fields remain outside this contract. Static binding
checks are conservative across the source module; they do not execute imports.

**Example (bad):**
```python
def read() -> None:
    """:rtype: int"""
```

**Example (good):**
```python
def read() -> None:
    """:rtype: None"""
```

---

## Markup Rules (M)

### M001: Wrong Markup

Detects Markdown syntax in wrong context.

**Example (bad):**
```python
# **Important**: This is not how to use Markdown in Python
```

**Example (good):**
```python
# Important: This is a plain comment
```

---

### M002: ChatGPT Markers

Detects ChatGPT reference artifacts.

**Detected patterns:**
- `turn0search0`, `turn1search2`
- `oai_citation`
- `contentReference`

**Example (bad):**
```markdown
According to recent studies [turn0search0], the approach works.
```

**Example (good):**
```markdown
According to Smith et al. (2023), the approach works.
```

---

### M003: UTM Parameters

Detects tracking parameters in URLs that should be stripped.

**Detected patterns:**
- `utm_source=chatgpt.com`
- `utm_source=openai`

**Example (bad):**
```markdown
See [documentation](https://example.com?utm_source=chatgpt.com)
```

**Example (good):**
```markdown
See [documentation](https://example.com)
```

---

### M004: Broken References

Detects invalid model-specific references and unfinished Markdown link
destinations. Explicit replacement tokens (`URL_HERE`, `INSERT_URL`, `TODO`,
and `TBD`) are high confidence; empty and `#` destinations are low confidence.

**Detected patterns:**
- `[attached_file:1]`
- `grok_card`
- `[file_1]`
- `[example](URL_HERE)`
- `[reference]: INSERT_URL`
- `[empty]()` and `[top](#)`

**Example (bad):**
```markdown
See the attached document [attached_file:1] for details.
```

**Example (good):**
```markdown
See [the guide](/guide), [the section](#install), or [email](mailto:ops@example.com).
See [documentation](https://example.com/docs).
```

---

### M005: Unresolved Markdown References

Detects explicit Markdown reference uses without a matching definition and
duplicate definitions that assign different destinations to the same normalized
label. Undefined uses are high confidence; conflicting definitions are low
confidence.

**Example (bad):**
```markdown
See [the installation guide][install].

[api]: /api/v1
[API]: /api/v2
```

**Example (good):**
```markdown
See [the installation guide][install].

[install]: /installation
```

Bare bracketed text is not considered an unresolved shortcut because shortcut
references exist only when a matching definition is present. Footnotes and
references inside code examples are ignored.

---

### M006: Template Residue

Detects unfinished template content in Markdown. Explicit sample text and
replacement markers are high confidence; standalone TODO/TBD lines are low
confidence so planning documents can filter them out.

**Detected patterns:**
- `Lorem ipsum`
- `[insert example here]` and `[replace this section]`
- `<replace-me>` and `YOUR CONTENT HERE`
- Standalone `TODO` or `TBD: add details`

**Example (bad):**
```markdown
The introduction is [insert final copy here].
```

**Example (good):**
```markdown
The introduction explains how retries use exponential backoff.
```

Fenced code, inline code, HTML blocks, and content under example-style headings
such as `Example`, `Template`, and `Before` are ignored. Findings suggest
replacing the marker with final content but never rewrite the source.

---

### M007: Unclosed Code Fence

Detects fenced Markdown code blocks that reach end of file without a valid
closing delimiter. Findings are high-confidence errors reported across the
opening delimiter and suggest adding the matching fence.

Fences inside complete leading front matter, HTML blocks, comments or MDX
components are examples or data. They cannot open a code block. Likewise,
an example tag inside a fence cannot hide prose after the closing fence.

**Detected patterns:**
- Opening fences of three or more backticks or tildes, indented by zero to
  three spaces, without a closer
- Closers that use the wrong fence character
- Closers that are shorter than the opening delimiter

A quoted fence without an explicit closing marker ends when its quote container
ends; following body prose remains available. The missing close remains a
finding, just as it does at end of file.

**Example (bad):**
`````markdown
```python
print("This block never closes")
`````

**Example (good):**
``````markdown
````text
This block uses a longer valid closer.
`````
``````

Only the same fence character repeated at least as many times closes a block.
The swallowed body remains classified as code, preventing cascaded prose
findings after the syntax error.

---

### M008: Skipped Heading Level

An empty ATX heading reports its opening hash markers, preserving a nonempty
source span. S025 and S028 use the same marker span for empty headings.

Detects visible Markdown headings that jump upward by more than one level. The
finding is a high-confidence warning on the later heading and suggests the next
missing intermediate level.

**Example (bad):**
```markdown
# Deployment
### Rollback
```

**Example (good):**
```markdown
# Deployment
## Recovery
### Rollback
```

The first visible heading may start at any level. Repeated levels, transitions
to shallower headings, and headings inside fenced code or HTML blocks are not
reported. ATX and Setext headings, including blockquoted headings, participate
in comparisons through the shared Markdown parser.

---

### M009: Bare URL in Prose

Detects raw HTTP(S) URLs in Markdown body prose. Findings are high-confidence
informational diagnostics on the exact URL and suggest using descriptive
Markdown link text.

**Example (bad):**
```markdown
Read https://example.com/installation before deploying.
```

**Example (good):**
```markdown
Read the [installation guide](https://example.com/installation) before deploying.
```

Markdown link destinations, autolinks, reference definitions, inline and
fenced code, headings, lists, blockquotes, tables, demonstration sections, and
sentences explicitly describing a literal URL are excluded. Sentence source
maps preserve exact URL spans, including balanced parentheses, while trailing
prose punctuation is omitted.

---

### M010: Non-Descriptive Link Text

Detects Markdown links whose visible label does not describe the destination.
Findings are high-confidence warnings on the label text and suggest replacing
it with destination-specific wording.

**Detected labels:**
- `here`
- `click here`
- `this link`
- `link`

**Example (bad):**
```markdown
Read [click here](/installation) before deploying.
```

**Example (good):**
```markdown
Read the [installation guide](/installation) before deploying.
```

Matching is case-insensitive and ignores whitespace differences, but the whole
visible label must match. Additional descriptive words are not reported.
Autolinks, images, reference definitions, undefined references, code, HTML
blocks, and demonstration sections are excluded. Inline and resolved reference
links are checked through the shared Markdown parser.


---

### M011: Unresolved Same-Document Fragment

Enabled only with `markdown_anchor_style = "github"`, this experimental
informational rule reports a static same-document destination without a matching
heading or supported explicit HTML anchor. Findings have high confidence and
cover the original destination. A used broken reference definition produces one
finding at its destination, regardless of the number of uses.

The policy follows [GitHub's section-link documentation](https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/basic-writing-and-formatting-syntax):
heading display text is lowercased, spaces become hyphens, punctuation is removed,
and duplicate heading slugs receive numeric suffixes. Custom HTML `id` and legacy
`a name` anchors remain case-sensitive and do not consume heading suffixes.
Percent-encoded fragments are decoded before comparison. Supported destinations
and titles follow the static single-line boundaries in
[CommonMark](https://spec.commonmark.org/0.31.2/#link-destination).

Images, empty fragments, external URLs, and cross-file fragments are excluded.
Code examples cannot create targets. Liquid/MDX documents with generated-content cues are
skipped conservatively; this is not a general Markdown renderer. The shared
parser's supported ATX, setext, and blockquote heading syntax is reused. Default
scans keep the renderer off, including when M011 has a severity override.
The all-rules evaluation track explicitly records the GitHub renderer policy.

**Example (bad):**
```markdown
Read [installation](#install) before starting the service.
```

**Example (good):**
```markdown
# Install

Read [installation](#install) before starting the service.
```

---

### M012: Unresolved Local Markdown Target

Checks literal relative `.md` and `.markdown` links inside an explicitly enabled
project root. Existing targets remain valid; missing files are reported at the
link destination. Cross-file fragments require `markdown_anchor_style = "github"`
and reuse M011's heading/HTML anchor policy. Used reference destinations, titles,
balanced parentheses, escaping, Unicode and spaces follow the supported static
link parser. M011 still owns same-document fragments.

This experimental INFO/MEDIUM rule defaults to off. Absolute/root-relative paths,
queries, encoded separators, remote URLs, generated routes, MDX targets and
out-of-root paths are unsupported. Static symlink escapes are rejected before
content reads; no adversarial filesystem-race guarantee is made. Unreadable or
unsupported fragment targets receive a neutral validation advisory. Source
paths must be absolute inside the declared root; relative virtual stdin names
have no local context. Repeated targets are read once per scan with a concurrent
cache; the cache resets between scans. No network access occurs.

The executable examples require a project containing `setup.md` with the
heading `# Install`; `missing.md` is absent.

**Example (bad):**
```markdown
Read [Install](missing.md).
```

**Example (good):**
```markdown
Read [Install](setup.md#install).
```
