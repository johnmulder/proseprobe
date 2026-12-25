# Evaluating source checks and selective editing on local models

**Proposed protocol · December 15, 2026.** Use with the
[implementation plan](implementation-plan.md). Freeze the settings,
sample, one primary contrast and decision thresholds before opening a
confirmation sample. These are proposed budgets and gates. No new model
runs or human results are reported here.

## 1. Start with known failures

The [previous comparison](../2026-12-15-decision/README.md) tested notes
inside a rewrite prompt. The recommended workflow gives the reviewer
findings after the edit. Test that distinction directly.

Use the [48 existing cases](cases.csv) only to debug the procedure.
Keep their original ratings and raw responses unchanged. Use 12 new
authored challenges and 12 paired controls to test precision separately.
Cover mistaken agency, changed conditions, uncertainty, negation, swapped
numbers, wrong units, lost quotations, omitted instructions, word limits,
technical terms, legitimate repetition and passages worth keeping.

Prepare expected decisions and required source spans before running
detectors. Score correct flags, misses, unnecessary flags and unresolved
cases per check. Record how many protected passages would have been
offered for editing. A mechanical check must pass all of its declared
boundary fixtures. A semantic warning still needs independent review.
Keep every challenge out of the generated-draft estimates.

## 2. Test source review first

**Question.** Does a brief-based checklist help a reviewer return more
usable text than an ordinary review of the same material?

Generate one draft D and one prompt-only edit P per assigned case. Use
the exact [existing instruction](../../../docs/agent-integration.md#a-single-pass-with-a-local-model).
Lock P before scanning it. Give each reviewer the same audience, purpose,
brief, D, P and plain diff. Each sees only one condition for the source.
Keep the time allowance and available actions identical.

| Condition | Extra material | Comparison |
| --- | --- | --- |
| A, ordinary review | None | Common control |
| F, fidelity review | Checklist comparing the brief with both versions, including uncertain and missing details | F against A is primary |
| S, scanner review | Findings on P from the assigned shipping profile, grouped by span with source locations | S against A measures the recommended scanner workflow separately |

Use three different reviewers per case for development. Rotate conditions
randomly in balanced blocks by genre and model so one reviewer does not
always receive the same tool. Give them the same instructions to preserve
meaning and voice. Neither the source answers nor another reviewer's
choice appears in a packet. A reviewer can see which aid they receive.
The people judging the resulting passages must be blind to that assignment.

In the pilot, allow five minutes for each short case and ten for a longer
one. Calibrate the allowance on practice examples and freeze it before
confirmation. Include the time to read the checklist or findings.

Each reviewer locks a choice and the resulting text, or a specific open
question. Record time spent reading, deciding and repairing. Count timeouts,
referrals and reviewer withdrawals. Let independent judges assess the exact
chosen text before a shared final check can block delivery. Keep separate
counts for bad choices caught by that check and errors that survive.
When P fails, all arms get D and the same failure notice. F can inspect D,
S has no P scan. Retain the case and report a completed-P analysis too.

If both aids look useful, test the combination on fresh development
material. Compare the combination against F alone and S alone. A comparison
between F and S cannot isolate either aid's incremental value.

## 3. Test a single proposed change

**Question.** Does limiting a local model to one sentence improve the
whole passage relative to the best current editing prompt?

Freeze one target policy per trial. Determine eligibility from the brief
and D before any model edit or judgment. Run the first trial on localized
source discrepancies. Run the economy and stacked-modifier trials
separately. Keep full scanner logs outside the model request.

| Method | When there is an eligible sentence | When there is none |
| --- | --- | --- |
| D | Original draft | Original draft |
| P | Common full edit, no notes | Same common full edit |
| G | Use P unchanged | Use D unchanged |
| W | Whole passage edit with one target and objective | Use D unchanged |
| L | One sentence edit with the same target and objective | Use D unchanged |

G is a derived comparison. It needs no model call or additional version
in a reading packet. G against P measures the effect of skipping edits.
Compare W with G to assess the targeted instruction and its response
format together. To isolate the instruction in a later trial, match the
format too. Compare L with W to test the one-sentence restriction.
The primary comparison is L against P. Also compare L with D to test
whether editing helps at all. Report every assigned case before showing
eligible cases alone.

Give W and L the same brief, full draft, neighboring context, target,
objective, option to keep, response envelope and token ceiling. Vary only
the permitted scope and whether the response contains a sentence or the
whole passage. Use a fresh context each time. For example, a trial might
show the brief's stated deposit of £36, the uniquely anchored sentence
giving £63 and the question “Does this amount agree with the deposit in
the brief?” Return the entire resulting passage to the judges after
applying a validated sentence patch. No reader sees the marked span.

A model's deliberate keep is a completed unchanged text. A malformed
patch, refusal or truncation is a failure. Never score a failed patch
as a tie by substituting D. Keep the original available to the
writer and log the failure. A grammatically valid but inaccurate edit
is a completed passage with a fidelity problem. Score it as such even
when blocked from delivery. Do not select the best of several attempts.

At each stage count eligible drafts, exclusions by reason, targets shown,
distinct requests, different texts, attempted repairs, successful patches,
unchanged drafts, rejected proposals and referrals. Show which rules actually
reached the editor. If only 5% of equally weighted cases qualify, even a
unanimous advantage on each can add at most five percentage points to
L against W. That limit does not apply to L against P because skipped
drafts can differ from P.

## 4. Generate a realistic sample

- Use correspondence, personal essays, public notices, technical instructions,
  workplace messages and research summaries. Assign profiles before scanning.
  Balance 50–85 word tasks and 150–180 word tasks for comparability.
  Separately test six 300–500 word tasks, one per genre, for continuity,
  context limits and sustained voice. Keep these stress tests outside the
  core estimate. Include original wording, deliberate repetition, correct
  drafts, omissions and real uncertainty. Do not select by warning count.
- Prefer permissioned notes and genuine writing tasks. Record source owner,
  origin, audience, intended voice, hard limits and permitted invention.
  Write one answerable comprehension question and expected answer per brief
  before generating. Group all variants from one event, author or template.
  Check source hashes and close paraphrases across splits. Never use the
  repository's reserved external evaluation material.
- For development choose one verified local 3–8B model and Gemma 4 12B
  as the prior anchor. If no small model is available, use the existing
  Gemma and GPT-OSS pair for engineering and label the small-model question
  open. Test GPT-OSS 20B separately on the known responsibility and factual
  failure patterns if it is outside the main pair. Name the quantization
  and runtime. Model size alone does not establish capability.
- For comparable tasks begin with draft seeds 681, 682 and 683, temperature
  0.7, greedy edits, fresh contexts and no tools. Test the longest prompt
  on nonstudy material first. Start from 4,096 context and 512 completion
  tokens for the core tasks. If necessary set a larger common allowance
  per model and length band before the freeze, especially for the stress
  set. Count reasoning tokens where applicable. Reject silent truncation.
- Use the same local model to draft and edit its own output. Randomize
  edit order. Share a request once only for identical model, configuration,
  prompt and seed digests. Keep a single retry for a transport failure
  only. Save every attempt. Report actual shared computation and the cost
  of each method as a standalone workflow.

### Work budget

| Stage | Assignments | Maximum planned calls before reuse or retries | Reading or review work |
| --- | ---: | ---: | --- |
| Historical replay | 48 saved cases | 0 | Validate stored decisions and counts |
| Authored checks | 24 supplied passages × 2 models × 1 seed | 144 for P, W and L if all qualify | Score detection separately, then review changed texts |
| First development trial | 12 fresh briefs × 2 models × 3 seeds | 288 for D, P, W and L | 144 blind rankings with matching fact checks |
| Reviewer pilot | One prespecified model and seed per development brief | 0 extra generation calls using saved D and P | 36 editor assignments, 24 blind rankings with fact checks |
| Longer passages | 6 extra briefs × 2 models × 1 seed | 48 | 24 blind rankings with fact checks |
| Human confirmation, review only | 60 fresh groups × 1 assigned model × 1 seed | 120 for D and P | 120 editor assignments and 120 blind rankings with fact checks |
| Human confirmation, editing only | 60 fresh groups × 2 models × 1 seed | 480 for D, P, W and L | 240 blind rankings with fact checks |

Use two development briefs per genre, one at each length. For a reviewer
subset, assign models and seeds before drafting and balance models within
genre. With the same development drafts, each additional target family
costs at most 144 new W and L calls. A model-specific prompt test costs
one extra edit per assigned case. Count any model-based reviewer calls
separately. The estimates exclude adjudications and comprehension.
Budget two additional single-version answers per brief per primary pair,
plus grading. Human confirmation uses ten independent sources per genre,
five at each length. Plan one confirmation study for the most promising
intervention. A separate confirmatory claim requires fresh sources.

## 5. Blind the evaluation

1. **Separate roles.** Keep source authors, editing reviewers, preference
   readers, comprehension readers and adjudicators distinct for the same
   source. Allocate readers across methods, models, seeds and studies
   with one exposure ledger keyed by person and source group. Two readers
   can see all distinct versions for one assigned case, once each. They
   must not see other versions from the same source in another task.
   Their subsequent fidelity check is the single exception.
2. **Lock preference first.** Show audience, purpose and anonymous final
   passages in balanced shuffled orders. Include D in each comparison so
   a decision to keep it is visible in the scores. Hide methods, facts,
   diffs and findings. Remove exact duplicates and restore ties during scoring.
   Ask which sounds most natural for this reader and why. Permit ties.
   Evaluate specificity, cadence, flow, formality and distinctive voice.
   Give shorter texts no automatic advantage. Hash and close both rankings
   before releasing the brief for fidelity review.
3. **Check every claim.** Rate each source fact preserved, contradicted,
   missing, unsupported or unresolved. Record added claims separately.
   Cite the source and exact passage evidence or mark absence. A material
   error changes what someone would believe or do. Use a third blinded
   reviewer for disputed factual judgments. Keep the original verdicts,
   and leave genuine uncertainty unresolved. Never arbitrate preferences.
4. **Measure comprehension independently.** Assign one model and seed per
   brief before generation. Give two different readers one version each
   from the primary pair without its source. A separate blind grader
   accepts equivalent answers. Include identical-text assignments. Report
   how many actually differed, accuracy on those pairs and missing answers.
5. **Ask the writer.** Where possible record use unchanged, revise or
   reject, with reasons and minutes needed. Ask about voice and whether
   the action is clear. Keep author acceptance, blind preference and
   mechanical compliance separate. Unavailable measures remain unknown.

Use fresh, isolated agents for development if needed. Label model family and
exposure. Never combine agent and human votes. Use independent human editors
and readers for confirmation. Human reading time cannot be inferred from
model latency.

## 6. Score the original assignments

Add `scoring.py` to the experiment package. The existing
[reading code](../../../benchmarks/local_readings.py) fixes four method
labels, several comparisons and one comprehension pair. Keep its old
contract intact. Define explicit method names and contrast lists for the
new packets. Reuse its validation and source weighting where compatible.
Test label swaps, duplicate hashes, exposure across seeds, hidden answer
leakage, incomplete rankings, selective failures and all-tie samples.
Use known outcomes to verify that changing method order reverses the sign
and reflects the interval endpoints about zero without changing tie counts.
Keep the tests in `tests/test_revision_scoring.py`. Include a case where
one repair corrects a date but adds a false cause. Test that an always-keep
method earns zero joint improvements and an always-refer method delivers
no usable passages.

| Measure | Definition |
| --- | --- |
| Usable results | Final texts with no material error, unresolved material question, missing required fact, exact wording violation or failed hard constraint, divided by all assigned cases. Evaluate independently of the intervention's own flags. |
| Factual harm | Per method, report completed texts with a material error over completed texts. Also report newly introduced, inherited, repaired and unresolved problems by fact and added claim. Show failures and previously accurate drafts harmed separately. |
| Naturalness | For each reader, a win scores +1, tie 0 and loss −1. Report counts, net preference and the interval for each prespecified pair. |
| Joint success | Both readers prefer the edit over D and the text is usable. Divide by all assigned cases. Count an accurate unchanged draft separately. It earns no improvement credit. |
| Effort | Active review minutes, useful corrections unique to each arm, unnecessary changes, protected text lost, model calls, input and output tokens, median and 90th percentile latency, and time per usable output. |

For review, a referral or no deliverable earns zero usable results.
For preference, a failed method loses to a completed one. Two failures
provide no preference. Report completed-only results separately. Keep
generation failures and missing ratings visible. In a conservative analysis
score every unavailable candidate comparison as a loss and missing candidate
usability as zero. For missing control judgments also show the bound that
favors the control. Do not convert unknown facts to correct ones.

Average readers within a case, then seeds, models and briefs within each
source group. Weight groups equally. Resample whole groups with replacement
10,000 times using seed 681 and the same draws for paired contrasts.
Report 2.5th and 97.5th percentiles and omit intervals below five groups.
Show model, genre, length and eligibility breakdowns without choosing the
winner by subgroup. The readers and repeated seeds are not independent
sources. Report a count and a denominator alongside every rate.

## 7. Decide before changing defaults

**Development decision.** Fix any source mismatch, text change outside
the authorized sentence, exposure of answers or misleading success on a
failed request before the next run. For a new material error, isolate the
case and test the repair on fresh development briefs. If the candidate
adds no usable results or shows no preference gain on its chosen outcome,
keep the baseline. Record null and adverse findings. Advance only a
reproducible candidate with a favorable result on its declared outcome,
no unexplained harm and enough eligible examples for a meaningful test.

**Planning confirmation.** Use development to estimate the frequency of
eligible cases and discordant outcomes. Simulate the planned group-level
comparison with those rates before recruiting readers. Sixty groups are
a starting budget. If too few comparisons could distinguish a useful
gain, expand the planned sample before unblinding or report a pilot only.
Choose one primary claim before confirmation. Do not rescue a failed
primary analysis by switching outcomes.

**Common requirements.** Verify provenance and all available paired
judgments. Hold promotion for any unresolved serious error, new material
error or protected wording loss in the candidate relative to the control.
Require no higher material-error rate on either model, no lower observed
comprehension, no increase in failures and no model-level reversal on the
primary outcome. Check hard length compliance and voice separately. Report
the decision under conservative missing-data assumptions. A serious open
risk, disputed verdict affecting the decision or missing human evidence
keeps the change experimental.

- **Fidelity aid.** Propose at least ten percentage points more usable
  results for F than A, with the lower 95% bound above zero. Require
  nonnegative naturalness preference and report review time. Use the
  same criteria for S only if separately designated for confirmation.
- **Better prose from selective editing.** Retain the original minimum
  of +0.10 net preference for L against P with the lower 95% bound above
  zero. Require positive net against D on each model, no reduction in
  usable results or joint success and no safety failure. To credit the
  one-sentence restriction itself, require a positive lower bound for
  L against W as well. Otherwise credit only the tested combination.
- **Efficiency only.** If speed is the chosen goal, propose at least
  20% lower median active review time and a lower 95% bound on the
  usable-result difference above −0.05. Keep all safety requirements.
  A time saving alone cannot establish improved writing.

If the candidate passes, repeat the exact workflow through the final
interface and compare hashes, prompts, eligible spans, outputs and cost.
Otherwise record the failure and its examples, keep the familiar prompt
and profiles and design a new development trial. Never retune on the
same confirmation material.
