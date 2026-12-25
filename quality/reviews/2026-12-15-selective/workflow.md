# Running a selective sentence trial

Use the [research package](../../../experiments/local_revision/selective/)
from the repository root. Its only dependencies are the Python standard
library and the existing checkout. The installed ProseProbe command
does not call a model, generate text or change a source file.

Each trial needs a new private directory. Keep the responses, draft text,
scans, reviewer packets, label mappings, source excerpts and decisions
private. The commands print counts and hashes. The examples use ignored
paths. Back up the files before cleaning the workspace.

## Prepare the input

Choose the [core recipe](study.json) for the generated drafts or paired
value challenges. Choose the [style recipe](style.json) for a separate
exercise on wordiness and stacked modifiers. Both use the model identities
from the [earlier study](../2026-12-15-decision/development.json).
Verify those hashes against the local files before running the worker.

For another development study, use a new study name. All recipe paths are
relative to the recipe. Supply a source array like [briefs.json](briefs.json)
and a JSON document with the same `models` mapping format. Identify the
worker by its actual SHA-256. Review the brief, declared constraints,
expected answers, source groups and selection policy before generating text.
Run only one split. Use development sources with no overlap with reserved
material. Record the tokenizer, template and settings in the model entry.

The common source contains the audience, purpose, task, facts and exact
wording. The [source contract](../2026-12-15-revision/workflow.md)
also records machine-readable constraints. Declare at most one anchor per
fact. Each anchor gives a `fact_id`, an `anchor` phrase, a `kind`
(`currency`, `count` or `percent`) and the stated `value`. Declare the
same value in that fact’s `values`. Mark intentional repetition with
`repetition` using strings visible in the brief. Keep the annotations,
reading questions, model labels, reference texts and answers out of
generation requests.

## Freeze, select and reconstruct

```sh
rtk proxy .venv/bin/python -m experiments.local_revision.selective freeze quality/reviews/2026-12-15-selective/study.json .cache/example/generated --worker .cache/selective-1215/infer.py --sample generated
rtk proxy .venv/bin/python -m experiments.local_revision.selective prepare .cache/example/generated .cache/example/answers
rtk proxy .venv/bin/python -m experiments.local_revision.selective finish .cache/example/generated .cache/example/answers
rtk proxy .venv/bin/python -m experiments.local_revision.selective score .cache/example/generated
```

1. After `freeze`, give the [offline worker](../../local-editing.md#run-an-offline-worker)
   only `draft-requests.json`. For `--sample authored` the drafts come
   from `challenge` and `control`, one pair for each model with the first
   seed. The draft queue is empty. Use a different run directory.
2. Run `prepare` when draft responses are available. It verifies the
   worker receipts and locks the original text before selecting a target
   independently for each policy. Inspect the eligibility totals. Run
   the worker on `edit-requests.json` in the supplied randomized order.
   The common P edit is requested even when a policy abstains.
3. Run `finish` to import the edits and reconstruct the candidates.
   Either import step can be repeated. On a partial batch, send the worker
   just the returned pending queue and repeat the same step. A worker can
   share identical requests by digest. Keep failed attempts. Retry only a
   transport failure, at most once.
4. Run `score` without ratings for operating counts, input and output
   tokens, latency and failure reasons. The saved records allow replay
   without model inference. An input, implementation or policy change
   requires a fresh run.

### How the three policies differ

- `source` looks for one named item and one conflicting typed value in
  the same eligible sentence. A missing anchor, multiple values, competing
  risks or a conflict without a safe location goes to review. Numerically
  equivalent spellings do not trigger an edit.
- `economy` uses a dedicated production scan selecting V009 and V010,
  with informational severity and low minimum confidence. It respects the
  confidence filter and withheld suggestions. This scan is separate from
  the ordinary profile scan.
- `modifiers` uses the existing `trial.modifiers` question. Its word
  pattern cannot verify a grammatical relationship. Always check what
  the selected words actually modify.

The [selector](../../../experiments/local_revision/selective/selection.py)
uses source-mapped Markdown body sentences. It maps scanner positions
back to half-open UTF-8 byte ranges in the original, checks the full slice
and logs exclusions. The host stores the parent hash, slice hash,
positions and target ID. No model supplies a path or chooses an occurrence.

The [response validator](../../../experiments/local_revision/selective/patch.py)
accepts a single JSON object. A model may return `{"action":"keep"}`
or `{"action":"replace","text":"…"}`. For W the text is the complete
passage. For L it is one replacement sentence. Both receive the same
brief, draft, target and objective. The host checks the prefix and suffix,
reparses sentence boundaries, repeats the source checks and records
neighboring references for review. An accepted object can still be wrong.

An ineligible draft stays unchanged under G, W and L. On eligible cases,
G takes P, W attempts a targeted full rewrite and L attempts a sentence
change. A refusal, truncation, malformed object or invalid patch remains
a failure. Keep D for the writer and the reason for referral. Never
substitute it for the failed method when scoring.

## Read the resulting passages

Use separate people or isolated development agents for each reader slot.
Keep an exposure ledger across studies. Every slot receives at most one
case per source group. Each case goes to two readers in opposite orders.
Exact duplicates share one label and their ties are restored in scoring.

```sh
rtk proxy .venv/bin/python -m experiments.local_revision.selective review .cache/example/generated
rtk proxy .venv/bin/python -m experiments.local_revision.selective review .cache/example/generated --rankings .cache/example/rankings
rtk proxy .venv/bin/python -m experiments.local_revision.selective score .cache/example/generated --ratings .cache/example/ratings
rtk proxy .venv/bin/python -m experiments.local_revision.selective score .cache/example/generated --ratings .cache/example/ratings --rulings .cache/example/rulings.json
```

Use the [previous reading formats](../2026-12-15-revision/workflow.md#collect-decisions-and-judgments)
with the assigned slot names, such as `r00.json`. Give each reader only
their own `rank-r00.json`. After all rankings lock, give that same
reader `facts-r00.json`. Both files carry distinct assignment hashes.
Rate every distinct whole passage, even one with a failed word count.
Independent judges receive only the disputed passages and sources from
`disputes.json`. Keep separate assignments for repeated sources. Use
`--rulings` for the final score and on every subsequent replay once
adjudication is locked. Unresolved material questions remain unresolved.

`operations` counts actions, rule exposure and reasons for abstention.
`quality` separates generated passages, challenges and controls. For
each policy, look at all assignments first, then the eligible subset.
`usable` requires independent factual approval and compliance with all
hard constraints. `joint` additionally requires both readers to prefer
the result to D. `usable_unchanged` records successful restraint.
One missing passage loses to a completed one. Two missing passages
supply no preference vote. The completed-only comparison and conservative
estimate remain separate. Source-level intervals are omitted for fewer
than five groups.
