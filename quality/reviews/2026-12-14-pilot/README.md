# Local edits after the first four ProseProbe changes

**December 14, 2026.** The changes removed misleading advice. This pilot
found no reliable improvement in naturalness over the previous scanner.
Keep the scanner corrections and treat its findings as optional review
questions. Require a source check before accepting any rewrite.

## What changed on fresh drafts

Gemma 4 12B and GPT-OSS 20B each wrote from the same 12 new synthetic
[briefs](development.json) in six genres. Each received the same original
draft and editing instruction for three independent revisions. Two blinded
GPT-6 readers per model ranked the distinct texts before seeing the source
facts. Ties were allowed. The 48 preferences in each row cover **12**
independent source groups. Positive values favor the first method.

| Comparison | Wins | Ties | Losses | Net preference | 95% interval |
| --- | ---: | ---: | ---: | ---: | ---: |
| Candidate vs original scanner | 2 | 41 | 5 | −6.3% | −18.8% to +4.2% |
| Candidate vs prompt alone | 8 | 37 | 3 | +10.4% | −2.1% to +25.0% |
| Candidate vs unedited draft | 40 | 2 | 6 | +70.8% | +41.7% to +95.8% |
| Prompt alone vs unedited draft | 39 | 2 | 7 | +66.7% | +33.3% to +91.7% |

The strongest result was the edit itself. Both incremental comparisons
include zero. Against the original scanner, Gemma scored −12.5% and GPT-OSS
scored zero. Against the prompt alone they scored +16.7% and +4.2%.
The candidate produced the same text as the original scanner on 20 of
24 drafts and the same text as the prompt alone on 18. All readers were
AI agents from one family. Human preference and author acceptance are unknown.

The original scanner produced 12 findings on nine drafts. The candidate
produced eight on six. Five drafts received different review notes across
three briefs. On those five the candidate earned two wins, three ties and
five losses. The other drafts stayed in the main comparison. Rescanning
each set of 24 edits found nine diagnostics under the original policy
and five under the candidate policy for **each** editing method.

- **A helpful omission.** Both GPT-OSS readers preferred the candidate's
  bowl essay (L04) to the earlier assisted edit. G002 no longer reads
  `possibly` inside `impossibly thin`. The revision lets the potter's thumb
  fit the dent without inventing a place to rest a hand. Both readers
  still questioned details added to the memory.
- **A worse edit.** In L02, V001 stopped suggesting `use` for the word
  `harness`. The model still received a vocabulary question. GPT-OSS kept
  the joke about a “canine nap session” and added “like it’s the ultimate
  comfort.” Both readers preferred the earlier edit and the prompt alone.
- **An unresolved construction.** G003 correctly left Gemma's coordinated
  duties alone in L09. The GPT-OSS phrasing `tasks will be checking`
  still drew a warning. Both readers preferred the original scanner's
  Gemma edit, which offered to walk the new assistant through the handoff.
- **A missed fact.** In L12 nobody asked visitors why they paused. Both
  models instead described questions the visitors did not ask. The
  revisions retained that change. The [initial reading](priorities.md)
  recorded the problem before scanner feedback.

All four methods preserved the specified quote and file name on both
models. The diff check also flagged the removal of an invented quotation
about the dog's taste in fashion and a punctuation change around
`intaglio`. A reviewer must decide what belongs. On the 24 generated cases
both readers marked material problems in seven candidate edits, seven
original-scanner edits and six prompt-only edits. They left two, two and
one further cases unresolved, respectively. These are lower bounds.

## Targeted challenges

Six separate [authored drafts](challenges.json) exercised punctuation,
word senses, negation, sentence boundaries and lists. Across both models
and both readers the candidate scored 4 wins, 13 ties and 7 losses
against the original scanner and 2 wins, 17 ties and 5 losses against
the prompt alone. These cases were selected to expose problems.

**A factual error blocks adoption of automatic edits.** T05 said two
people had already volunteered for Saturday. After the candidate recognized
the curly apostrophe in `Let’s dive into`, GPT-OSS wrote “Saturday: 2
volunteers needed.” The other edits kept the count. Both readers flagged
the reversal. One also marked the number needed on Sunday unresolved,
so the automated summary conservatively lists the entire verdict as
unresolved. The note concerned the opening phrase. It supplied no reason
to change staffing. That difference warrants a check of quantities and
their roles in the source.

Two other GPT-6 readers independently answered one question per brief
from either the prompt-only or candidate version, with one model selected
per brief. All 24 development and 12 challenge answers matched their
keys. The Saturday reversal escaped this check because the question
asked about Sunday. Future tests should ask about both days. Full factual
review caught a problem that a single correct answer missed.

## Reproduction and limits

- Baseline B was a clean source archive of
  `13b2f18adb22561533469df7f05825bc1bc68d69` on main. The initial checkout
  also contained untracked evaluation notes, studies and the plan. C includes
  the step 3 and 4 changes. No existing baseline, configuration, corpus
  label or regression receipt changed. The [results](results.json) include
  input, scanner, evaluator and policy digests, raw preference counts,
  subgroup summaries, costs and uncertainty.
- Python 3.13.18 ran both scanners in isolated subprocesses with no baseline
  and the assigned profile. A 58-file audit included the 24 fresh drafts,
  six challenges and 28 prior pilot originals. The default policy,
  unprofiled info and all five profiles gave identical per-file diagnostics
  with reversed order and different hash seeds within each build.
  Unprofiled info counts fell from 59 to 53. The changes reflected intended
  boundaries, shared verbs, contractions and withheld substitutions.
- A rehearsal with saved synthetic answers preceded the edit comparison. The frozen B/B
  control produced identical requests in every case. Identical jobs ran
  once. Workers used fresh contexts, native templates, seed 681, 4,096-token
  budgets, a 512-token completion cap, temperature 0.7 for drafting and
  greedy editing. The two grouped feedback limits were two notes per
  paragraph and 200 UTF-8 bytes per draft. These conservative limits excluded
  three baseline notes and one candidate note on generated drafts.
- All **89** offline calls completed. There were 24 drafts, 35 distinct
  development edits and 30 challenge edits. The M3 Max ran Gemma QAT Q4_0
  through llama.cpp and GPT-OSS MXFP4 Q8 through MLX with low reasoning.
  No smaller 3–8B model was available. Gemma's backend reported a Metal
  assertion during shutdown after all its responses had been saved.
  All output records passed validation and replay.
- Across the 24 development edits, stand-alone prompt token costs totaled
  7,144 for prompt alone, 7,453 for B and 7,376 for C. Median candidate edit
  times were 6.71 seconds on Gemma and 8.61 on GPT-OSS. The 90th percentiles
  were 14.83 and 14.51 seconds. Concurrent work and caching affect timings.
  Reader time was unavailable.
- The [benchmark guide](../../local-editing.md) describes the file format,
  verifier and scoring. All 180 packets across both runs received ratings.
  The scorer resampled whole source groups 10,000 times with seed 681.
  Intervals are conditional on these readers and models. The final evaluator
  reproduced requests, diagnostics, blind packets and mappings from saved
  answers. Offline scoring reproduced both saved reports byte for byte.
  The run directories are local and ignored by Git.
- The scanner checks passed all 110 new paired cases. The baseline failed
  82 and passed 28 controls. The full suite passed 4,404 tests. Coverage
  was 96.59%. The curated regression gates retained exactly six known
  mismatches across all rules and four in production. The general profile
  returned 147 expected findings, four extra findings and five eligible
  misses. Technical documentation returned 292, five and zero.
- The CLI startup probe measured 64.5 ms. The 10,000-file memory probe
  peaked at 25.7 MB. On the same 58 files with the
  technical documentation profile, median cold CLI time across five trials
  went from 285.90 to 285.31 ms. Warm in-memory time rose from 166.26 to
  172.03 ms. These measurements can vary with machine load.

This development pilot used one seed and short synthetic texts. It
did not use user drafts or a reserved confirmation sample. Keep the
source-mapping and advice corrections. Test whether withholding the entire
note on a literal use helps before expanding advice to other rule families.
