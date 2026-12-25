# Does a source checklist help an editor?

**Development pilot · December 15, 2026.** On 12 saved local model
assignments, ordinary review produced nine usable choices, review with
a source checklist produced eight, and review with scanner findings
produced nine. The common rewrite prompt alone produced three. **A
reviewer often helped. Neither aid established a gain over ordinary
review.** Keep the current scanner, editing prompt and profiles unchanged.

The [workflow](workflow.md) covers phases 1–3 of the
[implementation plan](../2026-12-15-reevaluation/implementation-plan.md).
See the [aggregate results](results.json), [frozen recipe](study.json),
[source requirements](requirements.json) and [experiment code](../../../experiments/local_revision/).
There were no new local model calls. All judgments and one-sentence
repairs in this pilot came from isolated GPT-6 agents. The experiment
does not establish how human editors or a smaller local model would fare.

## What the saved outputs tell us

We first reproduced the [decision report](../2026-12-15-decision/results.json)
and [installed package replay](../2026-12-15-migration/receipt.json)
byte for byte. We checked the original draft and prompt-only response
receipts, preserved case IDs and replayed the shipping profiles. One
GPT-OSS edit ran out of tokens. It remains a failed assignment.
The [original study](../2026-12-15-decision/development.json) used
Gemma 4 12B IT QAT Q4_0 in LM Studio and GPT-OSS 20B MXFP4 Q8 in MLX.
Both used seed 681, draft temperature 0.7, greedy edits, a 4,096-token
context and a 512-token completion limit.

The table uses the **original** factual judgments. A mechanical failure
means a required word range, literal count or paragraph limit failed.
The last column counts passages that met all those constraints and still
had a material error.

| Saved texts | Completed / assigned | Material errors | Mechanical failures | Errors among mechanical passes |
| --- | ---: | ---: | ---: | ---: |
| Drafts, both models | 48 / 48 | 27 | 13 | 18 / 35 |
| Prompt-only edits, both models | 47 / 48 | 17 | 19 | 11 / 28 |
| Gemma edits | 24 / 24 | 4 | 12 | 2 / 12 |
| GPT-OSS edits | 23 / 24 | 13 | 7 | 9 / 16 |
| Short edits | 23 / 24 | 6 | 2 | 6 / 21 |
| Long edits | 24 / 24 | 11 | 17 | 5 / 7 |

Length and exact wording alone would have sent the same 19 edits back.
Only six of the 19 contained a material error. Automatically substituting
D for P on those cases would have restored seven errors and fixed one,
raising the total from 17 to 23. A reviewer needs both texts and the
brief. A clean check cannot certify meaning.

We mapped 108 source facts in 24 briefs and declared 135 values, 12
literal requirements and 14 paragraph constraints. We treated requests for
several or multiple paragraphs as a minimum of two where the brief gave
no specific count. For the new checks, blank lines separate paragraphs
and whitespace separates words, including subject lines. Exact matching
preserves case, spaces, punctuation and Unicode.

In the [12 synthetic challenge pairs](../../../tests/test_revision_fidelity.py),
the four mechanical checks flagged all four errors and none of their
controls. Six of the eight meaning changes had a specific cue, such as a
lost qualifier or an absent value. None of their eight controls had such
a cue. Swapping actors or exchanging two figures preserved the relevant
words. The checker left all 16 semantic examples for review. These
authored examples exercise behavior and do not estimate accuracy in use.

## What reviewers changed

We chose one short and one long brief per genre, six assignments per
model, with one model of each kind in each genre. The selection used
seed 681, shuffled which model took the short brief in each genre, then
sampled one brief per length within genre. We froze the IDs before
assigning editors. These are previously studied development sources.
The selected 12 all had completed edits. They are a small subset of the
48, with no fresh confirmation sample.

Each of three editors saw each source once, with the same brief, facts,
audience, purpose, D, P and plain diff. All gave reasons and were asked
to cite evidence for the source facts. Each received four ordinary
packets (A), four with a D/P source checklist (F) and four with scanner
findings on P (S). We rotated conditions in randomized blocks by model.
Within four of the six genres an editor happened to get the same aid
for both briefs. Only two of the 12 P scans had findings. The comparison
tests the added display, given that ordinary review already asks for a
careful source check.

The editors made 24 one-sentence repairs, kept four drafts, accepted no
full edits unchanged and referred eight cases to the writer. They could
choose either parent for a repair. **Of the 24 repairs, 19 corrected an
erroneous parent, four retained an accurate one and one inherited an
error.** These counts describe choices across three editors on the same
12 sources. They are dependent observations.

Two fresh readers ranked 47 distinct passages in opposite presentation
orders within cases. Both rankings were locked before either reader
received the briefs. They agreed on 46 factual verdicts. A third blind
reader judged the remaining text. We restored identical texts as ties.

The pilot required evidence for every listed fact. Both fresh readers
treated several omissions more strictly than the earlier panel. For the
same 12 drafts, flagged passages rose from five in the original ratings
to ten in this pilot. For P they rose from three to eight. One example
involved reporting the new Tuesday hours while omitting the day the board
approved them. We use the **same fresh panel** for every row below.
The two panels’ totals cannot measure an improvement over time.

| Method | Texts returned | Factual errors / returned | Usable choices / 12 | Usable after first check / 12 | Usable after clarification / 12 |
| --- | ---: | ---: | ---: | ---: | ---: |
| D, original draft | 12 | 10 / 12 | 1 | 1 | — |
| P, full edit | 12 | 8 / 12 | 3 | 3 | — |
| A, ordinary review | 10 | 1 / 10 | 9 | 5 | 9 |
| F, source checklist | 9 | 1 / 9 | 8 | 4 | 8 |
| S, scanner findings | 9 | 0 / 9 | 9 | 4 | 9 |

A usable choice meets the hard constraints and passes independent source
review. Every referral earns zero. The first check additionally requires
the editor to resolve material questions with evidence. For D and P only
the mechanical checks and independent ratings apply. The last column
is a separate follow-up added during development. It cannot change a
passage, original disposition or vote.

For the primary F versus A comparison, F gained no usable sources and
lost one. The difference was −8 percentage points. A paired resample
of 12 sources gave a descriptive 95% interval from −25 to 0 points
for first-check delivery. Both outcomes rest on a single difference.
S gained one usable choice and lost one relative to A before the shared
check. No aid improved the count on Gemma, where each returned six
usable choices out of six. The corresponding counts on GPT-OSS were
three for A, two for F and three for S.

## Did the prose sound more natural?

Readers judged voice, flow, specificity and fit for the intended reader.
The first three counts include a loss for a missing passage against a
completed one. Two missing passages receive no vote. The last column
shows the comparison when both sides returned text.

| Left against right | Wins | Ties | Losses | Both returned, wins / ties / losses |
| --- | ---: | ---: | ---: | ---: |
| P against D | 18 | 0 | 6 | 18 / 0 / 6 |
| F against A | 9 | 3 | 8 | 9 / 3 / 6 |
| S against A | 8 | 6 | 6 | 8 / 6 / 4 |
| A against P | 8 | 0 | 16 | 8 / 0 / 12 |
| F against P | 10 | 0 | 14 | 10 / 0 / 8 |
| S against P | 8 | 0 | 16 | 8 / 0 / 10 |

F’s net preference over A was +5 points across 20 votes. Its descriptive
95% interval ran from −50 to +57 points. For both intervals we sorted
the 12 case IDs, drew 12 whole cases with replacement 10,000 times with
Python’s `random.Random(681).choice` and took sorted values 250 and
9,750. Each case kept both votes. These intervals describe instability
in this pilot and say little about other sources.

Both readers preferred a usable choice to D in five assignments for A,
four for F, four for S and two for P. Applying the first delivery check
reduced those counts to two for A and one each for F and S. Keeping
a usable draft counts as a successful review and earns no improvement
credit. The full edit often sounded better even when it lost a fact.

## Where the workflow needs work

The first check left 15 of 28 returned choices open across five sources.
It held both erroneous choices, along with 13 that passed independent
review. Common triggers included the future tense and the minutes in a
clock time. The editors answered 42 of 43 follow-up questions with source
citations. Fourteen choices then cleared the workflow. One still had an
error. A citation can be genuine and the conclusion wrong.

The follow-up tested a change we made after seeing the open questions.
We compared the reissued editor and reader packets byte for byte and
reused the original choices, rankings and factual judgments. No editor
got a second chance to select or revise text. The aggregate file retains
both the first-check and follow-up counts.

In a ferry notice, two departures changed piers. The draft directed every
other passenger to one pier even though the source said only that other
departures kept their usual locations. One editor kept that draft.
Another repaired the sentence about the two departures and left the
broader claim intact. The latter kept the question open on follow-up.
This is a reason to check which departures a statement covers.

Next, test a narrower question about the scope of a claim and distinguish
a time format from a new quantity. Calibrate which omissions change what
a reader would believe or do before the next trial. Measure review time
and comprehension on fresh briefs with independent people. Keep ordinary
review as the comparison. This pilot had no human reading times, author
acceptance measures or new inference on a 3–8B model. It offers no
evidence for automatically editing, accepting or reverting a passage.

## Verification

The 70 [source](../../../tests/test_revision_fidelity.py),
[decision](../../../tests/test_revision_review.py) and
[workflow tests](../../../tests/test_revision_study.py) passed. The full
suite passed 4,787 tests on Python 3.12 and 3.13. On Python 3.11 it
passed 4,786, with one existing syntax-specific skip. The coverage gate
measured 96.64% for the shipping package on Python 3.13. Ruff and strict
mypy passed on the experiment package. ProseProbe found no issues in
the new documentation, source or tests. The rebuilt wheel matched the
[step 10 build](../2026-12-15-migration/README.md) byte for byte.
