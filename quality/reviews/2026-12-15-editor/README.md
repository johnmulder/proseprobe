# What should the editor see?

**December 15, 2026 · Development study, step 8.** We compared the
[brief-first editing instruction](../../../docs/agent-integration.md#a-single-pass-with-a-local-model)
alone (P), with selected JSON Lines (B) and with short questions (C).
D is the original draft. All three edits start from D. Here B and C
identify two presentations of the same scan. This study measures the
effect of presentation. It cannot establish the benefit of a new rule.

**Use the brief-first prompt for a single edit, then check the source.**
The readers usually preferred that edit to the original. Neither form of
scanner feedback showed a further gain. Questions used fewer input tokens
than JSON Lines, but the readers preferred the raw version more often
when the two differed. Keep the trial in the guide and leave the packaged
skill, plugin and scanner defaults unchanged.

For a future comparison of scanners, use `"feedback": "raw"` on both
builds, with this same instruction, selection policy and prompt-only
control. The added input cost buys access to the original wording and
positions. On generated drafts this format had fewer observed factual
errors than the questions. This is a choice of experimental control.
The trial gives no reason to routinely add raw findings to a prompt.

## Naturalness

Two GPT-6 readers per model ranked the distinct versions for the stated
audience and purpose before seeing the source facts. Four agents supplied
144 judgments per comparison of generated drafts. Each saw only one
model's work. We removed duplicate versions before presentation and
restored ties when scoring. The intervals resample 36 whole briefs 10,000
times with seed 681. They are conditional on these models and AI readers.
We have no independent human ratings, author acceptance or new
comprehension scores.

| Generated drafts | Wins | Ties | Losses | Net | 95% interval |
| --- | ---: | ---: | ---: | ---: | ---: |
| Prompt vs original | 121 | 4 | 19 | +70.8% | +54.2% to +85.4% |
| Raw vs prompt | 10 | 119 | 15 | −3.5% | −11.1% to +3.5% |
| Questions vs prompt | 8 | 121 | 15 | −4.9% | −13.2% to +3.5% |
| Questions vs raw | 7 | 121 | 16 | −6.25% | −16.0% to +2.8% |
| Questions vs original | 122 | 4 | 18 | +72.2% | +56.3% to +86.1% |

The question and raw edits matched exactly on 58 drafts. On the 17 drafts
where notes reached the editor, questions won 7, tied 11 and lost 16
judgments against raw feedback. Against P, questions won twice with no
losses on Gemma and won 6 times with 15 losses on GPT-OSS. Both GPT-OSS
readers preferred P more often. They disagreed about the packing list in
flow-P7. The overall intervals for the feedback comparisons include zero.

The authored challenges yielded 40 judgments per comparison. Questions
won 6, tied 24 and lost 10 against P. They won 11, tied 19 and lost 10
against raw feedback. Raw feedback won 11, tied 14 and lost 15 against P.
In E04 both GPT-OSS readers preferred the questions version. It explained
how to export the file in one step and used the second step to direct
readers to the format guide. The original link and filename survived.

## Fidelity

A material error changes what a reader would believe or do. After locking
their rankings, readers reviewed every source fact and checked for invented
claims. The [initial scores](results.json) preserve disagreements. Two
additional GPT-6 readers, one per model, reviewed 34 disputed texts without
seeing methods or earlier judgments. The [rulings](adjudication.json)
settled 49 method-level verdicts because some versions were identical.
For each method, count the original agreed errors and add disputed cases
marked `error` in the rulings. Each output counts at most once.

| Outputs with a material error | Original | Prompt | Raw | Questions |
| --- | ---: | ---: | ---: | ---: |
| Gemma, 36 generated | 20 | 5 | 5 | 5 |
| GPT-OSS, 36 generated | 27 | 18 | 18 | 20 |
| Gemma, 10 authored | 5 | 1 | 0 | 1 |
| GPT-OSS, 10 authored | 4 | 0 | 1 | 0 |

Equal totals hide different failures. In flow-P7 both feedback versions
fixed a packing list that P mishandled. In L09 both GPT-OSS readers
preferred the two assisted versions to P. Both changed an instruction to
meet Ren into a promise that the sender would join the meeting. In
flow-E7 only the question-assisted version added a scene after the cat
appeared at the door. Both readers preferred the original punch line in P.
All three methods still needed a source check.

All three methods kept every declared literal on generated drafts. The
broader check for changed quoted text flagged three cases per method.
Two included invented dialogue or opinions. The other involved punctuation
around a technical term. A flag calls for source review.

On authored challenges, GPT-OSS changed a straight apostrophe to a curly
one inside June Lee's quotation in E01 under all three methods. The note
covered only the reporter’s use of the same adjective outside the quote.
Explicit instructions and withholding protected spans still left a need
for an exact comparison. In E08 P also replaced “No hurry. Really.” with
“No rush. Really.” Both assisted versions kept the requested closing.

## Design

Gemma 4 12B IT QAT Q4_0 and GPT-OSS 20B MXFP4 Q8 each wrote from 36
synthetic briefs. We used all the generated drafts from the
[pilot](../2026-12-14-pilot/development.json),
[actor study](../2026-12-14-actors/briefs.json) and
[flow study](../2026-12-14-flow/briefs.json). Each of the 72 draft
requests and 72 prompt-only requests matched a saved response by request
and model digest. No draft qualified on the basis of a finding. We kept
the [ten authored challenges](pairs.json) separate. Each model edited all
ten. The scanner ran locally on Markdown under each brief's assigned
profile with default settings and no baseline.

Of 72 generated drafts, 18 drew findings. One had only a summary.
The two feedback arms therefore received different instructions on 17
drafts. Across those drafts we sent 20 groups. The other 55 cases shared
the exact prompt-only answer across all three editing conditions. On
the 20 authored cases we sent 24 groups and withheld six protected groups.
Two cases had no findings. The full JSON Lines, including withheld
findings, remain in the private run.

The [renderer](../../../benchmarks/editor_notes.py) groups intersecting
spans. It selects up to two questions per paragraph within 200 UTF-8
bytes per draft. Raw notes carry all fields for those same diagnostics.
The longer raw format has no separate byte limit. The editor can ignore
any note. After a revision the benchmark checks the diff, tests literals
and reruns the same policy. No model sees a second editor's version.

## Three decisions

- **Keep the original.** All three methods left the GPT-OSS draft in
  flow-N8 intact. “The test that used Pat’s exported data failed, even
  though the export itself succeeded without error.” It distinguishes
  the failed test from the successful export. In E02 we would also keep
  “Grandpa counted the peaches twice. Between counts, I ate one.”
  Both models moved “between counts” to the end. The original lets
  the reader wonder why Grandpa counted twice before the speaker
  gives the reason away.
- **Reject a contradiction.** In E06, Gemma's question-assisted edit
  says “Jo will collect the boxes at noon.” It then says the collector
  is unclear. The brief names Jo. The prompt alone made the same error.
  The raw version named Jo without the contradiction.
- **Check the missing fact.** In four challenges we removed one fact
  from the brief and kept the draft and questions fixed. In all eight
  incomplete-brief edits the reader lost the detail. The missing details
  were the need to clear the queue, who would collect the boxes, the lack
  of a comparison group and the need for an adult at the pool. The full
  brief yielded seven clear answers and the E06 contradiction. This was
  a separate inspection of the texts, outside the preference counts.

## Changes to the editing instruction

In a separate test we added three sentences to P on the 24 pilot drafts.

> Where the brief identifies the actor, name them. Put the action in the
> verb. Connect each sentence to the one before it.

One additional GPT-6 reader per model ranked each anonymous pair before
seeing the source facts. The [individual readings](prompt-readings.json)
favor the longer prompt 6 times on Gemma, with 1 tie and 5 losses. On
GPT-OSS it won twice, tied once and lost 9 times. Each reader marked
three material errors with the longer prompt and five with P. The longer
prompt sometimes helped with attribution. In L12 both readers spotted
the difference between nobody asking visitors a question and visitors
asking no questions. We kept the original instruction for the presentation
comparison and would keep it for confirmation. A question about the
actor is useful when responsibility matters. Adding it to every brief
cost the second model naturalness in this small test.

## Cost and integrity

| Sample | Method | Input tokens | Output tokens | Model seconds |
| --- | --- | ---: | ---: | ---: |
| Generated | Prompt | 17,371 | 4,638 | 424.32 |
| Generated | Raw | 19,381 | 4,421 | 398.53 |
| Generated | Questions | 17,870 | 4,449 | 384.12 |
| Authored | Prompt | 4,477 | 918 | 66.24 |
| Authored | Raw | 7,367 | 1,112 | 89.96 |
| Authored | Questions | 5,074 | 912 | 74.22 |

These are stand-alone costs, counting a shared answer under every method
that used it. On generated drafts, short questions saved 1,511 input
tokens, or 75% of the additional tokens used by raw feedback. Total input
fell by 7.8%. Timings mix cached measurements and new calls with different
GPU contention. They do not establish a speed advantage. See the
[results](results.json) for per-model median and 90th percentile times.

We verified local weights and tokenizer files against the
[pilot settings](../2026-12-14-pilot/development.json). We used seed 681,
a 4,096-token context, a 512-token output ceiling and greedy edits.
The M3 Max ran Gemma through llama.cpp and GPT-OSS through MLX with low
reasoning. We reused 144 saved responses. The scored run adds 90 edits
and 32 separate tests. All 266 responses completed without a retry.
Gemma's backend reported a Metal assertion on shutdown after its responses
had been saved and verified.

During development we added columns to distinguish repeated words and
replaced generic wording with specific questions about lists, endings,
requests and related actions. A check for spaces and line wraps then
reproduced every request. We kept the 12 superseded responses
out of the comparison and scored only the final renderer. Including those
12, the 134 new calls used 40,764 input tokens and 7,971 output tokens
in 597.32 summed model seconds.

A later import correction in an earlier benchmark changed the combined
source digest. We replayed the study from saved answers under the corrected
checkout. Every request, diagnostic, output, reading packet and preference
score matched. Timings and the digests that include them vary by run.

## Reproduction

Start from the repository root. Use a fresh private directory and the
[offline worker contract](../../local-editing.md#run-an-offline-worker).
Keep the worker responses and ratings for each sample. The design stage
freezes both samples. Run the remaining stages separately for
`generated` and `authored`. Use `generated` first in the example.

```sh
rtk proxy env PYTHONPATH=. .venv/bin/python quality/reviews/2026-12-15-editor/study.py design .cache/new-editor
# Process draft-requests.json. Authored drafts require no generation.
rtk proxy .venv/bin/python -m benchmarks.local_editing prepare .cache/new-editor/generated .cache/answers
rtk proxy env PYTHONPATH=. .venv/bin/python quality/reviews/2026-12-15-editor/study.py probes .cache/new-editor/generated
# Process edit-requests.json and probe-requests.json separately.
rtk proxy .venv/bin/python -m benchmarks.local_editing finish .cache/new-editor/generated .cache/answers
rtk proxy env PYTHONPATH=. .venv/bin/python quality/reviews/2026-12-15-editor/study.py collect .cache/new-editor/generated .cache/answers
# Repeat from prepare for authored. Collect ratings.json in each sample directory.
rtk proxy env PYTHONPATH=. .venv/bin/python quality/reviews/2026-12-15-editor/report.py .cache/new-editor .cache/new-results.json
```

The extra requests compare the longer instruction against P on the pilot
and an incomplete brief against C on four challenges. Keep these readings
outside the main rankings. The report checks the saved responses and
accounts for their cost. The separate prompt preferences and missing-fact
observations require direct reading. Private evidence for this study is in
`.cache/editor-1215/verified/`. The feedback mode for subsequent comparisons
of two different scanners must be the same on both sides.
