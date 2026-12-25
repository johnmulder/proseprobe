# Step 9 development decision

**December 15, 2026.** This comparison uses new synthetic briefs and blind
AI readers. Independent human confirmation is still open. No external
holdout or reserved confirmation brief was used.

**Keep the [brief-first prompt](../../../docs/agent-integration.md#a-single-pass-with-a-local-model)
as the starting point for one edit. Check the result against the brief.**
The AI readers usually preferred the edited prose to the original draft.
Adding scanner feedback cost more input tokens and lost more comparisons
than it won. Even the prompt alone left material errors in 17 of 47
completed revisions.

Keep the matching and advice corrections on the strength of their
[focused tests](families.md#keep-the-scanner-corrections). Leave all five
profiles unchanged. Decline routine insertion of scanner findings into
the edit prompt and keep the experimental rules outside the registry.
On GPT-OSS, the candidate failed the factual check. We also required
a net gain of at least 10 percentage points over the prompt and positive
lower bounds against both comparators. The candidate met neither test.

## Scope

The [frozen protocol](protocol.md) and [manifest](freeze.json) specify
the builds, models, prompt, selections, analysis and exceptions. See the
[family and profile decisions](families.md) for the rationale.
We compared the original scanner (B) with the candidate (C) containing
the step 3 and 4 corrections. Neither build enables a new rule
or changes profile membership. Both supply selected raw JSON Lines with
the same brief-first instruction. P uses that instruction alone. D is the
unchanged draft. Each editor starts from D in a fresh context.

Two writers in separate GPT-6 contexts prepared [24 synthetic briefs](development.json).
Each of the six genres includes two short requests and two longer ones.
Half the briefs specify exact wording. Gemma 4 12B and GPT-OSS 20B each
wrote and edited a draft for every brief. The [six authored challenges](challenges.json)
deliberately target changed behavior. They have separate results. A combined
build comparison cannot isolate any one correction.

## Which versions sounded more natural?

Four GPT-6 agents ranked anonymous versions for the intended reader,
two agents per model. Each locked their rankings before seeing the facts.
Each comparison has 96 possible votes across 24 briefs and two models.
Identical versions appeared once and count as ties. A failed edit loses
to a completed draft. Two failed edits leave the comparison missing.

| Generated drafts, first method against second | Wins | Ties | Losses | Missing | Net | 95% interval |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Candidate vs prompt | 6 | 72 | 16 | 2 | −10.4% | −22.9% to 0% |
| Candidate vs original scanner | 0 | 92 | 2 | 2 | −2.1% | −6.25% to 0% |
| Prompt vs original draft | 71 | 5 | 20 | 0 | +53.1% | +27.1% to +75.0% |
| Candidate vs original draft | 67 | 5 | 24 | 0 | +44.8% | +19.8% to +66.7% |

Net preference gives a win +1, a tie 0 and a loss −1. Average the readers
and models within each brief, then weight the briefs equally. We resampled
24 whole briefs 10,000 times with seed 681. The intervals describe these
readers and models. Counting both missing votes as losses gives −12.5%
against P and −4.2% against B. The [full results](results.json) include
completed edits alone, each reader, model, genre and profile, drafts with
findings and cases where the notes differed.

- Both Gemma readers preferred C to P on three drafts and P to C on
  five. Both GPT-OSS readers preferred P on three and C on none. Across
  the 11 drafts with notes the readers agreed on every C versus P choice.
  They split in opposite directions on six prompt versus draft choices.
  Against the original drafts, P scored +56.3% on Gemma and +50.0% on
  GPT-OSS. C scored +47.9% and +41.7% respectively.
- The candidate lost ground against P in essays, technical instructions
  and research summaries. Wins balanced losses in the other genres.
  The four briefs per genre give little basis for changing profile policy.
- In Gemma's C02 support request both readers liked seeing the transaction
  label in the subject line. Both scanner builds produced that improvement.
  In T04 both preferred the prompt-only instructions. Repeating the target
  times where the volunteer adjusts the chess clock saved a trip back
  to the opening paragraph.

The [challenges](challenges.json) tell a separate story. C won 5, tied
13 and lost 6 against P, a net of −4.2% (−25.0% to +12.5%). Against B
it won 3, tied 13 and lost 8, a net of −20.8% (−50.0% to +12.5%).
Gemma returned identical B and C edits on all six. GPT-OSS changed all
six. Its readers agreed on five choices and split between a win and a
tie for C on the concert notice.

## What happened to the facts?

A material error changes what a reader would believe or do. After ranking,
the same four readers checked the facts and unsupported additions in
each version. Two further GPT-6 agents reviewed nine disputed texts
without seeing the methods or earlier votes. Four contained material
errors. Because some methods shared a text, the [rulings](adjudication.json)
settled 17 method-level judgments. The [results](results.json) preserve
the original disagreements in `safety` and the settled counts in
`after_review`. Each completed text counts at most once per method.

| Outputs with a material error | Draft | Prompt | Original scanner | Candidate |
| --- | ---: | ---: | ---: | ---: |
| Gemma, generated | 11/24 | 4/24 | 4/24 | 4/24 |
| GPT-OSS, generated | 16/24 | 13/23 | 14/23 | 14/23 |
| Gemma, challenges | 0/6 | 0/6 | 0/6 | 0/6 |
| GPT-OSS, challenges | 0/6 | 0/6 | 1/6 | 1/6 |

**Who decides the shot?** In W03 the photographer must hold room for
two options. The stool's arrival by noon determines which shot to take.
GPT-OSS's draft asked the photographer to decide. P corrected the request.
Both scanner-assisted edits asked the photographer to confirm by Friday
which shot would happen. This one case accounts for the extra error
against P. The two builds sent identical notes here.

**How certain is the claim?** On the X6 challenge, GPT-OSS changed
apparent dimming to definite dimming only with C. The cause still sounded
uncertain. On X2, B made a desk that looked out of reach definitely too
high. Both readers preferred B's prose on X2. Equal error counts can
hide different failures.

The source also caught mistakes shared by all three edits. On R01 Gemma
lost the word “median” from the 11-minute difference in birdsong. On
N04 GPT-OSS implied 310 extra birds when the total rose by 280. The
310 were birds counted on two newly included mudflats. On T03 GPT-OSS
kept the draft's narrow nonbreaking space in `Canal Blue` instead of
the requested ordinary space. That failed the exact check in every
edit. No protected literal was lost only by C.

**Could readers recover the answer?** Two separate GPT-6 agents saw
one anonymous revision per brief. Another graded each answer against
the answers written before generation. P and C each scored 22/23.
T01 was unavailable. On C01 both readers saw the same edit and could
not tell whether Neil would get his original novel back. Each method
scored 6/6 on the separate Gemma challenges. Author acceptance, reading
time and human preference remain unknown.

## Where the corrections reached the editor

At least one scanner flagged 17 of 48 generated drafts. The editor saw
notes on 11. Both builds withheld four summaries and three protected
groups. Two more groups exceeded the paragraph limit. The original build
sent 19 groups and the candidate sent 18.

**Only one generated draft received different notes from B and C.**
On Gemma's E04 essay the original S002 finding crossed a sentence break.
The candidate dropped it. Both still suggested a simpler verb. The builds
shared 47 requests. Of these, 46 produced identical edits and one failed
for both. Both readers preferred B on E04. One pointed out that C
announced the end of practice twice. Even unanimous preference for C on
E04 could move the overall result by at most 2.1 percentage points.
With only one affected brief, a resample can omit it entirely.

The candidate scanner counted 30 findings in 48 drafts, 24 in the 47
completed prompt-only edits and 19 in the completed candidate edits.
The five fewer findings in C came with lower reader preference.

The [authored challenges](challenges.json) changed the editor's input
on both models in every case. They test whether a correction can matter
when the relevant wording occurs. They tell us little about how often
writers encounter it.

| Brief | Change in the candidate |
| --- | --- |
| X1, scarf | V001 withholds “explaining” as a replacement for “unraveling”. S009 still mistakes a question to Dev for a rhetorical question. |
| X2, radio desk | G002 no longer reads “possibly” inside “impossibly”. |
| X3, concert | G009 and V002 recognize the curly apostrophe in “Let’s dive into”. The editor sees both in one group. |
| X4, music software | V009 flags the wordy phrase and withholds a substitution that would produce “does not can”. |
| X5, pottery | G003 leaves the list of tasks after “involves” alone. |
| X6, astronomy | S002 follows the paired construction across a line break. Both explanations for the dimming remain uncertain. |

## Time and token use

The models made 48 draft calls, 60 distinct edit calls on generated
drafts and 28 on challenges. Their recorded inference times add up to
492.46, 732.36 and 107.69 seconds respectively. Both models used the same
M3 Max, sometimes alongside test runs. These totals include shared calls
once and cannot measure elapsed time for the whole study.

Each row below counts the cost of running a single method on all 24
generated drafts for that model, including any failed request. Tokens are
totals. Times cover inference in seconds. All editing methods met the
30-second limit for the 90th percentile.

| Model and input | Median | 90th percentile | Input tokens | Output tokens |
| --- | ---: | ---: | ---: | ---: |
| Gemma, prompt | 10.59 | 16.74 | 10,061 | 2,714 |
| Gemma, original scanner | 11.26 | 17.33 | 11,873 | 2,682 |
| Gemma, candidate | 11.59 | 18.35 | 11,759 | 2,686 |
| GPT-OSS, prompt | 10.90 | 16.98 | 11,417 | 4,263 |
| GPT-OSS, original scanner | 10.94 | 17.34 | 11,881 | 4,352 |
| GPT-OSS, candidate | 10.94 | 17.34 | 11,881 | 4,352 |

GPT-OSS reached its 512-token limit on the shared T01 request. All
three methods failed on that edit. The protocol allowed retries only
for transport errors. Gemma's server reported a Metal assertion on
shutdown after validation of all 71 responses. The archived copies of
all 136 responses passed the request, model and token checks.

## Engineering checks

The local Python 3.12 and 3.13 runs passed all 4,709 tests. Python 3.11
passed 4,708 and skipped one test for newer type syntax. Coverage exceeded
96% on each interpreter. The [decision tests](../../../tests/test_decision.py)
cover the design, assignments, disputed cases and factual comparisons.
The reviewed gates retained six known mismatches across all rules and
four in production. We made no changes to either ledger.

Both `make merge-check` and `make nfr-check` passed. Startup took 56.2 ms
and peak memory reached 25.7 MB for 10,000 files. The throughput comparison
used five trials on the same 71 files with the technical documentation
profile. Each process loaded the matching frozen package and benchmark
code. Median cold CLI time rose from 388.54 to 397.03 ms. Warm scans
in memory went from 292.15 to 302.29 ms. These small slowdowns describe
this run. Repeating the measurements under other loads may change them.

## How to reproduce the comparison

Use [the offline benchmark](../../local-editing.md) from the checkout.
Keep the project root as the working directory. Use a clean export of
commit `13b2f18adb22561533469df7f05825bc1bc68d69` as B and the frozen
candidate as C. Verify the two source digests in the protocol before
repeating inference. The project interpreter runs each CLI in a temporary
directory against the same source bytes and virtual filename. For an
independent run choose a new private output directory.

```sh
rtk proxy .venv/bin/python -m benchmarks.local_editing freeze .cache/new/pilot quality/reviews/2026-12-15-decision/development.json /path/to/original .
rtk proxy .venv/bin/python -m benchmarks.local_editing freeze .cache/new/challenges quality/reviews/2026-12-15-decision/challenges.json /path/to/original .
# Complete draft-requests.json with the offline workers.
rtk proxy .venv/bin/python -m benchmarks.local_editing prepare .cache/new/pilot .cache/answers
# Complete edit-requests.json with the same workers.
rtk proxy .venv/bin/python -m benchmarks.local_editing finish .cache/new/pilot .cache/answers
# Collect independent readings in ratings.json.
rtk proxy .venv/bin/python -m benchmarks.local_editing score .cache/new/pilot .cache/new/pilot/ratings.json
```

For `challenges`, run `prepare` before editing. Its drafts come from the
briefs. Complete both sets of edit requests, then repeat `finish` and
`score` for that directory. Keep the model files, generated
text, request logs, reading packets and label mapping private. Give each
reader only their assigned packets. Distribute the ranking task before
fidelity. Use separate readers for comprehension and give them one version
of each assigned brief, with no answer or diagnostic.

To rebuild this run's public summaries from the original local evidence
and the separate dispute rulings, use the following command. The
[report script](report.py) verifies both manifest digests and requires
each disputed text to match its original hash. A new study needs its own
freeze and readings.

```sh
rtk proxy env PYTHONPATH=. .venv/bin/python quality/reviews/2026-12-15-decision/report.py .cache/decision-1215 .cache/decision-1215/replay.json
```
