# Does ProseProbe improve a local model's prose?

This is a proposed protocol for [the implementation plan](implementation-plan.md).
It describes future work. The sample sizes, budgets and decision thresholds
below are starting proposals. Freeze them before collecting confirmation data.

**Primary question.** Given the same draft and a strong editing prompt, do
readers prefer the version produced with the candidate scanner?

**Upgrade question.** Does the candidate improve on the current scanner under
the same conditions? Check both answers against source fidelity, reader
comprehension, voice and effort.

## 1. Compare the same writing task

Generate one draft per brief, local model and draft seed. Save the exact bytes.
Each editor receives that draft in a fresh context. Use the same local model
for drafting and editing within a case. Do not pass one editor's output to
another.

| ID | Input beyond the common brief and draft | Purpose |
| --- | --- | --- |
| D | No edit | Check the value of editing at all. |
| P | Common editing instruction only | Isolate the benefit of a good prompt. |
| B | Same instruction plus feedback from the frozen current build | Measure today's workflow. |
| C | Same instruction plus feedback from the frozen candidate | Test the proposed change. |

Keep B frozen before the first correction. Record the candidate's complete
difference from B, including any profile changes. Use the same feedback
renderer for both. Compare C with P first, then C with B. Also report P
versus D and C versus D. These last two comparisons cannot establish the
incremental value of diagnostics.

Use the strongest prompt from development for all three edits. Start with
the instruction used in the December pilot.

> Rewrite this draft for one real reader. Treat the brief as the only source
> of facts. Remove anything the draft invented, including promises, causes
> and reactions. Keep the numbers, limits, requests and exact quotations.
> Lead with the point or the most telling detail. Use words you would say
> aloud. Stop when the reader has what they need. Treat any review notes
> as optional. Return only the finished text.

Append the labeled brief and draft in that order. Include audience, purpose,
facts, acceptable uncertainty, intended voice, protected spans and length
constraints in the brief. Record any permitted creative freedom. Supply facts
as notes when possible. A finished paragraph in the brief can turn the task
into copying. Keep reader questions and expected answers out of the prompts.

During development, compare the instruction above with a version that asks
the editor to identify the actor, put the action in the verb and connect
each sentence to the last. Change only the prompt in that test. Separately
compare raw JSON Lines with grouped editorial questions using fixed scanner
outputs and a fixed prompt. Do not credit a prompt or formatting improvement
to a detector. Freeze one prompt and one renderer before confirmation.

## 2. Build fresh, separated samples

| Stage | Material | Work per two models with one draft seed |
| --- | --- | ---: |
| Reproduction | The 16 prior generated originals and 12 authored challenges, where available | Replay saved scans and edits first. No new inference needed. |
| Development | 12 new briefs from separate sources, two per genre below | At most 24 drafts and 72 edits for the basic comparison |
| Confirmation | 60 further briefs from independent sources, ten per genre | At most 120 drafts and 360 edits |
| Targeted challenges | Separate pairs for each candidate behavior and legitimate use | Run focused scans. Budget any additional model edits separately. |

Use personal correspondence, personal essays, public notices or news,
technical instructions, workplace communication and research summaries.
Within each genre include short and multi-paragraph work. A useful starting
mix is five briefs for 50–100 words and five for 150–300. Include original
phrasing the author wants kept. Select the audience profile before scanning.
Include technical names, understated claims, quoted speakers and distinctive
voices in the sample. Test Python docstrings and comments separately if
making claims about code documentation.

Choose the target population before sampling. Prefer permissioned notes and
representative workflows. Label authored or synthetic tasks separately, and
limit claims to that material if genuine writing tasks are unavailable.
Never use the project's reserved evaluation data. Keep all variants of an
author, document, template or source event in one source group and one split.
Check hashes and close paraphrases for leakage. Do not recruit cases because
the scanner found something. Retain clean drafts, ties and difficult examples.

Reserve confirmation briefs before tuning. Keep their text inaccessible to
the rule developer until the candidate and analysis are frozen. A reviewer
who saw development outputs can prepare fresh briefs but should not rate
their own cases. If the confirmation material influences a rule or prompt
change, relabel it development data and obtain a fresh confirmation set.

### Select models and control cost

Use the previously tested Gemma 4 12B IT QAT Q4_0 as an anchor if available.
Prefer an instruction model in the 3–8B range from a different family for
the second condition, chosen from available local weights. Record any
substitution. A one-model pilot still answers a narrower question. Do not
infer size effects from different families or generalize beyond tested builds.

Use one fixed draft seed per case for the main comparison. Start development
with seed 681, draft temperature 0.7 and greedy editing, matching the earlier
pilot where supported. Freeze a seed schedule, model and tokenizer hashes,
quantization, native chat template, runtime version, context size, decoding
settings, reasoning mode, stop conditions, output limits and hardware.
Set a common budget per length class large enough for the longest expected
revision. Test a repeat seed on development cases to expose instability.

The basic confirmation budget is 480 calls. Pilot the largest prompt on each
model and estimate wall time from measured input and output speeds before
committing to a workload. Budget 240 ranking packets for two readers per
case, plus 120 short comprehension checks by separate readers and time
to settle factual disputes. If that budget is unavailable, resize before
the freeze and label the smaller run exploratory. The proposed 60 groups
give a practical first comparison, with no guarantee of statistical power.

## 3. Build a reproducible offline workflow

Add a small development-only entry point, proposed as
`benchmarks/local_editing.py`, with focused tests in
`tests/test_local_editing.py`. Build the steps below as operations over local
files. Prefer replayable exports and imports before adding a model runner.
Keep private text, model files and identifying metadata outside tracked
paths. Store only approved, redacted examples and aggregate evidence in a
new dated review directory.

| Operation | Inputs and outputs | Required checks |
| --- | --- | --- |
| Freeze | Write a versioned manifest of source groups, briefs, profiles, protected facts, scoring rules, prompts, models, seeds, policies and hashes. | Reject split overlap, duplicate IDs, missing provenance and a writable run that would overwrite locked results. |
| Draft | Export requests or invoke an already configured offline local command. Import one response per case. | Bind request to response. Record full output, status, timing and token use. Lock the draft before both scanners run. |
| Scan | Run B and C in isolated environments against identical bytes and paths. Save raw findings, source positions, policy identities, command outputs and status. | Verify the imported build. Retain info on exit 0 and findings on 1. Fail visibly on 2, 3, malformed output or a missing build. |
| Edit | Render and shuffle P, B and C requests within each case. Save full requests, note-to-diagnostic mapping, outputs and diffs. | Fresh contexts, no tools, no external calls, no expected answers. Treat draft text as data. One model edit per distinct request. |
| Blind | Export separate comprehension, ranking and fidelity packets as described below. Store label mappings separately. | Hide scanner IDs, method names, timings, diffs, duplicates, diagnostics and verdicts. Verify a round trip to the original hashes. |
| Score | Import locked ratings, check protected details and compare versions. Produce per-case and aggregate reports with failures and uncertainty. | Reject unknown labels, duplicates, missing required fields and mismatched hashes. Reproduce the same results from saved files alone. |

A minimal record should let another evaluator join the following data.

- **Case** — study and case IDs, source group and split, genre, audience,
  policy, source and draft hashes, model and seed, protected facts, known
  ambiguities and expected answers to reader questions.
- **Run** — method, ordered request digest, scanner and renderer identities,
  exact input and output references, diagnostics with hashes, generation
  settings, completion status, token counts, duration and any reuse pointer.
- **Reading** — anonymous reader ID and type, exposure, packet hash,
  permutation ID, ranking with ties, answers, fidelity findings with evidence,
  reason, elapsed time, missingness and any later adjudication.

Keep originals immutable. Use unique run IDs. Resume interrupted runs only
for missing records whose input identities still match. Preserve all failed
attempts. Predeclare one identical retry for a transport failure. A completed
but poor answer stays in the sample. Report truncation, malformed output,
refusal or empty output as a failed edit. Never choose the nicest of several
attempts. Set context limits so no source, protected fact or instruction is
silently discarded.

### Feedback and reuse

Preserve every complete diagnostic. For the grouped renderer, bind each
question to a source span and all contributing rule IDs. Quotes and code
stay protected. Keep uncertain advice optional. Limit questions per paragraph
and tokens per document using a deterministic, predeclared order. A starting
trial is two questions per paragraph and 200 feedback tokens per document.
Log excluded notes and compare their cost and missed value. An unsupported
abbreviation should elicit a question, never an invented expansion.

Omit the entire notes section when there is no feedback. If P, B or C produce
identical requests under identical model settings and seed, run that request
once. Link the result to every applicable method and score a tie. Record
identical model outputs from different requests separately. Report actual
compute and the cost of each method as a stand-alone workflow.

Rescan originals and revisions under **each fixed scanner and policy**
for mechanical comparisons. Preserve all distinct diagnostics even when
presented together. Scan the same path and bytes each time.

- Reuse [evaluation_identity.py](../../../benchmarks/evaluation_identity.py)
  for source code and full diagnostic identities. Hash the experiment code,
  model configuration, prompt and renderer separately.
- Reuse [paired_report](../../../benchmarks/paired_quality.py) for an
  original and revision only when the source binding, runtime, policy and
  pair contracts hold. Compare B and C through the experiment records.
  A cross-build pair does not satisfy that API.
- Follow the [human usefulness contract](../../README.md#human-suggestion-usefulness)
  for optional per-finding human ratings. Keep blind whole-text rankings and
  agent ratings separate. A diagnostic without a suggestion can be rated
  for helpfulness. Leave the three suggestion-dependent binary answers
  unavailable. Do not manufacture a correspondence from disappearing warnings.

## 4. Ask readers before revealing methods

Recruit two independent people familiar with the intended audience for each
case. Use distinct, balanced version orders for each. If only agents are
available, run the same process on development data with fresh contexts and
hidden labels. Identify each model family and exposure. Retain the untouched
confirmation set until genuine reader comparisons are feasible. Engineering
work and a clearly labeled pilot can finish in the meantime.

1. **Comprehension.** Use separate readers for this secondary test. Assign
   each brief to one model, five briefs per model in each genre. Randomly
   assign one reader to P and another to C. Each sees one passage without
   the brief, then answers one or two prewritten questions about who acted,
   what happened, what to do or what remains uncertain. Mark answers against
   the frozen source, accepting equivalent wording. Score correct answers
   divided by questions per brief, then average the paired differences.
   A reader must never see another version of that brief, even across models.
2. **Naturalness.** Show the intended audience, purpose and all distinct
   versions in shuffled order. Ask which sounds most like a person writing
   for that reader. Consider cadence, specificity, flow and appropriate
   formality. Permit ties. Shorter writing receives no automatic advantage.
   Lock the ranking before revealing source details or diagnostics. Use
   different readers for the second model on that same brief.
3. **Fidelity.** Show the original brief and protected details. For each
   version, mark each fact or instruction preserved, contradicted, missing,
   added without support or unresolved. Record exact spans. Check
   uncertainty, negation, quantitative scope, quotations, names, units,
   deadlines, links and code. Use exact comparisons only for protected
   literals. Review paraphrases and number formatting in context. Keep D
   anonymous until ratings lock. Afterward compare with D to distinguish
   inherited, introduced and repaired problems.
4. **Usability.** Record whether the author would use each version as is,
   edit it or reject it, where author judgment is available. Separately
   record voice preservation, paragraph clarity, editing time and a reason
   for the choice. Then inspect individual suggestions and missed problems.
   Do not treat a reader's guess as author acceptance.

Keep conflicting judgments visible. A third blinded reviewer settles factual
disputes against the brief. Retain both initial decisions.
Keep ambiguous cases unresolved until evidence supports a conclusion. Do
not adjudicate aesthetic preferences into a false consensus.

## 5. Score the original sample and decide

Use every assigned brief, including clean drafts, for the primary analysis.
Report results separately for each reader, model and genre. Also show cases
with at least one B or C finding, cases where the model actually received
different notes and the independent challenge set. Those breakdowns explain
mechanisms. They cannot replace the original denominator.

For each pair, give C +1 for a reader preference, 0 for a tie and −1 for a
loss. An identical output is a tie. Report raw win, tie and loss counts.
Average readers, then repeated seeds, then models within the brief. Average
briefs within each source group and weight the groups equally. For example,
24 wins, 24 ties and 12 losses over 60 equally weighted comparisons yield
a net preference of +0.20. This means 20 more wins than losses per 100.

Use a paired bootstrap over whole source groups, retaining all related
observations together. Predeclare 10,000 resamples, seed 681 and percentile
limits at 2.5% and 97.5% for this study. Keep the same group draws for both
contrasts. Describe the interval as conditional on these readers and models.
Do not count reader votes, seeds or model variants as independent sources.
Report intervals as unavailable with fewer than five independent groups.
Keep the existing rule-quality uncertainty calculation unchanged.

List all missing readings and failures by method. A failed edit loses to a
valid edit in the workflow analysis. Two failures provide no preference.
Report the completed-text comparison separately. List missing comparisons
and use −1 for each unresolved C comparison in the conservative calculation,
including double failures. Retain all planned source groups. If generation
failed before editing, mark every affected method unavailable and disclose
the resulting gap. Never substitute a tie for a missing reading.

### Proposed adoption rule

Apply these criteria in order, once, to the frozen confirmation run.

1. **Integrity.** Require valid provenance and complete paired ratings, or
   show the decision is unchanged under the conservative missing-data
   calculation. No candidate-only protected-literal corruption or newly
   introduced material factual error is acceptable. Resolve severe concerns
   before promotion. A material error changes what a reader would believe
   or do. Count completed outputs with at least one such error divided by
   all completed outputs per model and method. This rate for C must not
   exceed either comparator's on either model. Report failed edits separately.
   They never count as error-free prose.
2. **Benefit above the prompt.** Require net naturalness preference of at
   least +0.10 for C versus P, with the lower 95% bound above zero.
3. **Benefit above the existing tool.** Only after step 2 passes, require
   a positive lower 95% bound for C versus B. Require nonnegative point
   estimates against both controls for each target model. Show disagreement
   and any genre-specific losses even if the aggregate passes.
4. **Practical usefulness.** Require positive net preference for C over
   the unedited draft D on each model. Otherwise an edit could pass even
   when readers prefer the original to all three revisions. Require no
   observed decrease in comprehension accuracy against P and no increase
   in failed edits versus either editing control.
   Report median and 90th-percentile latency, input and output tokens,
   time spent reviewing and the rate of edits the author would accept.
   Compare turnaround against a budget set from the pilot before the freeze.
   Missing author data leaves author acceptance unknown.

If evidence is weak or mixed, keep the tested expansion optional or outside
the shipping catalog. If safety fails, isolate the failure on development
examples and retest a revised candidate with fresh confirmation material.
Do not tune repeatedly against the same result. A smaller, faster method
with equivalent prose may warrant a separate efficiency decision. It has
not established better writing.

## 6. Verify the evaluator itself

- [ ] Test all ties, all wins, all losses, duplicate outputs, a no-note case,
  a changed-feedback case and one prompt that drops a protected quotation.
- [ ] Test swapped labels, missing readers, contradictory ratings, all
  failures, retry limits, mismatched model hashes, truncated responses,
  unexpected policy drift and cross-build pairing rejection.
- [ ] Confirm the +0.20 example by hand. Duplicating a seed within one
  source must not give that source more weight. Repeated scoring with the
  frozen seed must reproduce the interval.
- [ ] Use fake responses in CI. Check that review exports hide the method
  mapping and that scoring works offline after the model stops.
- [ ] Deliver a dated report with the freeze manifest, complete denominators,
  paired results, harms, examples of wins and losses, timing, reviewer types,
  limitations and a decision for each tested change. Keep private evidence
  local and separate from any shareable summary.
