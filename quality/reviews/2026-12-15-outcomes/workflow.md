# Replaying the phase 5 experiments

Run the [research package](../../../experiments/local_revision/outcomes/)
from the checkout. The installed scanner has no model dependency. Follow
the [paired protocol](../2026-12-15-reevaluation/evaluation-protocol.md)
and the [offline worker contract](../../local-editing.md#run-an-offline-worker).
The first study uses [these 12 briefs](briefs.json). The separate
[stress study](stress.json) uses six longer briefs and a larger completion
allowance. Both use the [same model identities](../2026-12-15-decision/development.json).
Each question and reference answer predates the drafts.

Use a fresh private directory per study. The examples use the ignored
`.cache` directory. Treat worker replies, generated texts, draft scans,
maps, excerpts, decisions and individual ratings as private. Back them
up before cleaning the workspace. Share only the source recipes, summary
counts and digests. A digest can detect drift. It cannot authenticate a
worker or establish that a reader respected the blind assignment.

## Freeze and select

Verify model, tokenizer, template, runtime and worker identities locally.
Use the worker whose hash matches the recipe. For another worker or set
of briefs, give the study a new name and freeze the new inputs. The
example uses the private worker from this run. Fresh inference can vary
even with fixed seeds.

```sh
rtk proxy .venv/bin/python -m experiments.local_revision.outcomes freeze quality/reviews/2026-12-15-outcomes/core-study.json .cache/example/core --worker .cache/outcomes-1215/infer.py
rtk proxy .venv/bin/python -m experiments.local_revision.outcomes select .cache/example/core .cache/example/answers
rtk proxy .venv/bin/python -m experiments.local_revision.outcomes prepare .cache/example/core .cache/example/core/choices
rtk proxy .venv/bin/python -m experiments.local_revision.outcomes finish .cache/example/core .cache/example/answers
rtk proxy .venv/bin/python -m experiments.local_revision.outcomes score .cache/example/core
```

1. After `freeze`, run the offline worker on `draft-requests.json`.
   For the longer tasks use [stress-study.json](stress-study.json) in a
   different directory. Keep the two populations separate.
2. Run `select` with the directory of worker replies. Each reviewer
   gets one `select-sNN.json` file and sees a source group once.
   They see the brief, D and a list of eligible sentence IDs. They see
   no rewrite, hidden annotations or expected answers.
3. Ask each reviewer to locate one unsupported assertion that changes
   what someone believes or does. Prefer the most consequential one.
   Do not select harmless transitions, missing information or style
   preferences. A word-count miss stays visible in scoring. It does
   not by itself prevent an independently motivated factual repair.
4. Save `choices/sNN.json` with the copied `assignment` digest and
   a `cases` mapping from each supplied label to one decision. A repair
   needs the exact sentence ID and a unique verbatim excerpt. Keep the
   reviewer's rationale private. The alternatives are `keep` and
   `review`, each with a reason and no sentence ID or quote.

```json
{
  "action": "repair",
  "sentence_id": "copy the assigned ID",
  "quote": "we guarantee delivery tomorrow",
  "reason": "The source gives no delivery date."
}
```

5. Run `prepare` to lock the choices, select modifiers independently
   and write `edit-requests.json`. The worker processes the shuffled
   requests in order within each model. The preselected review and
   comprehension subset forms the first block. Never give the model a
   file path, an option to choose the target, or the full list of findings.
6. Run `finish` to validate responses and rebuild every candidate. A
   partial import returns the outstanding queue. Resume only the missing
   requests with the same inputs. Retain every attempt and allow at most
   one retry for a transport failure. A failed proposal stays absent in
   scoring. The original remains available to its author.
7. Use `score` alone for operational counts and cost. The scorer
   reconstructs the texts, repeats checks and verifies stored scan
   identities. With the sealed evidence you can replay without inference.

The [target validator](../../../experiments/local_revision/outcomes/targets.py)
keeps the previous UTF-8 and sentence boundary checks. Original protected
spans remain immutable. A new sentence can repeat an allowed name already
present elsewhere when the declared counts permit the extra mention.
A conservative modifier filter skips additional prepositions and words
ending in `ing`. That choice can also exclude a genuine noun.

## Compare complete passages

| Method | Action |
| --- | --- |
| D | Keep the first draft. |
| P | Use the common brief-first rewrite with no notes. |
| G | Use P for a selected claim and D otherwise. This costs no additional call in the paired study. |
| W | Show the selected claim and ask for the whole passage. |
| L | Show the same claim and ask for one replacement sentence. |
| T | Add just the length instruction to P. |
| F | Add just the source-fidelity instruction to P. |
| M | Ask about one eligible modifier phrase and request one sentence. |

W, L and M allow a deliberate keep. Without a target each retains D.
A review referral from the selector means no patch. These assignments
still receive a source check. The stress trial uses D, P, G, W and L.
Read L against P first. L against W isolates the scope of the edit.
W against G includes the objective and response format together. G
against P measures skipping edits. L against D tests the value of editing
at all. T, F and M are separate development comparisons.

```sh
rtk proxy .venv/bin/python -m experiments.local_revision.outcomes review .cache/example/core
rtk proxy .venv/bin/python -m experiments.local_revision.outcomes review .cache/example/core --rankings .cache/example/core/rankings-in
rtk proxy .venv/bin/python -m experiments.local_revision.outcomes read .cache/example/core
rtk proxy .venv/bin/python -m experiments.local_revision.outcomes read .cache/example/core --answers .cache/example/core/answers-in
rtk proxy .venv/bin/python -m experiments.local_revision.outcomes score .cache/example/core --ratings .cache/example/core/ratings-in
rtk proxy .venv/bin/python -m experiments.local_revision.outcomes score .cache/example/core --ratings .cache/example/core/ratings-in --rulings .cache/example/core/rulings.json --answers .cache/example/core/answers-in --grades .cache/example/core/grades.json
```

Use new readers for each role. Keep an exposure ledger by reader and
source group. Each `rank-rNN.json` goes to one reader. Two readers see
the same distinct passages in opposite orders. Follow the [earlier
rating formats](../2026-12-15-revision/workflow.md#collect-decisions-and-judgments).
Lock both rankings before giving each reader their `facts-rNN.json`.
Use the same alias for their files in `rankings-in` and `ratings-in`.
Check every source fact and record unsupported assertions even when a
passage fails its word count. Fresh judges resolve disputed passage
verdicts from `disputes.json`. Split repeated sources among different
judges. Omit `--rulings` if there are no disputes. After locking rulings,
include them on every replay.

For comprehension, different readers get `read-a.json` and `read-b.json`.
Give each reader only their own file. Capture a short answer based only
on the passage. Use “not stated” for absent information and JSON `null`
for a missing response. Return the assignment digest and a `cases`
mapping of label to answer in `answers-in/a.json` and `answers-in/b.json`.
Give an independent grader only `grader.json`. The grader returns the
same envelope in `grades.json` with a boolean for each answer, allowing
correct paraphrases. Identical and incomplete pairs remain visible.


## Evaluate the reviewer separately

Use the [three-editor workflow](../2026-12-15-revision/workflow.md)
on the 12 assignments specified in `core-study.json`. These commands
reuse the same D and P worker receipts. No extra inference is needed.

```sh
rtk proxy .venv/bin/python -m experiments.local_revision.outcomes.pilot .cache/example/core .cache/example/pilot-input .cache/example/review --worker .cache/outcomes-1215/infer.py
rtk proxy .venv/bin/python -m experiments.local_revision import .cache/example/review .cache/example/answers
rtk proxy .venv/bin/python -m experiments.local_revision compare .cache/example/review
rtk proxy .venv/bin/python -m experiments.local_revision review .cache/example/review
rtk proxy .venv/bin/python -m experiments.local_revision review .cache/example/review --decisions .cache/example/review/decisions-in
rtk proxy .venv/bin/python -m experiments.local_revision review .cache/example/review --rankings .cache/example/review/rankings-in
rtk proxy .venv/bin/python -m experiments.local_revision.outcomes review-score .cache/example/review .cache/example/review/ratings-in
```

Use separate editors for the three slots. A sees a plain comparison,
F also sees the source checklist and S sees the profile scan on P.
F here names the **review aid**. In the generation experiment F names
the **prompt instruction**. The two comparisons use separate readers
and measures. Add `--rulings` to the last command after adjudication
and record any unresolved questions. A referral gives no deliverable.

Two small follow-ups use the same ordinary decisions. Give two more
editors `e1` and `e2` one extra question each per case. K asks which
term or step assumes reader knowledge. R asks how paragraphs or
sentences connect. Each editor sees each brief once. Neither sees
ordinary decisions or other reviewers' comments.

```sh
rtk proxy .venv/bin/python -m experiments.local_revision.outcomes.questions prepare .cache/example/core .cache/example/review .cache/example/questions
rtk proxy .venv/bin/python -m experiments.local_revision.outcomes.questions read .cache/example/core .cache/example/review .cache/example/questions
rtk proxy .venv/bin/python -m experiments.local_revision.outcomes.questions grade .cache/example/core .cache/example/review .cache/example/questions
rtk proxy .venv/bin/python -m experiments.local_revision.outcomes.questions score .cache/example/core .cache/example/review .cache/example/questions
```

Use the ordinary decision schema for `questions/decisions-in/e1.json`
and `e2.json`. In each of `questions/K` and `questions/R` use a new
pair of readers and one grader. Here every nonmissing response in
`answers-in` takes the form `{"answer":"the answer","ease":1}`.
Use 1 for easy, 2 for a reread and 3 for uncertain. A grader sees
only the answers, questions and reference answers. No reviewer or
reader in this study supplies a human time estimate.

For parallel work, `pilot.preview` can release the same private review
packets once all selected P receipts are locked. The full import
rechecks their bytes. The comprehension stage likewise binds only
the selected L and P texts and the frozen study. Repeat each score
with the complete run to verify that the inputs match.

## Read each report

The main score separates all assignments, eligible cases and model,
genre and length splits. `usable` requires factual approval and every
hard constraint. `joint` additionally requires two preference wins
against D. An accurate keep earns no improvement credit. A missing
candidate loses to a completed one. Two failures provide no preference
votes. The conservative estimate counts these as losses. The bootstrap
averages readers within each case, then seeds within model and models
within group. It resamples whole groups 10,000 times with seed 681.
Groups below five do not receive intervals.

Fact transitions use the original ordered fact IDs. For unsupported
additions, the scorer compares exact quoted excerpts by digest. An
excerpt cited by only one of two readers stays unresolved. When a third
reader arbitrates the passage their rating supplies the fact and claim
details. Different excerpts can describe the same underlying idea.
Treat those counts as diagnostics and use the independent passage
verdicts for the decision.

`costs.actual` counts distinct model calls. `costs.incremental` gives
the edit calls per method if deployed alone. Add D for a full standalone
cost. Time per usable result includes model time for both stages and
for failed attempts. It excludes human work and the development agents.
