# Phase 5 · Does a targeted repair produce better prose?

**Keep the common editing prompt and check the whole result against the
source.** We tested Gemma 4 12B and GPT-OSS 20B on 72 drafts from
12 new briefs. The common rewrite yielded 28 usable passages that
both readers preferred to the draft. Limiting the model to one sentence
yielded six. The readers were blinded GPT-6 agents. Human preference
remains untested. The package, profiles, baseline and writing guidance
stay unchanged.

The biggest remaining problem was easy to miss while reading for style.
Both readers preferred the common edit to the draft on 66 assignments.
On 19 of those the edit had a material source error. Of the 50 common
edits that passed factual review, 20 missed the word range. A good
ranking alone cannot tell the writer whether to use a passage.

## Core results

Each row uses all 72 assignments. The [scores](core.json) also break
them down by model, genre, length and eligibility. An error is a material
problem in a completed passage. Usable means both accurate and compliant.
Joint success requires a usable passage that both readers preferred to
the original.

| Method | Completed | Met length | Errors / completed | Usable | Joint successes |
| --- | ---: | ---: | ---: | ---: | ---: |
| D, original draft | 72 | 53 | 44/72 | 23 | 0 |
| P, common rewrite | 72 | 39 | 22/72 | 30 | 28 |
| G, common rewrite only when selected | 72 | 45 | 26/72 | 33 | 12 |
| W, whole passage with one claim marked | 69 | 54 | 22/69 | 39 | 14 |
| L, one sentence with that claim marked | 68 | 51 | 29/68 | 31 | 6 |
| T, common rewrite plus length reminder | 69 | 49 | 22/69 | 36 | 25 |
| F, common rewrite plus fidelity reminder | 72 | 42 | 20/72 | 34 | 30 |
| M, modifier edit when eligible | 72 | 53 | 44/72 | 23 | 0 |

### What the readers preferred

The primary comparison was L against P. L gained a usable passage on
11 assignments and lost one on 10. The difference was +1.4 percentage
points (95% interval −19.4 to +20.8). Preference clearly favored P on
both models. L won 2 of 72 votes against P on Gemma and 10 of 72 on
GPT-OSS. The scoring rule counted four rejected L proposals as eight
losses. On the 68 completed pairs alone, readers chose P 122 times,
L 12 times and tied twice. Net preference for L was −0.79.

| Comparison | Wins | Ties | Losses | No vote | Net preference | 95% interval |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| L over P, primary | 12 | 2 | 130 | 0 | −0.82 | −0.94 to −0.68 |
| P over D | 133 | 2 | 9 | 0 | +0.86 | +0.74 to +0.96 |
| L over D | 35 | 89 | 20 | 0 | +0.10 | −0.01 to +0.20 |
| L over W, sentence restriction | 21 | 79 | 40 | 4 | −0.13 | −0.28 to +0.03 |
| G over P, skipping edits | 8 | 78 | 58 | 0 | −0.35 | −0.51 to −0.18 |
| W over G, target and response format | 12 | 68 | 64 | 0 | −0.36 | −0.60 to −0.10 |
| T over P | 41 | 25 | 78 | 0 | −0.26 | −0.42 to −0.08 |
| F over P | 48 | 35 | 61 | 0 | −0.09 | −0.28 to +0.11 |

L against D scored +0.24 on Gemma and −0.03 on GPT-OSS. L had eight
fewer usable results than W. Treating the four unavailable votes as
losses moved L against W to −0.16. W had the most usable results, but
on one accurate GPT-OSS draft it dropped a required qualification
about nonrespondents. It produced only half as many joint successes as P.

### What the sentence repair changed

Before the models edited the drafts, reviewers marked a specific
claim in each of 38 drafts that appeared to go beyond the source.
They kept 28 drafts and referred six. Independent judges found a material
error in 35 of the 38 selected drafts and nine of the 34 others.
Selection cannot certify a passage.

For the 38 selected cases, L scored four wins and 72 losses against P.
L produced 10 usable texts, P produced 12 and W produced 18. L made
26 replacements and chose to keep eight drafts. The validator rejected
three changes to boundaries or protected spans and one empty replacement.
W lost three proposals to new markup. All seven rejections were on
GPT-OSS. Rejected edits remained absent.

Every accepted replacement removed the exact marked excerpt. Of the
26 resulting passages, 11 went from a material error to factual approval,
13 still contained errors and two were already accurate. Three of the
11 newly accurate passages missed the length requirement. Across all
assignments, L had a material error on 13 texts where P was
accurate. The reverse occurred three times.

On the concert programme task, a sentence repair removed an unwarranted
exception to a request for a photo. Elsewhere, the draft still treated
a remembered change to the programme as certain. After adjudication,
the score shows a newly flagged fact and addition in that earlier
paragraph. Neither changed by a single byte. See the
[scoring notes](workflow.md#read-each-report) for the limits of
comparing evidence labels.

We also checked passages that met length requirements. Across D, P and L
respectively, reviewers identified unsupported additions in 27/53, 8/39
and 15/51, and missing details in 7/53, 2/39 and 8/51. These counts
require both readers to identify the problem type or an adjudicator
to confirm it. The two categories can overlap.

On the prespecified comprehension subset, readers answered correctly
on 10/12 assignments for L and 11/12 for P. L was absent once. Both
scored 10/11 on pairs with two completed texts. All 11 pairs differed.

### Length and fidelity reminders

On the 150–180 word tasks P shortened the median draft from 170 to
143 words. Only 5/36 rewrites were usable. On the 50–85 word tasks,
25/36 were usable. The length reminder T raised the longer median to
151 words among its 33 completions. Across both lengths, it gained six
usable results over P, or +8.3 percentage points (95% interval +1.4 to
+15.3). Readers preferred P, including on completed pairs. When revising
an accurate essay, GPT-OSS invented details of a train journey.

| Model and method | Met length / 36 | Errors / completed | Usable / 36 | Joint / 36 |
| --- | ---: | ---: | ---: | ---: |
| Gemma P | 19 | 4/36 | 19 | 19 |
| Gemma T | 23 | 3/36 | 22 | 19 |
| Gemma F | 19 | 2/36 | 19 | 16 |
| GPT-OSS P | 20 | 18/36 | 11 | 9 |
| GPT-OSS T | 26 | 19/33 | 14 | 6 |
| GPT-OSS F | 23 | 18/36 | 15 | 14 |

On GPT-OSS the fidelity reminder F improved joint success, while
its material error count stayed at 18/36. The errors moved between
assignments. For instance, a sign-off introduced another meeting place
on a public notice where P gave accurate directions. On Gemma, F
lost three joint successes. Across models its gain in usability over
P was +5.6 percentage points (95% interval −1.4 to +12.5). We found
no consistent reason to expand the default prompt.

### What the modifier filter missed

We excluded likely prepositions and words ending in `ing` when
screening for stacked modifiers. Of 72 drafts, 68 had no finding,
three had uncertain boundaries and one involved a list. M kept D
every time. The trial tells us nothing about the quality of a live
modifier repair.

In a diagnostic replay on phase 4 inputs, the filter removed all three
suspect matches on generated text. It retained four of six planted
examples. It also lost two genuine noun uses ending in `ing`. The new
name check accepted the structure of both older proposals that repeated
an allowed name. One still fell below the required length. These are
checks on known cases. Neither change warrants broader automatic editing.

## Longer passages

On the [separate stress test](stress-results.json), **no method produced
a usable edit that both readers preferred to the draft**. For these
300–500 word tasks, P won 20 of 24 votes against D. It reduced median
length from 348 to 269.5 words. Nine rewrites fell short and all three
within range included unsupported claims.

| Method | Met length / 12 | Errors / completed | Usable / 12 |
| --- | ---: | ---: | ---: |
| D | 11 | 8/12 | 3 |
| P | 3 | 6/12 | 0 |
| G | 6 | 6/12 | 2 |
| W | 11 | 9/12 | 2 |
| L | 10 | 7/11 | 3 |

Reviewers selected seven drafts. L returned six replacements and one
empty proposal. All three usable results under L were already usable
under D. L scored four wins and 20 losses against P, for a net of −0.67
(95% interval −0.92 to −0.33). In the six comprehension pairs, all
texts differed. Readers answered five of six questions correctly with
each method.

A letter about a ferry illustrates the risk. Removing an invented
action also removed the required detail about bicycles. The sentence
still attributed a photograph to the writer when the notes left
authorship uncertain. On another task W removed a warning about
repeated addresses from accurate instructions. Both problems would
escape a check confined to the marked phrase.

## What helped an editor?

The [review pilot](review.json) reused the same draft and common
rewrite for three independent editors on each of 12 prespecified cases.
The editors rotated between ordinary review, a source checklist and the
shipping profile's findings. They could keep, accept, repair one sentence
or ask the author. The checklist here was an aid to the editor. It was
separate from the fidelity reminder sent to the local model.

| Review | Repairs | Author referrals | Open checks | Initially usable | Joint successes | Usable after clarification |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Ordinary | 6 | 3 | 3 | 6/12 | 5/12 | 9/12 |
| Source checklist | 8 | 2 | 2 | 8/12 | 6/12 | 10/12 |
| Scanner findings | 8 | 2 | 4 | 6/12 | 5/12 | 10/12 |

For the primary checklist comparison, the gain was two usable passages
and no losses. The 95% interval for the gain runs from 0 to +41.7
percentage points. Each model gained one case. Preference was slightly
negative (7 wins, 4 ties, 9 losses, 4 unavailable votes, net −0.10).
The conservative estimate was −0.25. The scanner showed four findings,
gained two usable outcomes and lost two. Its net preference was zero.

Both readers agreed on the factual verdict for all 44 distinct texts. They found no material error in the 29 passages the editors proposed. All nine open checks
received source evidence in a separate pass without changing a text.
We kept the initial scores. One fewer referral and one fewer open
check account for the checklist's lead over ordinary review. There is
little evidence it improved error detection. We could not measure
whether it saved a human editor time.

### Knowledge and flow

We added one question to ordinary review in each of two [exploratory
comparisons](questions.json). One asked what background knowledge a
reader might lack. The other asked how paragraphs or sentences connect.
Each assignment used only one of those questions. Independent readers
answered the prewritten comprehension question on one passage each.
A separate grader accepted equivalent answers without seeing the method.

| Comparison with ordinary review | Answers correct across 12 assignments | Ordinary | Correct on complete pairs, each method | Correct on pairs with different texts, each method |
| --- | ---: | ---: | ---: | ---: |
| Reader knowledge | 10 | 8 | 8/9 | 6/7 |
| Paragraph flow | 9 | 8 | 8/9 | 7/8 |

The apparent gains came from fewer referrals. Ordinary reviewers
referred three cases, reviewers considering background knowledge one,
and reviewers considering flow two. The resulting passages could still
have open source questions. These follow-ups assessed comprehension
of proposed texts, with no separate factual panel for the two extra
questions. All 39 answers received the easiest effort rating. A single
literal question per brief was a weak test of rhythm or continuity.
There is no evidence here to adopt either aid.

## Decision and next experiment

No candidate met the [decision criteria](../2026-12-15-reevaluation/evaluation-protocol.md#7-decide-before-changing-defaults).
Keep the brief-first rewrite as the comparison standard. The common
rewrite still needs a source check, an explicit word count and the
author's judgment before use. Preserve the original when a patch fails.

1. Test a source check after the common rewrite. Let reviewers resolve
   concrete questions while they have the source open. Compare that
   workflow with an ordinary review that offers the same chance to
   clarify. Record active minutes and whether each question prevented
   a specific error. Keep referrals in the denominator.
2. For 150–180 word tasks, test restoring a missing source detail on a
   short rewrite. Require the reviewer to identify the detail and verify
   the resulting sentence in context. Check for invented filler, lost
   qualifications and changes in voice. Compare against the unmodified
   rewrite on fresh briefs.
3. Keep single-sentence repairs experimental. Test the strongest
   remaining proposal on fresh permissioned sources and a verified
   smaller model. Collect human judgments of naturalness, factual
   accuracy, review time and author acceptance before any release.

## Design and limits

The [protocol](../2026-12-15-reevaluation/evaluation-protocol.md)
defines the comparisons. See the [workflow](workflow.md) for commands,
file formats and replay requirements for the [research code](../../../experiments/local_revision/outcomes/).
The [core recipe](core-study.json) pairs [12 new briefs](briefs.json)
with two local models and three draft seeds. Each of six genres has
one 50–85 word task and one 150–180 word task. A [separate recipe](stress-study.json)
covers [six 300–500 word tasks](stress.json), one per genre, with
one seed. The 12 core and six stress sources are original synthetic
development material. We left the reserved material closed.

We used fuller source notes after [phase 4](../2026-12-15-selective/README.md)
found frequent unsupported additions. Changing the briefs makes a
direct comparison across phases unreliable. We compared methods on
the **same** draft within this study.

We verified both [model identities](../2026-12-15-decision/development.json).
Gemma 4 12B IT QAT Q4_0 ran in LM Studio llama.cpp 2.86.1 with reasoning
off. GPT-OSS 20B MXFP4 Q8 ran in MLX 0.32.5 with bundled Harmony and low
reasoning. Both ran offline on an Apple M3 Max. Each model edited its
own drafts in fresh contexts without tools. We used seeds 681–683,
draft temperature 0.7, greedy edits, 4,096 context tokens and completion
limits of 512 for core and 1,152 for stress. Two practice calls checked
the longer allowance before the study. They are excluded.

The 402 distinct study calls used 199,773 input tokens and 71,003 output
tokens. All 84 draft requests succeeded. Three of 318 edit calls hit
the token limit, all on GPT-OSS with the length reminder. We retained
the failures. The runs overlapped, so latency describes this machine
under load. Model costs exclude the agents who selected targets,
reviewed texts and graded answers.

### Reading the scores

Different isolated GPT-6 agents selected claims, made editorial
decisions, judged passages, answered questions and resolved disputes.
A selector saw the brief and draft alone. Each preference reader saw
one case from each source group. Two readers ranked the distinct anonymous
passages in opposite orders before seeing the facts. They then checked
each required detail and cited unsupported additions. A separate judge
handled disputed passage verdicts. Equal passages shared a label.
In the core study, 12 of 309 distinct passages needed adjudication.
No passage in the review pilot or the 37 distinct long passages needed
it. In all, 18 preference readers submitted 192 rankings with matching
source checks. Reader preferences remained locked.

A **usable** passage meets every hard requirement and passes independent
source review. A **joint success** also needs both readers to prefer
the text to D. Unchanged texts earn no improvement credit.
An absent passage loses to a completed one. When both methods fail, the main
comparison omits the unavailable votes and a conservative analysis counts
them as losses. Net preference averages wins (+1), ties (0) and losses
(−1) within assignments, seeds within model and models within source.
The 95% intervals resample whole sources 10,000 times with seed 681.

These are development judgments from one model family. We have no
independent human confirmation, author acceptance or measured human
review time. No verified local 3–8B model was available. Neither size
nor the number of repeated seeds substitutes for new sources and readers.

### Model cost in the core study

| Method | Calls | Input tokens | Output tokens | Median seconds | 90th percentile | Model seconds per usable result |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| D | 72 | 17,088 | 11,514 | 4.7 | 9.1 | 16.3 |
| P | 72 | 32,867 | 10,889 | 10.1 | 18.9 | 40.4 |
| G | 38 | 18,600 | 5,828 | 11.6 | 18.6 | 25.4 |
| W | 38 | 22,770 | 7,954 | 16.4 | 23.4 | 25.1 |
| L | 38 | 22,846 | 2,392 | 5.2 | 9.4 | 19.2 |
| T | 72 | 35,279 | 13,884 | 14.6 | 23.6 | 39.8 |
| F | 72 | 35,315 | 10,784 | 10.6 | 18.4 | 35.5 |

The first five numeric columns cover only the indicated stage.
G reused 38 calls from P. M needed no edit call. The final column
includes drafting, skipped cases and failed attempts. L used much
less generation time than P. It required someone to find the claim
and yielded far fewer joint successes.

## Verification

We independently reconstructed all 32 accepted sentence edits from
the draft bytes and the replacement in each reply. No bytes changed
outside the selected sentence. Skips made no targeted requests.
No completed passage failed the declared literal checks.

All 76 new tests passed with 96.89% coverage of the outcomes package.
The full suite passed on Python 3.12 and 3.13 (5,004 tests each).
On Python 3.11, 5,003 passed and one version-specific test was skipped.
Strict typing, Ruff, the repository checks, production rule scoring and
regression tests passed. The public wheel, both production scoring
reports and all three phase 4 study scores matched their earlier
versions byte for byte.

The startup check failed under concurrent inference at 159.8 ms.
Repeating the merge and performance checks after both models stopped
gave 58.5 ms, below the 100 ms limit. Phase 4 took 57.7 ms at idle.
Peak memory stayed at 25.7 MB for 10,000 files. All 15 matched workload
hashes agreed. Median times ranged from 1.8% faster to 10.8% slower.
The warm directory scan on 71 reviewed files took 301 ms versus 297 ms.

The published reports contain counts, estimates and digests. Replaying
the exact votes requires the private study directories, including
receipts, selections, locked ratings and rulings. We rebuilt each score
and compared the resulting files byte for byte.
