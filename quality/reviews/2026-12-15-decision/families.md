# Which changes earned a place in the step 9 comparison?

The candidate keeps the step 3 and 4 corrections. Compare it with
`13b2f18` under the same five profiles. Leave the later prototypes in
the benchmarks. The [selection criteria](../2026-12-14-style/implementation-plan.md#how-to-select-experiments-for-steps-57)
require a useful change in the prose and no new material error.

This record draws only on earlier development studies. Gemma 4 12B and
GPT-OSS 20B edited synthetic material. GPT-6 agents judged the results.
Wins and losses count reader preferences for each change over its own
control. Several studies reused drafts, so keep their totals separate.

## Keep the scanner corrections

- [Phrase matching](../../../tests/test_rules/test_mapped_phrases.py).
  G002 no longer finds `possibly` in `impossibly`. G003 recognizes tested
  lists with a shared verb. S002 respects sentence and code boundaries.
  G011 and G012 count phrases across soft wraps at the existing thresholds.
  G009 and V002 recognize straight and curly apostrophes.
- [Replacement advice](../../../tests/test_rules/test_advice_safety.py).
  V001 keeps a finding but withholds a misleading synonym, as in
  `Use underscores`. V009 avoids producing `do not can`. V010, V011
  and V013 withhold substitutions that would damage the tested quotations
  or grammar. G029 protects quotations and asks about shifts in certainty.

The [pilot](../2026-12-14-pilot/README.md) passed all 110 focused tests.
The baseline passed 28. On 24 generated drafts the corrections earned
2 wins, 41 ties and 5 losses against the old scanner. The 95% interval
for net preference ran from −18.8% to +4.2%. Keep the fixes for accuracy.
Check any rewrite against the brief. In challenge T05, GPT-OSS changed
two people already signed up into two people still needed.

## Keep each profile's selection

All [five profiles](../../../src/proseprobe/profiles.py) include the 40
general rules and start at informational severity. Counts include those
shared rules. Confidence is the minimum for the profile.

| Profile | Rules | Confidence | Decision |
| --- | ---: | --- | --- |
| `general` | 40 | Medium | Keep S014. Defer adding the four economy rules and G016, G017 or G025. |
| `academic` | 45 | Medium | Keep G011 at three matches and G012 at five. Leave the single-action question experimental. |
| `business` | 44 | Low | Keep G014. The narrower actor question reduced interruptions but lost more votes than it won. |
| `journalism` | 43 | Medium | Preserve the current selection. Review quoted language against its source before accepting edits. |
| `technical-docs` | 79 | Low | Retain the existing economy rules. Keep G024 and G031 while testing actor and list exceptions separately. |

The [economy screen](../2026-12-14-economy/README.md) covered 134 passages.
Adding V009, V010, V011 and V013 to each of the first four profiles raised
accepted findings from 6 to 32 and extra findings from 2 to 6, with one
dispute. Only `general` received new model edits in this experiment.
The technical profile already selected all eight rules under review.

## What to test again and what to decline

| Family and evidence | Decision |
| --- | --- |
| [Economy and concreteness](../2026-12-14-economy/README.md#which-edits-helped) | Retest V009 and V010 together. On one brief all four votes favored keeping a decision to combine queues distinct from completing the work. The concrete outcome question split 6 wins and 6 losses. Ask the author for missing facts. |
| [Vocabulary and lists](../2026-12-14-economy/README.md#comparing-the-edits) | Reject removing the whole literal V001 note after 0 wins and 8 losses. Reject the mixed-list trial despite 6 wins and 1 loss. It introduced an unsupported speaker in one edit. |
| [Actors and verbs](../2026-12-14-actors/README.md) | Keep the questions experimental. On 12 authored passages per trial, verb questions won 2 and lost 5, business actor questions won 8 and lost 9, and technical actor questions won 2 and lost 5. One edit added an unsupported manual step. All 16 fresh edits matched their controls. |
| [Terms and references](../2026-12-14-flow/README.md#what-changed-the-meaning) | Revisit first use and ambiguous names separately. Correct answers rose from 45 to 47 of 48 on authored examples but stayed at 15 of 16 on fresh drafts. Reject the broader reference change after three new factual errors. |
| [Sentence structure](../2026-12-14-flow/README.md#which-edits-sounded-more-natural) | Retest noun strings (9 wins, 4 losses) and paired lists (10 wins, 8 losses). Defer the nested and interrupted clause questions. Across the two trials, five authored briefs drew more losses than wins and none drew more wins than losses. |
| [Paragraph flow](../2026-12-14-flow/README.md#what-the-scanner-caught) | Decline automatic topic exceptions. One revision invented a gate controller. Keep emphasis as an editorial question. Asking it on every paragraph produced six useful and six unnecessary prompts. |

## Keep the editing comparison fair

Use the [brief-first instruction and selected JSON Lines](../2026-12-15-editor/README.md)
for both scanners. On 72 generated drafts, questions saved 1,511 input
tokens but won 7 judgments and lost 16 against raw feedback. After review,
25 question-assisted edits contained a material error, compared with 23
each for raw feedback and the prompt alone. Raw feedback also lost more
often than it won against the prompt alone. Retain that control and
judge each candidate revision against its source.
