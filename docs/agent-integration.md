# Agent integration guide

Use `proseprobe` as a deterministic review step for Markdown prose and
source-mapped Python docstrings and comments. It reports source locations,
severity, confidence, and optional suggestions.
ProseProbe reports findings; it does not rewrite files.

## When to run

Run it after changing prose, before handing work back, and again after every
repair.
Run from the project root so configuration discovery matches normal project use.
Respect the repository's selected rules, profile, severity and confidence
policy, per-file ignores, suppressions, and baseline.

Do not add or switch to an `agent` profile. If a project needs different policy,
change its normal configuration only when the project owner authorizes that
change.

## Choose an input and output

For files already in the checkout, pass their paths and request JSON Lines:

```bash
proseprobe check --format jsonl README.md docs/
```

JSON Lines writes one diagnostic object per line, preserves deterministic
ordering, and writes no wrapper. A clean scan with no findings writes no stdout.
Use grouped JSON instead when the caller needs file grouping and run totals.

For one generated document, send it through standard input and supply a virtual
filename:

```bash
generate-draft | proseprobe check - --filename docs/draft.md --format jsonl
```

The filename selects file-type rules and per-file policy. Standard input cannot
be mixed with filesystem paths or baseline operations.

When the repository has installed its published pre-commit hook, this checks the
staged files without adding Git-specific behavior to proseprobe:

```bash
pre-commit run proseprobe
```

Otherwise, pass the exact files changed by the current task. Avoid shell command
substitutions that split filenames on spaces or newlines.

## Interpret diagnostics

Each JSON Lines record includes `rule_id`, `message`, `path`, 1-based start
coordinates, nullable exclusive end coordinates, `severity`, `confidence`, and
an optional `suggestion`. Use the reported source span when editing; a missing
end means the finding summarizes multiple matches or a wider threshold.

Handle high-confidence findings first, then medium, then low. Severity controls
whether the scan fails: errors and warnings are failing findings, while info
findings are advisory. Confidence estimates how likely the rule is to be useful;
it does not replace repository policy.

Read surrounding prose before editing. Markdown blockquotes remain linted
because they can contain draft callouts rather than literal quotations. Preserve
exact quotations and named technical concepts even at medium or high confidence.
Suggestions are review prompts; they may not fit the sentence's grammar or
meaning. Treat overlapping findings on one source span as one editing decision
while retaining the rule IDs.

Inspect canonical rule metadata instead of hard-coding the rule catalog:

```bash
proseprobe rules --format json
proseprobe explain V001 --format json
```

`explain` is the first step when terminology may be intentional or a diagnostic
is unclear.

## Exit codes

| Code | Meaning |
|------|---------|
| `0` | No warning or error findings; info findings may still be present. |
| `1` | At least one warning or error finding was reported. |
| `2` | Command usage or project configuration is invalid. |
| `3` | An input could not be read. |

Do not treat every JSON Lines record as exit `1`. Also do not treat exit `0` as
proof that stdout is empty, because info findings may still be present. On exit
`2` or `3`, fix the invocation, configuration, or input access before editing
prose.

## Advisory editing pass

For drafts without an established project policy, start with the profile matching
its audience, for example `--profile general` or `--profile technical-docs`.
Profiles include informational findings; inspect them without treating them as
required edits. Keep the same policy for the before and after scans.

For each distinct editing decision, read the whole paragraph and classify the
finding as **revise**, **intentional**, or **uncertain**. Group overlapping spans
for review while retaining every original diagnostic. Confidence prioritizes
inspection; it is not a calibrated probability that the wording needs changing.
A vocabulary match alone does not prove overuse, an error, or LLM authorship.

For a first edit with a local model, use the
[single-pass instructions](#a-single-pass-with-a-local-model) below.
Use the following prompt only for a separate review of diagnostics:

> Use these diagnostics as editorial questions. For each proposed edit, explain
> the concrete benefit to this paragraph: clearer meaning, less repetition,
> more specific wording, or repaired markup. Preserve facts, uncertainty,
> scope, technical distinctions, quotations, and the author's voice. Leave
> intentional wording unchanged and mark ambiguous cases uncertain. Do not
> replace a word solely because it appears in the vocabulary list. Consolidate
> overlapping findings into one decision. Return the revised draft and a short
> ledger of changed and deliberately retained findings with reasons.

Prefer removing an empty claim or naming its subject over exchanging one vague
adjective for another. Judge the entire revised sentence; a shorter synonym may
lose a useful distinction. A missing suggestion means the tool does not offer a
replacement, not that the word must be deleted.

Review the diff, then rescan. Stop when no further edits have a clear benefit;
remaining intentional or uncertain findings can stay. Warning-count reductions
are mechanical observations, not evidence of improved writing. Review argument,
evidence, factual accuracy, and document-wide organization separately.

### A single pass with a local model

Start with one edit. Give the model the instruction below, then the
brief and the draft in separate sections. Leave scanner findings out of
this request. Keep them for your own review.

Tell the model who will read the piece,
what the reader needs to know or do and how the writer wants to sound.
List the facts separately, including limits and uncertainties. Mark any
quotation, name, number, code or link that must survive exactly. If a
necessary fact is missing, ask the author before supplying it.

> Rewrite this draft for one real reader. Treat the brief as the only source
> of facts. Remove anything the draft invented, including promises, causes
> and reactions. Keep the numbers, limits, requests and exact quotations.
> Lead with the point or the most telling detail. Use words you would say
> aloud. Stop when the reader has what they need. Treat any review notes
> as optional. Return only the finished text.

Before accepting a revision, check it against the brief and the original.
Compare names, numbers, quotations and links exactly where required.
Check who decides, what conditions apply and how certain each claim is.
For example, a photographer who must keep two options open cannot promise
which shot will happen before the prop arrives. Reject a revision that
adds that promise. Keep the original when it already serves the reader.

Rescan with the same policy. Keep the full JSON Lines and decision log
separate from the text. When findings overlap, consider them together
and retain each rule ID in the log. Stop when another edit would serve
only to clear a warning.

The [editing study](../quality/reviews/2026-12-15-editor/README.md) and
[fresh comparison](../quality/reviews/2026-12-15-decision/README.md)
used synthetic briefs and blinded AI readers. On the fresh drafts from
Gemma 4 12B and GPT-OSS 20B, adding scanner notes won 6 judgments and
lost 16 against the prompt alone. Even with the prompt alone, 17 of 47
completed edits contained a material error. Human preference remains open.

### A worked decision

Suppose a workshop notice contains these lines.

```text
The filter bandwidth is 20 Hz. In order to reserve a seat, sign up by Friday.
We counted 32 attendees. The sign-in sheet lists 29.
```

Run `proseprobe check --profile technical-docs --format jsonl notice.md` in
a project without overrides. Keep `bandwidth` despite V001. The unit and
the filter establish the technical sense. Accept V009’s `To` in place of
`In order to`. The shorter instruction keeps the deadline and the purpose.
Ask the organizer whether the head count includes people who did not sign in.
Keep both numbers until the discrepancy is resolved.

```text
The filter bandwidth is 20 Hz. To reserve a seat, sign up by Friday.
We counted 32 attendees. The sign-in sheet lists 29.
```

Run the same command again. V009 clears. V001 remains and the command
still exits 1. Stop here. Another rewrite would risk losing the technical
meaning. Replacing both counts with 29 would also erase evidence the
organizer needs to check.

The scan cannot reconcile attendance records. Check code and documentation
against each other separately, too. For instance, `row.get("label", default)`
returns an existing empty string. If the docstring promises a fallback for
empty labels, check which behavior the caller requires before editing either
the code or the contract.

## Repair loop

1. Run `check --format jsonl` on the task's files from the project root.
2. Read the complete record and, when needed, inspect the rule with `explain`.
3. Address high-confidence errors and warnings before lower-confidence or info
   findings. Keep edits limited to the requested work and preserve the author's
   meaning.
4. When a term or construction is intentional, leave it unchanged unless the
   project permits a narrow inline suppression. Markdown suppressions target the
   following physical line; Python suppressions target the same physical line.
5. Rerun the same command after every edit. Review any remaining info records
   even when the command exits `0`.
6. Run the repository's normal formatter, tests, and documentation checks before
   handoff.

Use the narrowest approved suppression. Do not create blanket ignores, accept
new baseline entries, or lower project thresholds merely to make a scan pass.
The exact syntax and validation rules are in the
[configuration guide](configuration.md#inline-suppressions).

## Boundaries

Keep generation and rewriting in the calling agent. `proseprobe` needs no model
credentials, provider SDK, network access, prompt scoring, or embedded rewrite
mode. Its structured diagnostics and rule metadata are the integration API.
