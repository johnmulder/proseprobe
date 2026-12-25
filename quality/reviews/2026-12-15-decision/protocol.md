# Step 9 development decision, frozen before generation

**December 15, 2026.** The user chose the development route in
[section 4 of the protocol](../2026-12-14-style/local-model-study.md#4-ask-readers-before-revealing-methods).
There are no independent human readers or permissioned user briefs in this
run. Do not open existing external holdouts or consume a future confirmation
sample. A favorable result warrants human testing only.

## One candidate

Use the original pre-correction build at `13b2f18` for B. Its package digest
is `4a2a19e6bc489604e81d3d4f85ae70ab5343f1dba3ff6891c3a4a1a1fb5a87c2`.
Use the corrected working tree for C, with package digest
`ad6cd742b63419b81cf18604cad32ffd176b3bc4f51a32d3838b4e40524da28a`.
Each digest covers the sorted mapping from relative Python source paths in
`src/proseprobe` to SHA-256 hashes using the benchmark's JSON digest.
The six changed modules contain the step 3 matching and step 4 advice
corrections. No change to the five named profiles. Use their full default
selections with no baseline. Keep all experimental rules and policy
changes from steps 5–7 out. The evidence so far does not justify enabling
them together. This test measures the six modules as one change.

Use the original brief-first prompt, then the draft, then optional raw
JSON Lines selected by the [step 8 renderer](../../../benchmarks/editor_notes.py).
Use the same selection and display procedure for B and C, with the two
questions per paragraph and 200-byte question budget determining eligible
groups. Send the complete selected records. Keep the full scan. P omits
all notes. D is the original. Reuse identical request digests once.
No revision loop. Rescan the exact output under both frozen builds.

## Design and deviations

- Draw 24 fresh, synthetic development briefs from two separate writing
  agents, four per genre across the six planned genres. Use two short and
  two longer requests per genre. The first two genres use general, notices
  use journalism, instructions use technical-docs, workplace notes use
  business and research summaries use academic. Check overlap with exposed
  examples before generating. Keep every assigned case regardless of findings.
- Separately use six new, authored challenges, one per genre, to exercise
  specific boundaries. They contribute no votes to the generated sample.
- Run Gemma 4 12B QAT Q4_0 and GPT-OSS 20B MXFP4 Q8 on the M3 Max with
  the [pilot settings](../2026-12-14-pilot/development.json). No installed
  3–8B alternative was identified. One seed (681), draft temperature 0.7,
  greedy editing, fresh contexts, 4,096 context tokens, 512 output tokens.
  Maximum 192 calls on generated material and 36 on supplied drafts.
  A single retry is allowed for transport failure only. Keep failed
  drafts and edits in their assigned denominators. No supplemental seeds.
- Use four fresh GPT-6 agents, two per model, to rank shuffled versions
  for audience, flow, specificity, cadence and tone. Allow ties. Lock ranks
  before the same readers see facts. Check each fact and material additions.
  Have separate blinded agents settle disputed facts. Keep original verdicts.
  Do not arbitrate preference. Two further agents each answer one question
  on a single anonymous revision per generated brief, without source notes.
  Balance P and C across the two slots and models within genre using the
  existing seeded assignment. Grade against the frozen answers without method labels.
  The separate challenges have just one brief per genre, so the seeded
  assignment uses the first model for all six secondary checks. Author
  acceptance, independent human reading time and human preference are unknown.

## Decision

Use [the original scoring rules](../2026-12-14-style/local-model-study.md#5-score-the-original-sample-and-decide).
Report C against P first, C against B second, P and C against D for context.
Average votes within source and resample whole groups 10,000 times with
seed 681. Keep identical texts tied, failures separate, and missing
comparisons in the conservative analysis. Report subgroup results without
selecting a winner by subgroup.

Apply the integrity, naturalness, upgrade and practical checks in order
as a development screen. Require no new material error or protected loss,
no higher error rate on either model, at least +0.10 net over P, positive
lower 95% limits over both P and B, no model-level reversal, positive
net over D on both models, no drop in comprehension and no extra failed
edits. Flag a per-model editing p90 over 30 seconds for investigation,
roughly twice the highest prompt-only p90 in step 8 to allow for longer
passages. Timings are descriptive on shared hardware. No scanner expansion
or release follows from this development run.
