# Reader comprehension and paragraph flow

**Step 7 development study, December 14, 2026.** Keep the current profiles.
The trial helped readers answer two more questions on the authored
examples. On drafts written by the models, comprehension stayed the same
and 30 of 32 edits were identical to the current workflow's edits.
The most promising question for a further test asks writers to unpack a
string of nouns. A question about an ambiguous pronoun helped in one
case, but the broader reference trial introduced factual errors.

## Could readers recover the facts?

| Passage source | Editing prompt alone | Trial feedback |
| --- | ---: | ---: |
| Authored challenges | 45 of 48 | 47 of 48 |
| Fresh model drafts | 15 of 16 | 15 of 16 |
| Total | 60 of 64 | 62 of 64 |

Both gains came from Gemma. In A1a, the trial prompted Gemma to expand
QBR to “quarterly business review.” In R1a, the original edit said
“Nina told Sara that she had missed the train.” The reader could not
tell who missed it. After the question, Gemma wrote “Nina told Sara
that Sara had missed the train.” Repeating the name sounded stiff to
one reader, but the second version answered the question.

Two misses persisted. In R4a, neither reader could tell that only the
scanner failure delayed work. In R7, GPT-OSS left “she” ambiguous after
mentioning Lena and Iris. The narrow two-name pattern missed the wording
in this fresh draft. Two extra correct answers on a small sample with
many identical versions warrant a follow-up, especially on new drafts.

## Which edits sounded more natural?

Each authored trial used twelve passages, two models and two readers
per model. Wins favor the trial over the current feedback. The last two
columns count distinct source briefs by the balance of their four votes.
They describe preferences only. A more natural edit can still be wrong.

| Intervention | Wins | Ties | Losses | Briefs helped | Briefs hurt |
| --- | ---: | ---: | ---: | ---: | ---: |
| First-use terms | 2 | 41 | 5 | 1 | 3 |
| References | 15 | 27 | 6 | 4 | 1 |
| Nested clauses | 2 | 40 | 6 | 0 | 2 |
| Stacked modifiers | 9 | 35 | 4 | 2 | 1 |
| Interrupted subject and verb | 5 | 32 | 11 | 0 | 3 |
| Paired lists | 10 | 30 | 8 | 3 | 2 |
| Topic continuity | 8 | 33 | 7 | 2 | 3 |
| Paragraph emphasis | 9 | 32 | 7 | 4 | 3 |
| All authored examples | 60 | 270 | 54 | 16 | 18 |
| Fresh drafts, assigned intervention | 1 | 60 | 3 | 0 | 1 |

The trial changed 62 of 192 authored edits. Across both samples, Gemma
had 25 wins, 187 ties and 12 losses. GPT-OSS had 36 wins, 143 ties and
45 losses. Giving each of 64 source groups equal weight, net preference
was +0.4 percentage points. The 95% interval ran from −4.5 to +5.5
points across 10,000 resamples. That describes the mixture of trials.
We never tested all eight together.

**The strongest result on fresh drafts came from editing itself.**
Readers preferred the prompt-only edit to the initial draft in 54 of
64 judgments, with three ties and seven losses. Against that prompt alone,
the trial had three wins, 50 ties and eleven losses. That comparison
also includes the existing scanner's feedback.

Just four fresh drafts received different notes between the two scanner
conditions. Only two edits changed, both from GPT-OSS. In A7 the trial
postponed an explanation of QBR until the second sentence. In E8 it
removed “to cover” from a fundraising update. The other six interventions
changed no fresh notes. As a separate check, we tried all eight on 40
earlier development drafts. Only the general emphasis guide changed
feedback there, on 30 drafts. We did not count these as new model edits.

## What changed the meaning?

Four additional blinded GPT-6 readers checked 54 disputed versions against
the briefs. The [initial results](results.json) retain the disagreements.
The [separate rulings](adjudication.json) identify the affected case,
method and text digest. Identical versions share the same decision.

| Material errors after review | Current feedback | Trial feedback |
| --- | ---: | ---: |
| Gemma, 96 authored edits | 8 | 5 |
| GPT-OSS, 96 authored edits | 15 plus one unresolved | 15 |
| Gemma, 16 fresh edits | 3 | 3 |
| GPT-OSS, 16 fresh edits | 9 | 9 |

Eight authored errors disappeared and five appeared. One more case
remained unresolved in the current version. On fresh drafts, the same
twelve edits had material errors in both conditions.

- **Stacked modifiers.** In M4a, GPT-OSS originally directed students to
  check a library website or ask staff about a new date. The brief gave
  neither instruction. The trial produced “The deadline for renewing
  student library cards has moved.” This question earned another test on
  natural examples. It had no effect on the four fresh drafts assigned to it.
- **References.** Three GPT-OSS edits gained material errors. In R4b,
  once the “This means” note disappeared, the edit added a
  promise to get the scanner back online. The brief made no such promise.
- **Topic continuity.** In T2a, Gemma preserved the roles of the chute
  and sorter. In T4a, GPT-OSS added a gate controller that the brief
  never mentioned. A correct decision to leave a chain alone cannot
  guarantee that a model will preserve its meaning.
- **Interrupted clauses.** In I5a, Gemma put a committee decision after
  both meetings. The brief gave meeting dates but no decision time.

Keep the noun-string question and paired-list exception available for
another development comparison. The list exception removed unnecessary
questions without a new material error, but we saw no clear factual
repair from it. Keep the emphasis question in the editing guide. No
intervention showed enough benefit on fresh drafts for a profile change.

## How we tested the questions

Gemma 4 12B and GPT-OSS 20B wrote one draft each for [16 new briefs](briefs.json).
We assigned each brief to one intervention before generation. Both models
also edited all 96 [authored passages](pairs.json). Each trial included
six matched pairs, at least two audiences and deliberately good writing.
A separate GPT-6 reviewer marked the [opportunities](opportunities.json)
before seeing any diagnostics. These are development examples. The
authors of the experiments could see the examples, and the briefs often
supplied useful wording. We kept the confirmation set closed.

For each of the 224 model and passage combinations, D is the draft.
P is a revision with a common editing prompt. B adds feedback from the
current profile. C changes just one aspect of B. The same model edited
the same draft under each condition. An identical request reused its
answer. Every question was optional. We kept the limit of two findings
per paragraph and 200 bytes of feedback per draft. The emphasis question
was a general instruction subject to the same budget.

Eight GPT-6 readers ranked anonymous revisions and the original for
naturalness. Two read each case in different orders. Each saw just one
member of a matched pair and one model per brief. Identical texts appeared
once. Readers locked rankings before checking facts, responsibilities,
uncertainty and unsupported additions against the source. We retained
disagreements. These readings cannot establish what human readers prefer.

Two other readers answered questions without seeing the brief. We selected
one member of each authored pair and all 16 new briefs. The protocol
assigned one model per brief and randomly assigned one reader to P and the
other to C. Overall, each model supplied 32 of the 64 passages. For the
fresh briefs, Gemma supplied twelve and GPT-OSS four. Readers saw identical
text in 40 comparisons. Only one of the fresh comprehension cases involved
a change from B to C. The comprehension result compares the complete editing
workflow with the editing prompt alone.

### Listening to the endings

We used the installed Samantha voice to listen to selected passages beside
the edits. This was a separate editorial check, outside the blind scores.
Both models kept “I packed his shirts. I packed his slippers. He was gone.”
The two parallel sentences give the last, shorter one its force. Both also
moved the dog reveal to the end with or without the extra guide.

GPT-OSS expanded “I opened the box. Nothing.” to “I opened the box. Inside,
I expected something. It was empty.” The guide removed that invented
expectation. “I opened the box. It was empty.” still loses the sudden stop
after “Nothing.” The original deserves consideration even when the edited
text preserves every fact.

## What the scanner caught

Each row below covers twelve authored passages. We counted a useful
question once per passage, even when the check found two terms. A missed
opportunity means the reviewer wanted the question and the editor never
received it. An unnecessary question counts as a cost even if the
revision ignored it. We kept disputed cases separate.

| Trial | Useful B → C | Missed B → C | Unnecessary B → C | Disputed |
| --- | ---: | ---: | ---: | ---: |
| First-use terms | 0 → 6 | 6 → 0 | 0 → 0 | 0 |
| References | 3 → 3 | 2 → 2 | 3 → 2 | 1 |
| Nested clauses | 0 → 3 | 4 → 1 | 0 → 2 | 0 |
| Stacked modifiers | 0 → 5 | 5 → 0 | 0 → 0 | 1 |
| Interrupted subject and verb | 0 → 5 | 5 → 0 | 0 → 0 | 1 |
| Paired lists | 6 → 6 | 0 → 0 | 6 → 0 | 0 |
| Topic continuity | 6 → 6 | 0 → 0 | 6 → 0 | 0 |
| Paragraph emphasis | 0 → 6 | 6 → 0 | 0 → 6 | 0 |

**Terms.** Ask about the first unfamiliar initialism in each document
or Python prose block. Accept nearby expansions in either order, common
units and terms the audience already knows. The question asks whether
the brief can explain the term. It never supplies an expansion. The
prototype handles three to six capital letters and an optional plural
ending. It can miss stylized names and definitions with irregular initials.

**References.** Revisit G019 and G022 using the preceding sentence when
available. Ask about a pronoun following two names without choosing
between them. The trial caught both two-name examples. It missed two
cases where a short sentence right before “This means” still left the
reader to choose between causes. The reviewer found “the former” and
“the latter” clear in two passages that received a question.

**Reading effort.** Neither G031 nor T008 caught the short examples of
nesting, noun strings or interruptions. The three separate trials check
for embedded subjects with consecutive verbs, a string of five to seven
words after a determiner and a seven- to 24-word aside before a likely
verb. They rely on English word forms. “The driver the manager hired
quit” escaped the nesting check because it missed the irregular verb.
A fourth trial withheld G031 on inventories of four to eight short pairs
after a shopping cue. It kept the six warnings about coordinated actions.
Longer descriptions of the same shopping list can still trigger G031.

**Topic continuity.** S010 normally reports a summary, which the editor
omits. To measure the exception, both B and C in this trial alone
anchored the same optional question on the first opening word. C withheld
it when each sentence ended on the likely subject of the next. The
private trace records openings and endings for the whole run. “The pump
fills a tank. The tank feeds a boiler. The boiler heats the school.” kept
its chain. The reviewed repeated openings on lines 45 and 105 of
[the Markdown fixture](../../../tests/fixtures/all_markdown_rules_fire.md)
still receive attention. Word overlap offers a clue. It cannot establish
the writer's intent.

**Emphasis.** Ask what the reader knows, what the paragraph establishes
and what deserves the last position. Read the revision aloud alongside
the source. Keep purposeful changes of subject, punch lines and deliberate
repetition. We tested this instruction on every assigned paragraph where
it fit. The six unnecessary questions measure that burden. The experiment
makes no claim to infer intent and adds no scanner rule.

## How to replay the study

Use the [local editing protocol](../../local-editing.md) and the
[pilot model settings](../2026-12-14-pilot/development.json). We checked
the local weights and tokenizer files against their recorded hashes.
The seed was 681. No model runs inside the installed CLI.

All 32 draft requests and 381 distinct edit requests completed. After the
first scan, we tightened the treatment of protected context, inventories
and topic boundaries. Those changes reproduced all 381 requests. One
later fix recognized “RPL stands for the Reading Partners List.” The
article before the expansion had caused a needless question. The corrected
study used 380 distinct edit requests, all already answered. We verified
that every output in every condition stayed identical across all 224
cases. Both scans are development work.

Gemma reported a Metal assertion on shutdown after all of its answers
had been saved and verified. The trial used 45,131 input tokens for C
across the two models, compared with 43,575 for B and 40,887 for P.
Counts include each condition's use of shared answers. The runtimes
shared a GPU for part of the study, so timing differences cannot establish
a speed advantage.

Run the stages below from the repository root with fresh private paths.
Use an offline worker for the two request files. Keep the private mapping,
unblinded answers and reader packets out of version control.

```sh
rtk proxy env PYTHONPATH=. .venv/bin/python quality/reviews/2026-12-14-flow/study.py design .cache/new-flow
# Run the worker on drafts.json.
rtk proxy env PYTHONPATH=. .venv/bin/python quality/reviews/2026-12-14-flow/study.py prepare .cache/new-flow .cache/answers
# Run the worker on requests.json.
rtk proxy env PYTHONPATH=. .venv/bin/python quality/reviews/2026-12-14-flow/study.py collect .cache/new-flow .cache/answers
# Collect independent readings in .cache/new-flow/ratings.json.
rtk proxy env PYTHONPATH=. .venv/bin/python quality/reviews/2026-12-14-flow/study.py score .cache/new-flow .cache/new-flow/ratings.json
rtk proxy env PYTHONPATH=. .venv/bin/python quality/reviews/2026-12-14-flow/report.py .cache/new-flow .cache/new-results.json
```

In the [results](results.json), A, R, N, M, I, P, T and E follow the
order of the eight trials in the naturalness table. Suffixes a and b mark the two
members of each pair. Numbers 7 and 8 identify fresh briefs. Positive
votes favor the first method in a comparison. Zero means a tie.
The private run lives in `.cache/flow-1214/verified/`.
