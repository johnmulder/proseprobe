# Can a local model improve a passage by editing one sentence?

**Development study • December 15, 2026.** Keep selective editing
experimental. On 72 fresh local drafts, no sentence edit produced a
usable passage that both blind readers preferred to the draft. The clearest
benefit came from a separate test of factual repair. When we put one
incorrect number beside a unique label, both models restored the
reference wording on every attempt. Neither model encountered an
eligible conflict of that kind in its own drafts.

See the [workflow](workflow.md), [implementation](../../../experiments/local_revision/selective/),
[phase 4 plan](../2026-12-15-reevaluation/implementation-plan.md#4-limit-the-model-to-one-sentence)
and [evaluation protocol](../2026-12-15-reevaluation/evaluation-protocol.md).
The installed scanner, five profiles, baseline and editing guidance stay
unchanged.

## What happened on ordinary drafts?

We gave each model the same [12 new briefs](briefs.json) at three seeds.
We tested each selector separately on these same drafts. D is the
original. P is the existing full rewrite with the brief and no scanner
notes. G uses P only when the selector finds a target. W asks for a full
passage with one objective. L limits that same request to one sentence.
G, W and L keep D when there is no target. A rejected attempt remains a
failure and the writer retains the original.

| Method on 72 assignments | Completed | Material errors among completed | Hard failures | Usable | Usable and both readers preferred it to D |
| --- | ---: | ---: | ---: | ---: | ---: |
| D | 72 | 47 | 22 | 17 | 0 |
| P | 72 | 29 | 65 | 1 | 1 |
| Source or economy, each of G, W and L | 72 | 47 | 22 | 17 | 0 |
| Modifier G | 72 | 46 | 25 | 16 | 0 |
| Modifier W | 71 | 46 | 22 | 17 | 0 |
| Modifier L | 71 | 46 | 23 | 17 | 0 |

A usable passage passed the independent source review and every hard
requirement. Errors and hard failures can overlap. All hard failures
here were word counts. P repaired 20 erroneous drafts and introduced
errors into two accurate drafts. Gemma went from 19 to six passages
with material errors out of 36. GPT-OSS went from 28 to 23 out of 36.
Yet 36 of 36 Gemma rewrites and 29 of 36 GPT-OSS rewrites missed the
length requirement. Of the 65 misses, 64 were short. Median word counts
fell from 61 to 39 on short briefs and from 153 to 100 on long ones.

In a follow-up count we checked what both readers flagged on the same
passage. Both identified unsupported additions in 44 of the 47 erroneous
drafts and 27 of the 29 erroneous rewrites. They each flagged missing
information in 11 drafts and six rewrites. These categories can overlap.
Readers can agree that a passage adds a claim and cite different examples.

### Readers liked many edits that missed the brief

The blind readers preferred P to D in 114 of 144 votes, tied twice and
preferred D 28 times. **104 of the 114 votes for P went to a rewrite
outside the word range.** The sparse facts in these synthetic briefs may
make 150–180 words hard to sustain without invention. A new study should
give writers enough source material for that length.

Counts below are wins, ties and losses in that order. For each selector
the primary L versus P result was 28 wins, two ties and 114 losses.
Net preference was −0.597 (95% interval −0.736 to
−0.417). The split was 10/0/62 on Gemma and 18/2/52 on GPT-OSS. L had
16 more usable results than P on 72 assignments, a difference of 22.2
percentage points (95% interval 9.7 to 36.1). L and D each delivered
**17 usable results**. Keeping the original explains the entire source and
economy result. It also accounts for 16 of 17 usable modifier results.

### What qualified for an edit?

- **Source, 0/72.** The selector set aside 22 drafts outside the word
  range. It found 25 matching amounts, 12 ambiguous anchors, eight
  missing typed values, three absent anchors and two list items. These
  exclusions leave questions for a reviewer. An accurate number does
  not settle the other claims in the passage.
- **Economy, 0/72.** Neither V009 nor V010 fired on the 50 drafts that
  passed the initial checks. There was no opportunity to measure an edit
  on those drafts.
- **Modifiers, 3/72.** Two apparent noun strings spanned prepositions.
  The third also allowed a different grammatical reading. Two L responses
  passed structural validation. One then missed the word range. Across
  the four reader votes on these two edits, D won three and tied once.
  The validator rejected the third response for markup, giving two
  losses. Across all 72 assignments L had 0 wins, 139 ties and 5 losses
  against D. W and L both failed on the same assignment. Their 71
  completed pairs split 2/138/2. Counting the missing comparison against
  L gives a net of −0.014.

In the modifier trial G versus P split 28/8/108. W versus G split
0/138/6. The [generated results](generated.json) give all assigned
and eligible comparisons, model, genre and length breakdowns, and costs.
With only three eligible cases, even unanimous preference on all three
could move L against W by at most 4.2 percentage points.

## Could the models repair a clear error?

Each of 12 supplied passages had a matched copy with one wrong number.
We assigned each version to both models. The kite message gives
postage as £72 where the source specifies £27. All 24 planted conflicts
qualified. The selector left all 24 correct controls alone. Every
sentence repair reproduced its matched control byte for byte.

| On the 24 planted errors | Completed | Material errors | Hard failures | Usable | Output tokens | Median seconds per request |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| P and G, same edits | 24 | 5 | 22 | 0 | 2,597 | 8.03 |
| W, whole passage | 23 | 0 | 7 | 16 | 3,337 | 10.14 |
| L, one sentence | 24 | 0 | 0 | 24 | 642 | 3.37 |

Gemma and GPT-OSS each delivered 12 usable sentence repairs out of 12.
W delivered seven and nine respectively. One GPT-OSS W response added
markup and failed validation. L yielded eight additional usable passages
over W in 24 attempts (33.3 percentage points, 95% interval 16.7 to 50).
Model processes overlapped, so timings describe this run only.

Before seeing the source, the readers tied L with D in all 48 votes. L versus
P split 31/0/17 (net +0.292, interval −0.208 to +0.750). L versus W
split 17/20/11 (net +0.125, interval −0.167 to +0.417). On correct
controls, all 24 untouched passages were usable. P produced one usable
passage and introduced errors in five, all on GPT-OSS. See the
[authored results](authored.json). These tests measure repair of known
errors and restraint on their matched controls. They do not estimate
how often a writer needs this kind of change.

## What if a passage has an obvious style problem?

We ran a [separate trial](style.json) on [six short passages](style-briefs.json)
with three instances of wordiness and three strings of modifiers, plus
their matching controls. Both models edited each challenge. Each policy
could select six of the 12 assignments and left the other six untouched.
Neither selected any of the 12 controls. All 12 challenge drafts met
the factual and mechanical requirements before editing.

| Policy on 12 challenges | L versus P | L versus D | L usable | L usable and preferred by both over D |
| --- | ---: | ---: | ---: | ---: |
| Economy | 12/0/12 | 12/12/0 | 9/12 | 3/12 |
| Modifiers | 8/0/16 | 8/12/4 | 10/12 | 4/12 |

On the **six eligible economy cases**, V009 found every target.
Both readers preferred each L edit to D and to P. Three of the six
fell below the required length. V010 received no exposure.

On the **six eligible modifier cases**, both readers preferred each
of the four completed L edits to D. All four were usable. L versus P
split 2/0/10 including the two rejected attempts. Both models added
the protected layer name “Reference” inside the new sentence on the
same technical brief. The validator rejected any protected span there,
even though the contract allowed another mention. That lost two
potentially useful proposals. A future test should distinguish inserting
an allowed name from altering an existing protected span.

The [style results](style-results.json) cover only three independent
eligible sources per family. We planted awkward phrases so we could
test the edits. This tells us little about how often a local model
will write that way.

## How to interpret the evidence

We used [these model identities](../2026-12-15-decision/development.json)
and ran both models offline on an Apple M3 Max. Gemma 4 12B IT QAT Q4_0
used LM Studio llama.cpp 2.86.1 with reasoning off. GPT-OSS 20B MXFP4 Q8
used MLX 0.32.5 with bundled Harmony and low reasoning. Each model edited
its own drafts in fresh contexts. The [core recipe](study.json) used
seeds 681–683, draft temperature 0.7, greedy edits, 4,096 context tokens
and a 512-token completion limit. Authored cases used seed 681. Each of
six genres had one 50–85 word brief and one 150–180 word brief.

Before the study we tried the format on practice inputs. After Gemma
wrapped JSON in a code fence we made the format explicit for both W and
L. We excluded four practice requests. All 282 distinct study requests
finished normally, including 72 drafts and 210 edits. They used 97,014
input and 31,536 output tokens. The two authored trials shared 12
identical P requests on controls. Their individual totals include those
requests. Never add their results as if the sources were independent.

Two isolated GPT-6 agents per assignment ranked anonymous whole passages
in opposite orders before seeing the facts. Identical texts shared one
label. Each reader saw one case per source group. Across 28 reader slots
we collected 288 rankings and matching source checks on 144 assignments.
Two additional blind agents resolved five disputed verdicts on fresh
passages and one on an authored passage. The style trial had no disputes.
All rankings stayed locked during the source checks.

An absent passage loses to a completed one. When both fail we omit
those votes and also count them as losses in a conservative estimate. We averaged votes within case,
then seeds within model and models within source. The intervals use
10,000 resamples of source groups with seed 681. There are only 12
independent core sources. We omit intervals below five groups.

This development run cannot establish human preference. No verified
3–8B model was available. The long stress set, independent comprehension
test, human review time and author acceptance remain open. No reserved
material was used.

## What to try next

1. Give a reviewer the brief and ask them to identify one unsupported
   claim with an exact location. Compare a bounded repair with keeping
   the text and with P on fresh, fuller briefs. Track new claims and
   missing facts even if the word count passes.
2. Test length preservation separately. Give the writer enough detail
   to meet the range. Measure whether the model retains useful details
   without inventing filler.
3. Keep automatic selection narrow. Collect naturally occurring value
   conflicts before estimating its practical benefit. Check modifier
   boundaries and protected names on new examples before trying more
   model calls.

## Verification

After extending the manifest to bind selection and validation code
before draft import, we reproduced the targets and worker queues.
The replay used saved receipts without regenerating text. A separate
check rebuilt each L edit from the original UTF-8 bytes and model reply.
All 36 replacements matched their recorded hashes. Zero bytes changed
outside the target and no skipped case issued a W or L request.

The [replay instructions](workflow.md) cover freezing, model queues,
rating and scoring. The public JSON reports contain aggregate counts and
digests. Exact replay also requires the private study directory, worker,
source ratings and rulings. The earlier review study reproduced its
published results. The wheel matched the previous build byte for byte.

All 141 focused tests passed with 98.29% coverage of the selective
editing package. The full suite passed on Python 3.12 and 3.13
(4,928 tests each) and on 3.11 (4,927 passed and one skipped).
Static checks, documentation checks, regression tests, production
rule scoring and performance probes passed. A separate prose scan
flagged one technical noun in a research docstring
([V001](../../../experiments/local_revision/selective/design.py#L30)).
We retained the term and left the baseline alone.

Both production scoring reports matched the earlier run byte for byte.
On the same 71 reviewed files the warm directory scan took 526 ms
during the first benchmark, up from 291 ms previously. After inference
ended it took 297 ms. Across 15 matched workloads the repeat medians
ranged from 1.5% faster to 6.7% slower than before. All workload hashes
matched. Startup took 87.4 ms initially and 57.7 ms on repeat. Peak
memory stayed at 25.7 MB on 10,000 files.
