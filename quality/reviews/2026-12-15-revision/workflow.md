# Reviewing one local model edit offline

The [pilot report](README.md) describes the first use of this workflow.
The [experiment](../../../experiments/local_revision/) runs from the
checkout. It never invokes an inference server or writes back to the
writer’s files. Each stage prints a small JSON receipt. Run each command
from the repository root with the same development interpreter.

## Reproduce the saved comparison

Anyone with the [public case table](../2026-12-15-reevaluation/cases.csv)
can reproduce the 48 assignments, 47 completed pairs and the effect of
discarding edits that failed a length or exact wording check.

```sh
rtk proxy .venv/bin/python -m experiments.local_revision baseline
```

Text replay needs the private step 9 archive with its worker, both studies,
ratings and answer files. Without them, stop at the aggregate check.
For a full audit first follow the [wheel replay](../2026-12-15-migration/README.md#reproduction)
and compare the receipt and decision report with the originals. The
experiment verifies the scanner identity, effective profiles, worker,
original study, requests, responses, saved texts and both sets of results.

Choose a new private directory for every freeze. The examples use an
ignored directory. Keep a private backup of the inputs and outputs.
The repository’s clean target removes `.cache`.

```sh
rtk proxy .venv/bin/python -m experiments.local_revision freeze quality/reviews/2026-12-15-revision/study.json .cache/review/run --archive .cache/decision-1215
rtk proxy .venv/bin/python -m experiments.local_revision import .cache/review/run .cache/decision-1215/answers
rtk proxy .venv/bin/python -m experiments.local_revision compare .cache/review/run
rtk proxy .venv/bin/python -m experiments.local_revision score .cache/review/run
rtk proxy .venv/bin/python -m experiments.local_revision review .cache/review/run
```

`compare` records a scan of each available P and compares both texts
against the source. The first `score` command uses the historical
adjudications only. Run `review` to produce three editor directories.
The run manifest contains paths, the machine, source briefs and model
configuration. Keep it private along with the scans, excerpts, labels,
reviews, answer keys and ratings. Share only the assigned files and
aggregate scores.

For the December pilot on the original machine, the final private run
is under `.cache/revision-1215/final`. Its sibling directories
`submissions`, `rankings`, `ratings` and `resolutions` hold the returned
files. The adjudication is in `.cache/revision-1215/rulings.json`.
The following command rechecks the scores on those locked inputs.
Fresh runs have their own receipt hashes because the parent records
include local paths and scan times. Compare counts across those runs.

```sh
rtk proxy .venv/bin/python -m experiments.local_revision score .cache/revision-1215/final .cache/revision-1215/ratings --rulings .cache/revision-1215/rulings.json
```

## Freeze a new development study

Copy the [recipe](study.json). Its paths are relative to the recipe file.
Set `archive` to `null`, keep `baseline` at `null` and supply the actual
SHA-256 of the offline worker. Use `--worker path/to/worker` instead of
`--archive`. The worker remains external. Record its model files,
tokenizer, template, decoding, hardware, context limit and completion
budget in the [source study](../2026-12-15-decision/development.json)
format. Use unique groups for independent sources. Check related briefs
across runs before freezing. Set one model and seed per selected source
group, balance the genres and lengths, and assign both reader slots and
all three editor slots to different participants. Keep agent and human
studies separate.

Review the [requirements](requirements.json) with the writer before
drafting. Use one version 1 object per brief ID.

- List each ordered source fact once by stable ID and zero-based index.
  Mark its required status. Values must occur verbatim in that fact.
  Optional actor, action, deadline and other annotations help interpret
  the source. They cannot add requirements to the prompt.
- Declare only constraints visible in the common brief. Omit `words` or
  `paragraphs` when unspecified. Bounds are inclusive. Use `required`
  for hard limits and set it to false for preferences. Words include all
  whitespace-separated tokens. Blank lines divide paragraphs. A heading
  is an exact line of plain text or an ATX heading.
- List each distinct protected string with a minimum occurrence count
  and a maximum only when requested. Matching is case-sensitive and
  nonoverlapping, with no whitespace or Unicode normalization. Spans
  use zero-based character offsets with the end excluded.
- If two requirements conflict, replace that brief’s object with
  `{"clarification":"Which deadline should govern?"}`. The intake log
  retains the question. Resolve it with the writer and use a fresh run.
  The checker cannot infer every conflict from free text.

Process `draft-requests.json` and then `edit-requests.json` using the
[offline request and answer format](../../local-editing.md#run-an-offline-worker).
Run this experiment’s `import` after each batch. When answers are missing,
it returns the path of a queue containing just the outstanding requests.
Keep the worker inbox outside the run. A terminal failure stays in the
denominator. A missing P leaves D available to every editor. No P scan
is supplied in that case.

The run records the SHA-256 of the source files, rendered briefs, responses
and exact output text. Each saved stage references the previous digest.
A repeat with matching inputs can resume. A changed answer, assignment,
source, implementation or policy requires investigation and a fresh run.
The files detect accidental drift. Keep the original receipts separately
when an independent audit matters.

## Collect decisions and judgments

1. Give each editor only their own `editor1`, `editor2` or `editor3`
   directory. Each Markdown file contains its directions and parent
   hashes. Allow 300 seconds for short cases and 600 for longer ones.
   Human editors report total elapsed seconds. Agents use `null`.
   Return one `editorN.json` per editor in a separate decisions directory.
   Copy the entire parsed `index.json` into `index` and put one entry per
   case ID in `decisions`. Every entry needs the fields named in the packet.
   A referral includes a specific question. A repair names an exact, unique
   sentence and its replacement. The host reconstructs the text and checks
   every other sentence. An editor may also time out or withdraw.
2. Import the batch. The host locks the proposals together, repeats the
   source check and scans the exact choice with the original profile.
   The proposed passage remains available for blind judgment even when
   delivery is blocked. Late submissions remain in the audit log.
   Give each fresh reader only their own `rank-readerN.json`.
3. Each reader returns `readerN.json` in the rankings directory. Copy the
   `assignment` hash and map every anonymous case code in `cases` to
   `{"order":[["2"],["1","3"]],"reason":"…"}`, best first. Use the actual
   labels exactly once. Group genuine ties. Judge naturalness for this
   audience, including voice, specificity, flow and cadence. Give no
   automatic advantage to brevity.
4. Import both rankings before releasing `facts-readerN.json` to the same
   reader. Exact duplicate texts appear once per reader and receive the
   same judgment for every method that used them.

```sh
rtk proxy .venv/bin/python -m experiments.local_revision review .cache/review/run --decisions .cache/review/decisions
rtk proxy .venv/bin/python -m experiments.local_revision review .cache/review/run --rankings .cache/review/rankings
```

Return one `readerN.json` per reader in the ratings directory using the
new assignment hash. Under `cases`, map each case code to an object
keyed by passage label. Each passage gets one rating like this example
for a two-fact brief.

```json
{
  "facts": [["preserved", "by Friday"], ["missing", null]],
  "additions": [],
  "verdict": "error",
  "reason": "The booking deadline survives. The condition for changing shots is missing."
}
```

Use source order. Each status is `preserved`, `contradicted`, `missing`,
`unsupported` or `unresolved`. Quote exact passage evidence or use `null`
for an absent or unresolved detail. List unsupported material additions
as separate exact excerpts. Use `ok`, `error` or `unresolved` for the
passage. Missing required details prevent a clean rating. Check meaning
independently of mechanical constraints.

```sh
rtk proxy .venv/bin/python -m experiments.local_revision score .cache/review/run .cache/review/ratings
rtk proxy .venv/bin/python -m experiments.local_revision score .cache/review/run .cache/review/ratings --rulings .cache/review/rulings.json
```

The first call writes `disputes.json`. For conflicting passage verdicts,
give only that file to a third blinded judge. Return its assignment hash
and one rating per case code directly under `cases`. Use the second
command for the final count and subsequent replays. Genuine uncertainty
remains unresolved. Never adjudicate preference.

## Optional clarification after choices are locked

After both rankings are sealed, request evidence for open questions.
Each editor sees only the source, their own fixed passage and the open
issues. Send each editor only their `questions-editorN.json`. Return
`editorN.json` per editor with its assignment hash and `cases` mapping
case IDs to question IDs. Answer each with an explanation that includes
an exact source fragment in double quotes, or `null` when support is
uncertain. A source citation verifies the excerpt’s existence. A reader
still has to decide whether it supports the statement.

```sh
rtk proxy .venv/bin/python -m experiments.local_revision review .cache/review/run --questions
rtk proxy .venv/bin/python -m experiments.local_revision review .cache/review/run --resolutions .cache/review/resolutions
```

Repeat the final score command. The supplemental counts stay separate
from original readiness and the independent judgments. A clarification
cannot change any text, authorize another repair, override a hard failure
or close an explicit unsupported claim. Keep unresolved passages with
the writer. The experiment never publishes a passage.
