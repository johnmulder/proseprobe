# ProseProbe implementation plan for clearer, more natural prose

**Proposed on December 14, 2026 against `13b2f18`.** Protect passages that
already work. Then test which advice helps a smaller local model make a better
edit. The [local model study](local-model-study.md)
defines the workloads, controls, scoring and adoption decision.

Success means a reader prefers the revision and can still recover the facts,
the writer's intent and the action to take. Count findings separately.

## Where to start

The December 13 Gemma 4 12B pilot used 16 generated drafts and 12 constructed
challenges. With the first prompt, full diagnostics cut the 13 findings on
generated drafts to two. Of nine drafts with feedback, both AI readers preferred
the assisted edit once and the ordinary edit five times. In a second, exploratory
comparison, two fresh AI readers preferred the revised prompt alone to the
first prompt alone on 15 of 16 drafts. The same source briefs often supplied
good wording. These results justify a strong control and fresh material.

The local pilot is in `quality/reviews/2026-12-13-local-model/`. Preserve its
README and study record as development evidence if present. The plan can run
without those untracked files. No human effectiveness result exists for that
pilot.

| Work | Deliverable | Dependency | Decision |
| --- | --- | --- | --- |
| 1–2 | Frozen baseline, paired examples and offline comparison tools | Start here | Can we reproduce a finding and measure an edit fairly? |
| 3–4 | Bounded corrections and safer advice | 1 | Merge independently when the engineering gates pass. |
| 5–7 | Experiments on economy, actors, sentence structure and paragraph flow | 1–2, then use the corrected scanner | Keep only candidates with evidence of useful, accurate advice. |
| 8 | A tested editing recipe for local models | 2, with trials from 5–7 | Freeze one candidate and a common way of presenting feedback. |
| 9–10 | Blinded comparison, adoption decision and migration | 3–8 | Ship the demonstrated benefit. Preserve negative and inconclusive results. |

The first useful delivery is steps 1–4. Steps 5–7 can proceed in parallel
after that. A failed experiment leaves the existing policy in place.

## Design boundaries

- [Strunk and White](https://www.pearson.com/en-au/subject-catalog/p/elements-of-style-the/P200000002160)
  inform the checks for economy, concrete wording, parallel lists, related
  words and emphasis.
- [Williams on characters and actions](https://www.bu.edu/teaching-writing/resources/essential-lesson-10/)
  and [cohesion](https://writing.wisc.edu/handbook/grammarandstyle/connectingideas/)
  inform the questions about responsibility, verbs and the order of ideas.
- [Pinker on classic style](https://www.penguinrandomhouse.ca/books/310859/the-sense-of-style-by-steven-pinker/9780143127796/excerpt)
  and [reader knowledge](https://www.psychologytoday.com/us/articles/201409/qa-steven-pinker)
  inform the checks for hidden assumptions, mental effort and explanation.

Keep the Python 3.11+ scanner offline, deterministic and standard-library only.
It reports evidence with source locations. The calling editor knows the brief,
the audience and the voice. Only that editor should decide what to rewrite.
Keep model execution, reader ratings and experimental heuristics outside the
installed package. Retain the five existing profiles and machine output schema
during trials. No new model credentials, dependency, universal style score,
automatic rewrite or mandatory clean scan is proposed.

## Implementation sequence

### 1. Freeze the comparison and reproduce the problems

- [ ] Record HEAD, working tree, interpreter, import path, package and evaluator
  digests, rule metadata, config source, effective policy, CLI arguments and
  explicit baseline selection. Capture the current build in an isolated
  environment before edits. Confirm its import path again on every replay.
- [ ] Capture JSON Lines, source hashes, exit status and timing for default,
  unprofiled `--severity info` and all five profiles. Record counts by rule,
  distinct source span, severity and confidence. Keep advisory output on exit 0.
  Treat 1 as findings, 2 or 3 as failed inputs. Preserve every raw record.
- [ ] Turn the examples below into paired development fixtures with intended
  outcomes, exact spans or justified summary positions, protected wording and
  reasons. Separate observed bugs from policy experiments. Add a positive and
  a near miss for each change. Test Markdown, MDX and applicable Python
  docstrings and comments. Use purpose-written examples outside the frozen
  corpus until step 10.
- [ ] Record baseline gates and any pre-existing failures. At this revision
  the reviewed ledgers allow six specific all-rules mismatches and four in
  production. Compare identities, never just totals.

**Exit check.** Replaying the same build with reversed file order and different
hash seeds yields the same records per path. Each proposed correction has a
reproduced failure and a passing control before work begins.

### 2. Build the evaluation tools before tuning

- [ ] Build the offline tools in [the companion plan](local-model-study.md).
  Start with import and validation of saved model responses, blinded packet
  export and scoring. A local command adapter is optional. Exercise the entire
  flow on synthetic records before spending inference time.
- [ ] Keep one locked set of instructions for all methods in a comparison.
  Collect reader priorities on development originals before showing findings.
  Record missed opportunities even when the scan is empty.
- [ ] Run the development pilot with the unchanged scanner first. Verify
  that identical scanner builds produce identical requests and tie by
  construction. Preserve the prompt-only edit as a separate control.

**Exit check.** An independent replay reconstructs the scores from the source
bytes, hidden label mapping and ratings. Reject a changed source, mapping,
policy or duplicate rating. A missing rating stays missing.

### 3. Remove misleading mechanical findings

Fix one family at a time. Target [grammar.py](../../../src/proseprobe/rules/grammar.py),
[struct.py](../../../src/proseprobe/rules/struct.py),
[patterns.py](../../../src/proseprobe/data/patterns.py) and
[the phrase helpers](../../../src/proseprobe/rules/_phrases.py).

| Rule | Work and expected result | Control to retain |
| --- | --- | --- |
| G002 | Use word boundaries for single-word hedges. `impossibly` must never yield a span for `possibly`. | `may possibly` still offers `may`. Preserve the uncertainty. |
| G003 | Exclude a coordinated series governed by a shared verb such as `involves writing reports, reviewing invoices, and training interns`. Inspect the lead-in before counting the trailing items. | Retain the tested `working diligently while maintaining focus` construction and the three-head introductory chain. Test adding and omitting the serial comma. |
| S002 | Match within a mapped sentence. Reject an intervening code gap even when a wildcard would consume it. Support soft wraps and test the documented `but it also` form. | `Though it rained, we left. The door was still open.` produces nothing. `not only tea but also coffee` remains visible across a wrap. |
| G011, G012 | Find eligible phrases inside source-mapped sentences, then count in the existing threshold scope. Wrapping `the establishment of` before `of` must leave all three hits in a three-match academic fixture. | Keep default thresholds of three and five, custom thresholds and isolation between Python blocks. |
| G009, V002 and related literal checks | Accept ASCII and curly apostrophes inside contractions, including original-source validation. Use the matched text for coordinates. | Both spellings of `Let's dive into` produce the same rule IDs. Keep quote delimiters, word boundaries and masked code intact. |

Use [the prose parser](../../../src/proseprobe/parsers/prose.py) for sentence,
block and source positions. A threshold may span multiple sentences while an
individual phrase must stay in eligible prose. Test Unicode, CRLF, hard breaks,
wrapped blockquotes, lists, inline markup, code fences and a docstring beside
executable code and a trailing comment. Avoid a parallel tokenizer.

**Exit check.** Run the affected suites under `tests/test_rules/` plus
`test_source_predicate_integration.py`, parser and property tests. Compare
full before/after diagnostics. Investigate every change outside the target
spans. Do not relax tests to force a match.

### 4. Make replacement advice safe to decline

- [ ] In [vocab.py](../../../src/proseprobe/rules/vocab.py) and
  [grammar.py](../../../src/proseprobe/rules/grammar.py), distinguish detection
  from replacement. For V001 withhold the synonym in both `message` and
  `suggestion` on literal or uncertain senses. Test `use underscores`,
  `the dog's harness` and fabric coming apart. Keep a positive figurative control.
- [ ] For V009 withhold `can` where a preceding auxiliary plus negation
  would yield `do not can`. Test contractions, intervening adverbs, line
  wraps and compatible affirmatives. Check V011 complements and V010/V013
  deletions in complete sentences. Withhold unsafe substitutions such as a
  duplicate `new` in `groundbreaking new calendar`.
- [ ] Apply existing quote-position protections to G029 advice where
  applicable. Treat a change in degree or certainty as grounds for a
  question. Preserve quotation detection and blockquote scanning. A draft
  callout can contain editable text.
- [ ] In the caller, keep exact quotes, code, links and marked terminology
  out of replacement instructions. Check the actual diff before accepting
  the edit. Record what the scanner emitted and what the editor saw.

**Exit check.** Replay every suggestion against the full source sentence.
Require grammatical fit and preserved meaning for each retained suggestion
in the targeted examples. Test JSON, JSONL, SARIF, text, both baseline
versions and suppressions. A changed message can invalidate a v1 hash.
A span change can affect v2. Report stale entries without rewriting them.

### How to select experiments for steps 5–7

Keep trial detection code under `benchmarks/` until it earns registration.
Apply it to the same mapped prose as the scanner. Give each trial a stable
study identifier and keep its records separate from production JSON Lines.
Use the same editor presentation for equivalent advice. Never pass trial
IDs to the CLI or include them in a production manifest.

For each candidate, start with six matched problem/control pairs across
at least two writing types. Include hard negatives, such as a useful passive
or a technical phrase that resembles jargon. A second reviewer marks the
opportunities before seeing output. Record correct, missed, spurious and
disputed prompts and any damage in actual trial edits. Run the same
development cases with just this change enabled and disabled.

As a proposed screen, advance only if the change helps more distinct
passages than it harms, catches at least one previously missed opportunity
or prevents a documented bad edit, and introduces no material error. Count
burdensome or misleading prompts as costs even when the model ignores them.
Resolve conflicting cases or leave the experiment out. This small screen
selects hypotheses for the study. It cannot establish effectiveness.

### 5. Test economy, parallelism and concrete language

- [ ] In a trial configuration add V009, V010, V011 and V013 individually,
  then together, to the existing `general` selection. Test G016, G017,
  G025 and S014 separately for wordy openings, instructions and endings.
  S014 is already in general. Compare each policy on the same sources.
- [ ] Use [prepare_evaluation_scan](../../../benchmarks/rule_quality.py)
  in production mode with a fresh configuration and the complete sorted
  selection for each trial. `--select` replaces a selection and can undo
  ignores. Keep filters and exclusions explicit. Changing `_GENERAL_RULES`
  in [profiles.py](../../../src/proseprobe/profiles.py) affects all five
  profiles. Measure them separately before any migration.
- [ ] Prototype an advisory for a narrow mixed series such as
  `writing reports, reviewing invoices, and to train interns`. Point to
  the mismatched item. Skip mixed-purpose clauses, uncertain parses,
  names and quotations. The corrected series should trigger neither this
  advisory nor G003.
- [ ] Ask the editor to replace an empty outcome with a fact from the brief.
  With `six grants by noon` in the notes, prefer the actual result over
  `a positive outcome in a timely manner`. Without evidence ask what happened.
  Do not infer a result from a vocabulary match.

**Exit check.** The queue example `In order to save time, we made a decision
to merge together the two queues.` yields three distinct prompts in the
combined trial. Its concise revision yields none of those prompts. Report
new useful findings, missed opportunities, noise and harmful advice per
profile, including all clean documents in the denominator.

### 6. Put actors and actions first

- [ ] Use G011 and V011 as starting points. Prototype an advisory that can
  flag a single sentence with an action noun paired with a support verb
  such as `an inspection of the roof was conducted by Maya`. Mark
  the buried action. Ask whether `Maya inspected the roof` fits. Keep the
  multi-hit academic rule and its threshold intact.
- [ ] Test G014 and G024 against explicit actors elsewhere in the same
  sentence. `A decision was made by the board` already identifies the actor.
  Ask about verb choice if useful. `It has been decided that the pool will
  close` may warrant asking who decided. Never invent a decision maker.
- [ ] Contrast named responsibilities with an unknown or irrelevant actor,
  a conventional methods section and a passive that carries the topic
  forward. Keep necessary abstractions such as `the application of record`
  out of unconditional verb conversions. Combine overlapping prompts in
  the editor while retaining every rule ID for inspection.

**Exit check.** A reviewer can identify the named actor, action and evidence
behind each prompt. Controls include a missing actor, a named actor and an
intentionally passive sentence. Any suggestion that assigns unsupported
responsibility blocks promotion.

### 7. Test reader comprehension and paragraph flow

Run each experiment separately so a useful result can stand on its own.

| Candidate | Smallest useful implementation | Boundary or control |
| --- | --- | --- |
| First-use terms | Track likely initialisms in order, accept nearby expansions in either order and known audience terms. Ask once per unfamiliar term. | `Use the QBR to set the ARR target.` merits a question for a new employee. Ignore code, units, established terms and previously defined abbreviations. Never guess an expansion. |
| References | Revisit G019 and G022 as prompts. Show the preceding sentence when available. | A clear `This means` can stay. Ask the editor who missed the train in `Nina told Sara that she had missed the train.` Avoid guessing a referent. |
| Reading effort | Contrast G031 and T008 with bounded signals for nested clauses, long modifier strings and interruptions between subject and verb. Test one signal at a time. | A shopping list of four paired items should not be treated as four clauses. Retain the existing multi-clause and coordinated-action controls. A short embedded sentence can still deserve review. |
| Topic continuity | Test a narrow exception for S010 when consecutive sentence endings reappear as the next subjects. Keep a scoped sequence of openings and endings in the review packet. | `The pump fills a tank. The tank feeds a boiler. The boiler heats the school.` should be kept. Preserve the reviewed repeated openings at lines 45 and 105 of `tests/fixtures/all_markdown_rules_fire.md`. |
| Emphasis and grace | Ask the editor what the paragraph establishes, what its reader already knows and which words deserve the final position. Compare against the source and read the revision aloud. | Keep intentional repetition such as `I packed his shirts. I packed his slippers.` Preserve the punch line and any purposeful shift of topic. |

Respect paragraph and document boundaries. Do not carry definitions across
unrelated Python scopes. Treat word overlap as evidence for review only.
Use a question in the editing guide when the necessary judgment cannot be
made reliably from the text. Defer general syntactic parsing unless the
missed cases, measured benefit and operating costs justify a separate proposal.

**Exit check.** Include deliberately good passages as well as bad ones. For
each candidate record true opportunities found, spurious prompts, missed
issues and uncertain readings. Keep a candidate out of the scanner if it
depends on knowing the author's intention.

### 8. Integrate with a local editor

- [ ] Test the brief-first prompt in the [study protocol](local-model-study.md).
  Give the editor the audience, original facts, protected wording and draft.
  Group overlapping advice into questions. Keep full JSON Lines for audit.
  Never present a confidence tier as an obligation to edit.
- [ ] Compare raw diagnostics and short questions on development material.
  The earlier short-message treatment altered a quotation. Test protected
  spans and omitted context explicitly. Choose one common presentation for
  the current and candidate scanner before the final comparison.
- [ ] Draft a worked example for [agent integration](../../../docs/agent-integration.md)
  showing one revision, one deliberate retention and one question the source
  cannot answer. Include the instruction to stop once further changes lack
  a clear benefit. Rescan with the same policy after an edit.
- [ ] If the workflow proves useful, synchronize `skills/proseprobe/SKILL.md`
  and its byte-identical plugin copy under `.agents/plugins/plugins/proseprobe/`.
  Keep the proposal in the guide until both copies can be updated together.

**Exit check.** Show one passage kept intact and one rejected
damaging edit. Record token use, elapsed time and failures alongside preferences.

### 9. Decide on evidence

- [ ] Freeze a single candidate with its implementation digest, intended
  selections, feedback format and prompt. Record any deviations from the
  protocol before seeing results. Run the [blinded study](local-model-study.md)
  on new material. Keep existing external holdouts closed.
- [ ] Write the internal decision record by rule family and profile.
  Include failed experiments, reviewer differences, uncertainty, measured
  cost, accepted examples and remaining risks. State which changes earned
  adoption, which stay experimental and which were rejected. A combined
  study establishes the effect of the tested combination only.

**Exit check.** Each conclusion links to a reproducible result. If the
prompt alone wins, retain it as guidance and decline the proposed expansion.
Engineering fixes can stand independently of an inconclusive prose study.

### 10. Migrate only accepted behavior

- [ ] Prototype outside the shipping registry until selection. Reuse an
  existing rule only when its declared meaning fits. For a new rule allocate
  an unused ID, define canonical metadata, register lazily in
  [rules/__init__.py](../../../src/proseprobe/rules/__init__.py) and choose
  named profile membership or `EXPERIMENTAL_RULES`, never both. Experimental
  rules can still surface in unprofiled info scans and category selections.
- [ ] Add a genuine positive and explicit negative per new rule to the
  curated manifest. Preserve existing labels and scan bytes. Compare old
  and new source, profile, metadata and policy identities. Follow the
  [regression ledger review](../../README.md#reviewed-regression-gate)
  for any deliberate contract migration. Preserve original receipts, review
  every delta and reason, and never auto-refresh the ledgers. If migration
  is incomplete, leave the trial outside the shipping registry.
- [ ] Update registry, profile, metadata, parser, CLI, reporter, baseline
  and fixture tests as applicable. Check hard-coded inventory assertions
  and lazy imports. Update hand-written rule guidance, configuration,
  README counts, SPEC and CHANGELOG. Run `rtk proxy make rule-docs` for
  generated sections. Follow [the version policy](../../../SPEC.md#10-versioning)
  for new rules. No publication is part of this plan.
- [ ] Replay the frozen trial through the final CLI. Compare normalized
  identities, visible notes, selections and outputs. Explain packaging-only
  differences. If a change alters what the model saw, do not transfer the
  result to the changed method.

**Exit check.** Complete the checks below. Keep each independently reversible
change separate. Roll back an unsuccessful policy or rule change together
with its documentation and contract snapshot. Preserve the evidence.

## Engineering gates

Use the repository interpreter from the root. Run the focused failing test
and positive control first, then the relevant suites and the normal gates.

```sh
rtk git status --short --branch
rtk git rev-parse HEAD
rtk proxy .venv/bin/python -c 'import sys, proseprobe; print(sys.executable, proseprobe.__file__)'
rtk proxy .venv/bin/python -m proseprobe check --profile general --show-config README.md
rtk proxy make check rule-quality rule-quality-regression
rtk proxy .venv/bin/python -m benchmarks.rule_quality --mode production --profile general --format json
rtk proxy .venv/bin/python -m benchmarks.rule_quality --mode production --profile technical-docs --format json
rtk proxy make doc-audit spec-verify dogfood
```

Run `rtk proxy make merge-check nfr-check` before integration. Check the
Python 3.11–3.13 CI matrix, strict typing, at least 90% coverage, startup
under 100 ms and memory under 100 MB on the specified workspace. Compare
throughput on matched workloads and report any slowdown. Keep model inference
and private drafts out of CI. Capture real failures, unresolved reviews and
unavailable environments in the final disposition.
