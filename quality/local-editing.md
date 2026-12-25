# Comparing local edits

Use `benchmarks.local_editing` from the repository root with the development
interpreter. This offline benchmark compares an original draft (D), a common
editing prompt (P), feedback from a baseline checkout (B) and feedback from
a candidate checkout (C). The installed CLI never runs a model. The
[December pilot](reviews/2026-12-14-pilot/development.json) gives a complete
example of an input file.

The [step 5 study](reviews/2026-12-14-economy/README.md) shows how to test
one change at a time on matched passages. It also shows why a reader who
prefers an edit can still reject its factual claims.

The [step 6 study](reviews/2026-12-14-actors/README.md) tests questions
about verbs and responsibility. It separates examples written to trigger
a question from drafts the models wrote themselves.

The [step 7 study](reviews/2026-12-14-flow/README.md) tests eight changes
to the feedback. Separate readers answer questions about a single
anonymous revision before anyone scores their answers against the brief.

The [step 8 study](reviews/2026-12-15-editor/README.md) compares raw
diagnostics with questions about the same spans. It also tests a change
to the editing instruction and what happens when a fact goes missing.

The [step 9 decision](reviews/2026-12-15-decision/README.md) compares
the frozen scanner builds on fresh development briefs. It separates
naturalness, comprehension and factual accuracy. The decision record
preserves the original readings alongside independent rulings on disputes.

The [step 10 package replay](reviews/2026-12-15-migration/README.md)
checks the installed CLI against the saved scans and rebuilds the exact
editing requests without calling a model.

For that replay, use [commit 4178260](https://github.com/johnmulder/proseprobe/commit/4178260fe74363438dc56996d8dba580ca4f7c9c)
and the private run records. Later rule fixes change the scanner digest.
The public files alone support new trials with your own drafts.

The [source review pilot](reviews/2026-12-15-revision/README.md) reuses
the saved drafts and prompt-only edits. Its [offline workflow](reviews/2026-12-15-revision/workflow.md)
lets an editor keep the draft, accept the edit, repair one sentence or
ask the writer a question. Separate readers judge the resulting passages.

The [selective editing trial](reviews/2026-12-15-selective/README.md)
tests whether a local model can repair one sentence. Its
[offline workflow](reviews/2026-12-15-selective/workflow.md) compares
the unchanged draft, a full rewrite and a bounded edit on the same brief.

The [phase 5 study](reviews/2026-12-15-outcomes/README.md) tests whether
one reviewer-selected repair removes an unsupported claim. Its
[workflow](reviews/2026-12-15-outcomes/workflow.md) measures length,
source fidelity, naturalness and comprehension separately. It also
compares three review methods on the same local drafts and rewrites.

## Choose the feedback format

Set `feedback` at the top level of the study file. The default `pilot`
keeps the original renderer. Use `questions` for short questions on both
builds or `raw` for the corresponding JSON Lines on both. For a development
comparison of the formats alone, use `compare` and supply the same checkout
twice. B then receives JSON Lines and C receives questions from a single
scan. Only this format comparison permits an empty `questions` list for
reader comprehension.

The three new modes group intersecting spans, including chains of overlaps.
They skip groups that touch protected wording and keep summaries for audit.
Select at most two questions per paragraph within 200 UTF-8 bytes for the
whole draft. The JSON Lines version includes every field of the same
selected diagnostics and can take more space. When no group qualifies,
all three editors share the same request. The private record keeps the
complete scan and each group's diagnostic hashes and exclusion reason.

## Freeze the study

Choose trusted source checkouts. The benchmark executes their Python code
in fresh interpreters without site packages, in temporary directories with
default configuration and no baseline file. Archive the source revisions
and record the commit and local changes separately for exported trees.
Name a fresh, private directory for every run. The examples use ignored
paths. Keep a durable copy elsewhere before cleaning the workspace.

```sh
rtk proxy .venv/bin/python -m benchmarks.local_editing audit .cache/audit.json /path/to/baseline first.md second.mdx third.py
rtk proxy .venv/bin/python -m benchmarks.local_editing freeze .cache/trial study.json /path/to/baseline .
```

Audit copies the specified files by basename. It records seven policies,
two hash seeds, reversed input order, full JSON Lines, timings, file
hashes and per-policy counts. It checks ordered findings within each file.
Use distinct basenames. Audit both builds on the same sources.

Each study needs a unique name, one split, independent source groups, model
identities and seeds. Record model weights, tokenizer, template, decoding,
hardware and runtime under each model. A single-file model may use its
SHA-256. For a bundle, record file hashes and the hash of their canonical
JSON mapping. Use the helper `digest` in the benchmark. Assign the intended
profile and write reader questions before generating any drafts. The model
receives the audience, purpose, brief, facts and protected literals. Keep
answers out of the brief. Group related sources together and check for
overlap with other runs manually. A supplied `draft` is for separate
development challenges. Never include it on a confirmation brief.

## Run an offline worker

1. Read `draft-requests.json` as a mapping from request digest to job.
   Verify each digest and model identity. Use a fresh single-user context
   with the supplied prompt, seed, temperature and model configuration.
   Check the input and completion budget against the context limit. Disable
   tools and network access. Save each final answer in a file named
   `<request digest>.json` under a private answers directory.
2. Run `prepare` after all draft requests have a terminal response. It locks
   the originals, applies both builds to the same bytes and exports
   `edit-requests.json`. Review the saved notes and excluded diagnostic
   hashes in `drafts.json`. The pilot renderer uses source order, groups equal
   spans and limits each paragraph to two questions. Its 200-byte limit
   is conservative for byte-fallback tokenizers. It skips summary positions,
   recognized quotes, links, code and declared protected spans.
3. Process the edit requests in file order with the same worker. Identical
   jobs share a digest. Execute them once. On interruption, resume only
   missing answers. Keep failed attempts. A single retry is allowed for a
   transport failure. Never select among several completed revisions.
4. Run `finish` to import the edits, check literals, save diffs, rescan and
   create blind packets. Inspect protected changes and source fidelity
   before accepting an edit. The text checks cannot recognize every quote,
   Markdown construct or factual error.

```sh
rtk proxy .venv/bin/python -m benchmarks.local_editing prepare .cache/trial .cache/answers
rtk proxy .venv/bin/python -m benchmarks.local_editing finish .cache/trial .cache/answers
```

An answer file has this shape. Use full digests from the request and the
actual model. The worker reports final text, time and prompt and completion
token counts for each attempt. A refusal, truncation, malformed answer or
empty string must remain in the evidence. Status values are `stop`,
`refusal`, `length`, `malformed`, `empty` and `transport`.

```json
{
  "request": "<job digest>",
  "model_sha256": "<model digest>",
  "attempts": [
    {"status": "stop", "text": "I found the coat.", "input_tokens": 87,
     "output_tokens": 6, "seconds": 1.2}
  ]
}
```

## Collect independent readings

Keep `private.json`, the run files and answers with the coordinator.
Use the case and reader slot in the private mapping to distribute individual
packets. Never send a reader an entire packet file. Use two independent
readers per case. A reader can see only one case for each brief. Use
different people for comprehension, each seeing just one version.

Send ranking packets first. Ask which version sounds most natural for the
audience and purpose. Lock rankings before sending the matching fidelity
packet to the same reader. Check every source fact, including negations,
causality and uncertainty. Record unsupported additions even when the source
facts survive. Have an independent reviewer mark comprehension answers
against the original questions, accepting equivalent wording.

Collect a JSON array of ratings. Each needs the packet hash, an anonymous
reader ID, type (`human` or development-only `agent`), exposure including
model family for agents, elapsed seconds or null, and a reason. The example
ranks versions 2 and 3 equally ahead of 1.

```json
[
  {"packet": "<ranking hash>", "reader": "r01", "type": "human",
   "exposure": "first reading", "seconds": 36, "reason": "Easier to follow.",
   "ranking": [["2", "3"], ["1"]]}
]
```

For fidelity, replace `ranking` with a `fidelity` object keyed by each label.
Each value needs a boolean `material` indicating material error, `evidence`
as a list of exact excerpts and `facts` in brief order. Use `preserved`,
`contradicted`, `missing`, `unsupported` or `unresolved`. For comprehension,
supply parallel lists of text `answers` and boolean `correct` marks. Keep
disagreements, adjudication and author acceptance records separately.
The scorer leaves disputed factual verdicts unresolved.

```sh
rtk proxy .venv/bin/python -m benchmarks.local_editing score .cache/trial ratings.json > .cache/score.json
```

Scoring uses saved evidence with the frozen evaluator and requires no
model process or original source checkout. Keep the full run and locked
ratings with the report. The hashes detect accidental drift. They cannot
authenticate a worker or prove readers saw only the intended packets.

## Read the result

Each preference counts as +1, a tie as zero and a loss as −1. The report
averages readers, seeds, models and briefs within source groups, then weights
groups equally. It uses 10,000 paired resamples of groups with seed 681 and
omits intervals below five groups. A failed edit loses to a successful one.
See the completed-only and conservative summaries alongside missing ratings.
The latter counts unresolved candidate comparisons as losses.

Use fresh human confirmation before claiming better prose. Require at
least +0.10 net preference over P and positive lower 95% bounds against
both P and B. Check both models, the original, protected details, factual
errors, comprehension and cost separately. A small development result is
a reason to investigate. It cannot establish general reader preference.
