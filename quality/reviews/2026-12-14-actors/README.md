# Do questions about actors and actions improve local edits?

**Step 6 development study, December 14, 2026.** Keep both prototypes
experimental. They helped ProseProbe choose which questions to ask. On
all 16 new model drafts, the edited text was identical with and without
the change.

## What happened to the prose?

Gemma 4 12B and GPT-OSS 20B each wrote eight drafts and edited those drafts
and 36 short challenges. For each passage we compared the draft (D), the
editing prompt alone (P), the same prompt with the current profile (B)
and a version with one change to the feedback (C). Identical requests
shared an answer. All 16 draft requests and 179 distinct edit requests
completed. Gemma reported a Metal assertion on shutdown after we had
saved and verified all of its answers.

**Generated drafts.** Only one of the 16 received different feedback.
Gemma wrote that a market move had been agreed. The new question asked
whether the brief identified who agreed. The brief said the decision maker
was unknown. Both edits announced the move and said the date was still
open. On 24 earlier pilot drafts, neither prototype changed the notes.
We did not count those earlier drafts as new edits.

Readers preferred the prompt-only revision to the first draft in all 32
judgments. They also preferred the trial revision to the first draft in
all 32. Against the prompt alone, the trial had two wins, 28 ties and two
losses. Both differences came from existing feedback on GPT-OSS drafts.
The new questions contributed no measurable benefit on this sample.

The identical edits could still be wrong. In one procedure, GPT-OSS
required a reboot whenever a version number changed. The brief said only
that a restart was optional if the version stayed the same. That extra
requirement appeared in the draft and survived every editing condition.

**Authored challenges.** Changing the advice changed 58 of 72 requests
and 22 final texts. Each model had two GPT-6 readers in separate contexts.
They ranked anonymous versions for naturalness, then checked the facts
after locking their rankings. Identical texts appeared once. The counts
compare C against B. Each brief contributed four judgments across the two
models.

| Intervention | Passages | Wins | Ties | Losses |
| --- | ---: | ---: | ---: | ---: |
| Verb question, authored | 12 | 2 | 41 | 5 |
| Business responsibility, authored | 12 | 8 | 31 | 9 |
| Technical responsibility, authored | 12 | 2 | 41 | 5 |
| Assigned intervention, generated | 16 | 0 | 32 | 0 |

Counting each authored passage once by the balance of its four judgments,
the verb trial helped one and hurt two. The responsibility trial helped
two and hurt eight. Neither passed the screen for a wider study. These
small, deliberately selected examples cannot establish an effect on human
readers. Several comparisons turned on headings or boldface.

Across both samples, Gemma had four wins, 80 ties and four losses.
GPT-OSS had eight wins, 65 ties and 15 losses. Giving each of the 26
source groups equal weight, wins minus losses averaged −3.4 percentage
points. The 95% interval from 10,000 resamples ran from −11.5 to +4.8
points. This pooled estimate describes the trial mix. The three changes
were never enabled together.

- **Specificity.** In V4a, both models originally said the school board
  “voted to reopen the gym.” The new question steered them toward “decided.”
  All four readers preferred “voted,” which matched the stated purpose.
- **A useful passive.** In B5a, both models originally wrote “Someone
  decided to sell the hall.” With the conditional question both retained
  “A decision was reached to sell the hall.” All four readers preferred
  the passive. The question still counts as unnecessary because the brief
  ruled out identifying the decision maker.
- **Meaning.** Withholding an actor note in T4b let GPT-OSS keep “should”
  where its earlier edit had imposed “must.” Withholding a different note
  in T2b exposed a problem in the prompt-only edit. GPT-OSS added “manually”
  to the instruction to copy files. The brief left the method open.

Both readers agreed on six material errors in 44 GPT-OSS edits under
each policy. Five persisted, one disappeared and one appeared. The four
errors on fresh drafts persisted. Neither policy produced an agreed
material error in the 44 Gemma edits. The new error in T2b alone rules
out adopting the responsibility trial under the [implementation plan](../2026-12-14-style/implementation-plan.md).

The trial reduced input from 17,793 to 17,065 tokens across 88 edits.
These counts include each condition's share of identical requests. Both
models shared the machine, so timings cannot isolate a speed difference.

## What the questions caught

A separate GPT-6 reviewer saw the shuffled [authored passages](pairs.json)
and their facts before seeing any diagnostics. The [prior judgments](opportunities.json)
call for six verb questions and eleven questions about responsibility.
They count an unnecessary question as a cost even if both models ignore it.

| Intent and policy | Useful | Missed | Unnecessary | Disputed | Correctly silent |
| --- | ---: | ---: | ---: | ---: | ---: |
| Verb, existing profiles | 0 | 6 | 0 | 0 | 6 |
| Verb, trial | 6 | 0 | 0 | 0 | 6 |
| Business responsibility, G014 | 5 | 0 | 7 | 0 | 0 |
| Business responsibility, trial | 5 | 0 | 1 | 0 | 6 |
| Technical responsibility, G024 | 6 | 0 | 5 | 0 | 1 |
| Technical responsibility, trial | 6 | 0 | 0 | 0 | 6 |

Each row covers twelve passages. A question about who decided receives
no credit for suggesting a stronger verb. For instance, G014 already
asked about the actor in “A decision was made by the board to reopen the
gym.” The verb trial marked “decision” and asked whether “The board
decided to reopen the gym” fit. The editor kept both identifiers and the
hashes of both findings. G011 still needs three matches.

The responsibility trial keeps the person carrying out a decision separate
from the person who made it. In “It has been agreed that Nina will deliver
the books,” Nina will deliver them. Only the brief says the committee
agreed. In B5a the brief says the decision maker is unknown. The draft
omits that detail, so the conditional question still wasted a reader's time.

The six verb cases cover inspection, analysis, evaluation, decision, review
and examination. Controls include a request for an analysis, a methods
section, a passive that continues the topic and “the application of record.”
The actor cases include deadlines, named roles, an automated service and
a recommendation that must stay optional.

### Limits of the prototypes

An independent audit could trace each of the 37 delivered trial questions
to the source and its action. In separate probes the first verb prototype
mistook “by Thanksgiving” and “by Zoom” for evidence of who inspected a
bridge. The revised prototype requires the brief to confirm a bare name,
action and object in a passive before offering the active version.
It accepts a narrow range of direct statements. Two authored cases already
gave the desired wording in the facts. The requirement prototype now stays
silent when it cannot parse an embedded clause such as “Nina uploads the
files.” These checks came after the first scan. A fresh replay reproduced
all 179 editing requests in the original order, byte for byte.

The role and verb lists are small. They cannot resolve arbitrary names,
qualifiers or indirect references. G014 and G024 still determine which
sentences reach the responsibility check. It can miss a clue outside the
sentence. These were development examples. The implementers saw the
authored cases while refining the patterns. No held-out briefs or human
ratings were used.

## Reproduce the comparison

Use the [offline editing protocol](../../local-editing.md) and the
[pilot model settings](../2026-12-14-pilot/development.json). Both model
hashes matched. Before generating drafts, we assigned each of the
[eight new briefs](briefs.json) to one intervention. Each model wrote
one draft per brief with seed 681 and edited all 36 authored passages.
Each target and its control belong to the same source group.

The worker can use a single private answer directory for both stages.
Run these commands from the project root with fresh paths.

```sh
rtk proxy env PYTHONPATH=. .venv/bin/python quality/reviews/2026-12-14-actors/study.py design .cache/new-actors
# Run the offline worker on drafts.json.
rtk proxy env PYTHONPATH=. .venv/bin/python quality/reviews/2026-12-14-actors/study.py prepare .cache/new-actors .cache/answers
# Run the worker on requests.json.
rtk proxy env PYTHONPATH=. .venv/bin/python quality/reviews/2026-12-14-actors/study.py collect .cache/new-actors .cache/answers
# Collect separate ranking and fidelity readings in .cache/new-actors/ratings.json.
rtk proxy env PYTHONPATH=. .venv/bin/python quality/reviews/2026-12-14-actors/study.py score .cache/new-actors .cache/new-actors/ratings.json
rtk proxy env PYTHONPATH=. .venv/bin/python quality/reviews/2026-12-14-actors/report.py .cache/new-actors .cache/new-report.json
```

The [results](results.json) include paired votes, group intervals, errors,
disagreements, token use and digests. The keys V, B, T and N identify verb,
business, technical and generated passages. In each comparison a vote of
1 favors the first version, 0 records a tie and −1 favors the second.
The private study files live in `.cache/actors-1214/study/`. Keep raw
responses, reader packets and label mappings private.
