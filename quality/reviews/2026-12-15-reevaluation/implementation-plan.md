# ProseProbe implementation plan for faithful, selective editing

**Proposal · December 15, 2026.** Start with a source check a reviewer
can use on an existing local model edit. Then test whether changing one
sentence produces better writing than rewriting the whole passage.
The [evaluation protocol](evaluation-protocol.md) defines the comparisons,
costs and adoption decisions. All new commands and modules below are
proposals. Keep the current scanner and profiles unchanged.

## What to build first

The [reevaluation](README.md) found material errors in 17 of 47 prompt-only
edits and 18 of 47 edits with scanner notes. On the longer assignments,
16 of 24 prompt-only edits and 17 of 24 assisted edits fell short. Both
readers preferred nine assisted edits that still had a material error.

The [case table](cases.csv) shows why a failed check needs a decision.
Among the 28 prompt-only edits that met the word range and kept the exact
wording, 11 still contained a material error. If we substituted the draft
for each of the 19 remaining edits, we would restore seven erroneous
drafts over accurate revisions and fix just one erroneous revision. The
total would rise from 17 to 23. This calculation reuses the old judgments.
It shows why the reviewer needs to see both versions.

| Delivery | Dependency | What someone can do when it lands |
| --- | --- | --- |
| 1. Reproduce and freeze | Existing development data | Rerun the comparison and detect drift without inference. |
| 2. Compare with the brief | 1 | See exact discrepancies, uncertain changes and unverified facts in both versions. |
| 3. Review one edit | 2 | Keep, accept, repair or refer a passage and record the outcome. Start the reviewer comparison here. |
| 4. Propose one sentence | 2 | Request one bounded change or leave the draft untouched. Keep rejected attempts. |
| 5. Compare outcomes | 3 and 4 for their respective studies | Measure whether each intervention helps on fresh local outputs. |
| 6. Extend or stop | 5 | Retest promising changes alone. Retire harmful or inconclusive defaults. |

Deliver 1–3 together as the first usable increment. They need no new model
download. Develop the selector separately so reviewer experiments can
start before local patch generation is ready. Throughout this plan,
D is the first draft and P is the single full rewrite from the common
brief-first prompt without scanner notes.

## 1. Reproduce and freeze the baseline

- [ ] Add a standard-library research package under
  `experiments/local_revision/` with a small `__main__.py` and synthetic tests
  under `tests/`. Keep it out of the wheel. Avoid edits to the five locked
  evaluator modules or the scanner. [Runtime identity](../../../benchmarks/evaluation_identity.py)
  includes every Python file under the package and `benchmarks/`, even a
  new module. Hash the experiment code separately and bind both identities.
- [ ] In `study.py`, reuse [the existing request and response functions](../../../benchmarks/local_editing.py)
  for the original draft and the exact [brief-first prompt](../../../docs/agent-integration.md#a-single-pass-with-a-local-model).
  Preserve the old case IDs when importing evidence. Validate manifests,
  response receipts, saved texts and the [step 9 results](../2026-12-15-decision/results.json).
  Reproduce the [package replay](../2026-12-15-migration/README.md#reproduction)
  from a preserved checkout before changing any tracked implementation identity.
- [ ] Give each new run a fresh private directory and an immutable manifest.
  Include study and protocol version, split, source group, raw brief hash,
  requirements, model files, tokenizer, template, worker, decoding, seeds,
  scanner build, profile, effective settings, prompt and selection policy.
  Record the command, runtime, machine and explicit baseline choice.
  For new drafts, attach the raw text hash to the first response record.
  Keep text, excerpts and label mappings private. Export counts and hashes.
- [ ] Keep the input and outcome records separate. Persist every stage by
  writing a new file. Validate it and link it to the prior digest.
  Resume only outstanding jobs with matching inputs. Never replace an old
  result or reassign its method label. Missing private data means historical
  text replay is unavailable. The public case table still supports aggregate
  checks. Run synthetic fixtures in CI.

**Exit test.** Recompute the 48 assignments, 47 completed pairs, one shared
failure and the 17-to-23 substitution example. With private evidence, reproduce
the decision results byte for byte. Reject a changed prompt, model, policy,
source byte or stale answer. Keep historical results readable.

## 2. Build the source check

### Record what the writer actually supplied

- [ ] In `fidelity.py`, load a versioned JSON file alongside each brief.
  Use the existing ordered facts and protected strings as the authoritative
  source. Refer to facts by stable ID and zero-based index. A reviewer verifies
  the requirements before drafting. The following example assumes the first
  two source facts describe the afternoon booking and the stool's arrival.

```json
{
  "version": 1,
  "brief_id": "photo-01",
  "words": {"min": 150, "max": 180, "required": true},
  "literals": [{"text": "Inside the writing desk", "min_count": 1}],
  "facts": [
    {"id": "booking", "index": 0, "required": true, "actor": "photographer",
     "action": "reserve time for either shot", "deadline": "Friday"},
    {"id": "choice", "index": 1, "required": true,
     "condition": "the stool arrives by noon", "certainty": "unknown"}
  ]
}
```

- [ ] Bind the file to the exact brief in the run manifest. Reject mismatched
  IDs, repeated or missing indices, invalid bounds, empty literals and
  conflicting counts. A missing word range means no length check. Distinguish
  a hard requirement from a preference. If a brief contradicts itself, request
  clarification and keep the case in the intake log. Never manufacture a fact.
- [ ] Put every required detail in the common brief shown to all methods.
  Keep annotations, expected answers, reviewer judgments and scoring
  criteria outside model requests. A proposed target may refer only to text or facts
  already visible to the editor. Do not infer new requirements from the draft.

### Compare the brief, the draft and each revision

| Check | Implementation and limits |
| --- | --- |
| Exact wording | Match declared strings case-sensitively, with the required occurrence count and any declared maximum. Record every original span. Do not silently normalize punctuation, spaces or Unicode. Report absent text against the brief even when the draft omitted it too. |
| Length and structure | Count whitespace-separated words including subject lines, as in the earlier analysis. Test inclusive bounds and any explicitly required paragraphs or headings. Show actual counts and the deficit or excess. Never add filler. |
| Values and identifiers | Compare names, dates, times, amounts, units, IDs, URLs and code against declared values. Preserve raw spellings. Group plausible equivalents such as `1,260` and `1260` for review unless exact spelling is required. Check values with their referents. Two dates can swap roles while both survive. |
| Meaning | Display the source fact beside candidate excerpts. Ask who must do what, when, under which condition and with what certainty. Include attribution, comparisons, negation, scope and missing actions. Flag suspicious changes for review. A match on words alone cannot confirm these relationships. |
| Unsupported additions | Invite the reviewer to identify a new promise, cause, quantity or conclusion even when every listed fact survives. Keep these as separate claims with their own IDs and evidence. |

- [ ] Emit one observation per check and version. Include case ID, source
  and output hashes, fact or constraint ID, expected value, observed value,
  location or explicit absence, reason, and status. Use `met`, `violated`,
  `review` or `unknown`. A deterministic result covers only its stated check.
  Preserve unresolved meaning questions until a person checks the source.
- [ ] Check each text independently against the brief, then compare outcomes
  by fact ID. Mark inherited, introduced, repaired and unresolved problems.
  A repaired date and a newly invented promise must both survive the report.
  Separate a missing required detail from an optional detail the writer omitted.
- [ ] In `tests/test_revision_fidelity.py`, pair each error with a legitimate
  paraphrase or unchanged control. Include a missing second occurrence, a
  nonbreaking space, swapped units, retained figures with a changed denominator,
  a lost “median”, a decision described as completed, an unknown actor and
  an invented deadline. Test both sides of each word boundary and an absent
  constraint. Keep semantic examples as reviewer tests unless the check
  can decide them reliably.

**Exit test.** All declared literal, count and boundary fixtures yield the
expected result and exact evidence. Ambiguous cases retain their uncertainty.
An unchanged draft with a false claim still reaches the source review.
No source file changes during comparison.

## 3. Give the reviewer a bounded decision

- [ ] In `review.py`, prepare private Markdown review packets and import a
  structured decision file. Always include the audience, brief, draft and
  prompt-only edit. Add only the material assigned to that reviewer by the
  [review experiment](evaluation-protocol.md#2-test-source-review-first).
  Hide the other reviewers' choices and all expected answers.
- [ ] Offer four actions. Keep the draft, accept the edit, repair one sentence
  in a specified parent, or refer the passage to its author with a question.
  Save the parent hash, exact change, affected facts, reason, elapsed time,
  reviewer type and resulting text hash. Preserve rejected versions.
- [ ] Repeat the complete source check and the same profile scan on the
  chosen text. A hard violation blocks marking it ready. An unanswered
  material question stays open. A reviewer can resolve an ambiguous flag
  with source evidence. Keep proposed and final dispositions separately.
  Apply identical independent scoring to all arms after the reviewer locks
  a choice. Do not leak a hidden checklist to a control reviewer.
- [ ] Stop after one repair. If neither version is acceptable, retain both
  and the question. No automatic reversion, repeated regeneration, file
  overwrite or baseline update. Record a deliberate decision to keep an
  accurate original as a successful review when it satisfies the brief.

**Worked case.** The photographer must confirm availability by Friday.
The stool may arrive by noon on shoot day. A revision asks for Friday
confirmation of which shot will run. A literal checker can find both time
expressions. The reviewer spots the change in responsibility and proposes
“Please confirm by Friday that you can keep time open for either shot.”
Check the surrounding condition and caption again before accepting.

Use `tests/test_revision_review.py` for the action log, packet isolation
and rechecks. Keep the blind scores separate from reviewer decisions.
Follow the [existing human review conventions](../../README.md#human-suggestion-usefulness)
when collecting ratings of individual suggestions.

**Exit test.** A synthetic run exercises all four decisions, an inaccurate
original, an unsupported repair, a missing answer and a stale parent.
The audit record can rebuild the chosen text and each unresolved question.

## 4. Limit the model to one sentence

- [ ] Add `selection.py` and `patch.py`. Start with plain body prose
  in Markdown. Use [source-mapped sentences](../../../src/proseprobe/parsers/prose.py),
  [scanner text and spans](../../../benchmarks/quality_scoring.py) and
  [protected ranges](../../../benchmarks/editor_notes.py). Store raw UTF-8
  hashes separately from JSON record digests. Map one-based, end-exclusive
  scanner coordinates back to byte offsets in the original. Verify the
  complete source slice, including line endings. Skip any uncertain mapping.
- [ ] For the first trial select only a single unambiguous conflict with
  a declared value in a uniquely identifiable sentence. Require a source
  anchor, such as a named item and its amount. In the first version allow
  only one designated anchor per fact. Require exactly one occurrence of
  the anchor in D and one value of the expected type in that sentence.
  For example, the brief gives a £36 deposit but the only sentence naming
  the deposit gives £63. Show both spans. A reviewer still checks the
  relationship. Route missing facts with no location, ambiguous references,
  global length problems and cross-sentence changes to review.
  If several risks compete, show them to the reviewer and skip the model call.
- [ ] In independent later trials, test one style family at a time on
  eligible drafts. For economy, use [prepare_evaluation_scan](../../../benchmarks/rule_quality.py)
  in production mode with an explicit `V009,V010` selection, informational
  severity and an explicit minimum confidence of low. Apply
  [the confidence filter](../../../src/proseprobe/core/policy.py). Keep
  the ordinary profile scan separate. Only `technical-docs` already
  selects both rules. For noun strings use
  [effort_questions](../../../benchmarks/reading_effort.py) with
  `trial.modifiers`. Never send the full findings list. Do not generate a
  replacement for a withheld suggestion.
- [ ] Group intersecting findings, retain their IDs and exclude summaries,
  masked gaps, examples, headings, lists, links, quotations, code, declared
  literals and noncontiguous sentences. Exclude a target when the editable
  sentence touches a protected region or an explicit suppression. Preserve
  intentional repetition identified in the brief.
  For style ties choose the earliest eligible sentence, then the earliest
  span and rule ID. Log each exclusion. No target means keep the unchanged
  draft for evaluation and disclose any outstanding source questions.
- [ ] Send the same brief, draft, marked target and one specific objective
  in a fresh context. Delimit all source text as data. Use a single small
  response object, either `{"action":"keep"}` or
  `{"action":"replace","text":"…"}`. Store the target ID, parent hash,
  exact slice hash and offsets on the host. Never ask the model to select
  an occurrence or supply a file path.
- [ ] Reject invalid JSON, extra fields, duplicate keys, empty or multiple
  sentences, new markup, changed boundaries, stale inputs or changes outside
  the window. Verify unchanged prefix and suffix bytes. Reparse the result
  and inspect neighboring sentences for broken references. Run the full
  source check again. Record a failed proposal separately from a deliberate
  keep. Hand the original and reason to the reviewer on failure.
- [ ] In `tests/test_revision_patch.py`, test duplicate phrases, Unicode,
  CRLF, soft wraps, inline code, suppressed spans, instructions embedded in
  the draft, altered pronouns and malformed answers. Exercise round-trip reconstruction and verify that the number
  of changed bytes outside the window is zero.

**Exit test.** Each applied change can be reconstructed exactly from its
parent. A draft with no eligible target requires no patch call. A rejected
patch counts as a failed attempt. Only private candidate files are written.

## 5. Evaluate, then decide

Run the [paired experiments](evaluation-protocol.md) before considering
a change to the guide, profiles or package. Separate the reviewer's ability
to catch an error from the model's ability to produce a better sentence.
Retain the common prompt and the no-edit control even when a draft is clean.

| Later experiment | Change one thing | What to measure |
| --- | --- | --- |
| Length on Gemma | Ask the model to retain useful detail and fit the supplied range. | Underlength edits, invented filler, intended voice and preference. |
| Fidelity on GPT-OSS | Ask it to preserve the actor, conditions, quantities and degree of certainty. | New and repaired claims, including obligations and decisions. |
| Reader knowledge | Ask about one unfamiliar term or stacked modifier. | Correct answers to a previously written reader question and effort. |
| Paragraph flow | Give the reviewer one question about how the next point follows. | Comprehension, intact references and author judgment of rhythm. |

These are hypotheses from the [earlier studies](../2026-12-15-decision/families.md).
Use the common prompt as control on each model. Avoid a universal longer
prompt or automatic paragraph rewrite. Defer Python comments, docstrings,
MDX and broader editing until each has its own mapping and fidelity tests.

## 6. Handoff and release boundary

The proposed offline interface should support the following sequence.
All paths below are examples for future implementation.

```sh
rtk proxy .venv/bin/python -m experiments.local_revision freeze study.json .cache/revision/run
rtk proxy .venv/bin/python -m experiments.local_revision import .cache/revision/run .cache/revision/answers
rtk proxy .venv/bin/python -m experiments.local_revision compare .cache/revision/run
rtk proxy .venv/bin/python -m experiments.local_revision review .cache/revision/run
rtk proxy .venv/bin/python -m experiments.local_revision score .cache/revision/run ratings.json
```

Use the [offline worker contract](../../local-editing.md#run-an-offline-worker)
between stages. Repeat `import` for fresh responses until each method has
a terminal result. Have `review` export the assigned packets, import
locked choices and then distribute blind readings in stages. Refuse to
score a mismatched assignment or expose facts ahead of a ranking.
Include a machine-readable summary, a short report, the frozen recipe,
tests and replay commands with each delivery.

Run focused tests for each delivery, strict typing and lint on the new
experiment package, then the [repository gates](../2026-12-14-style/implementation-plan.md#engineering-gates).
Verify the public build and historical replay are unchanged. A later
shipping proposal must identify the measured gain, supported models,
cost, failed experiments and rollback path. Remove a failed option from
the workflow and preserve its evidence. Keep the existing scanner, five
profiles, baseline and ledgers intact during development. Document a
separate migration only if the confirmed results support one.
