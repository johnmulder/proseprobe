# ProseProbe implementation review, December 13, 2026

**All nine reported failures have regression coverage and pass locally.**
The test suite grew from 4,036 to 4,259 passing tests. The release checklist
remains open. In a small agent comparison, assisted editing showed no clear
advantage. A clean scan still leaves factual and editorial questions.

## What changed

Work on `codex/proseprobe-correctness` began at `a6cec06`.
The [starting record](before.json) lists the original working state, policies
and evaluation hashes. We kept the original evaluation and handoff outside
these commits. No baseline, annotation, policy ledger or corpus was updated.

The table identifies the work for each plan item. The
[verification record](verification.json) gives full implementation SHAs,
test paths, exit codes, timings and replays. Each behavior checkpoint passed
`make check` and `make rule-quality-regression`. For CLI and public documentation
changes we also ran the documentation audit, specification checks and the
project's own prose scan. Early failure counts below describe focused runs
against the previous behavior. The runs overlap.

| Item | Local commits | Evidence and review |
| --- | --- | --- |
| 01 | `16681d6` | Replayed 29 stdin cases, 80 exception positions and 50 pilot scans exactly. Recorded the workload and four policies. |
| 02 | `1f31f90`, `cdf40d6` | 30 initial failures and four more in independent review. Markdown and MDX now retain V002 at 5:1 and V001 at 7:1 after fenced XML. Backticks in raw HTML no longer create a false M007. Checked parser and markup tests. |
| 03 | `d97a25e`, `a42084d`, `193d055` | Nine initial vocabulary failures. Tested inline code, destinations, Python assignments, inflections and whole words. Extended the checks to other phrase rules. Review caught two more masked participle cases. Reviewed the rule reference. |
| 04 | `0d32471` | Seven failing baseline cases. The U+2028 probe now stores `delve`. Replacing it with `Meticulous` yields one new and one stale entry. Verified the read-only summary example. |
| 05 | `df1d82c` | 17 failures with edited, missing, denied or invalid source. Rereads verify digests of scanned text. Errors identify the file and preserve the previous baseline. Repeated the memory check. |
| 06 | `ed66e03` | 15 failing coordinate cases. Exercised raw hashes, physical lines, paired scores, regression identities and review contexts. Checked the quality guide. |
| 07 | `27b8a2b`, `e03dcf5` | Four initial failures. Discovery finds `docs.md/a.md` and skips directory matches. Review added inaccessible and dangling link tests. |
| 08 | `d379bcd`, `e03dcf5` | Nine initial failures. Watch preserves the root for `/draft.md` and retries failed batches. Live subprocess tests recovered the pending warning after fixing only the bad file. Direct SIGINT exited 0. |
| 09 | `59c4f02`, `e03dcf5` | 13 initial failures. Invalid configuration exits 2 and unreadable UTF-8 exits 3, including stdin. Independent review added invalid glob, path and blank vocabulary cases. Checked all output formats and the configuration guide. |
| 10 | `48fc558` | Two display failures. Checked normalized vocabulary and thresholds, including allowed `delve` and `rule_of_three=42`. Baselines still require separate selection. |
| 11 | `96b2cbd`, `e03dcf5` | Generated boundaries, Unicode, wrapped ranges, shared IDs and serial versus parallel output. All four option sets were stable over seven hash seeds and alternating path orders. One set differs from the starting bytes due to suggestion casing. |
| 12 | `c75f2ec` | Froze [15 sources](sources.json), intent, protected details, SHA-256 hashes and independent inventories. Three cases per profile, ten available during development and five kept separate. |
| 13 | `7e4abfc`, `04b84de` | 12 initial failures. Internal apostrophes no longer trigger T004. Review added genuine mixed quotes next to punctuation. Checked the documented pairing limits. |
| 14 | `14009d4`, `04b84de` | 22 initial failures. Checked case, inflections, choices, repeated terms, wrapping, quoted speech, technical phrases and both baseline versions. Review caught name, article and auxiliary conflicts. A failing control caught the consonant sound in `unanimous`. |
| 15 | `2476ca1` | [19 comparisons](experiments.json) across 71 runs. Reviewed overlapping records, simulated filters, missed positives and extra prompts. Retained detection policy. |
| 16 | `9eb4f30` | [Editing study](study.json) with separate blind text and question ratings, disclosure of one earlier draft, post-ranking review and rescans. |
| 17 | `52cfd1a`, `055ef4a` | 185 focused tests. Reviewed README, SPEC, configuration, rule, agent and quality guides, changelog, hook and both identical skill copies. Verified 42 CLI invocations, 16 TOML blocks, test paths and local links. A second reader reproduced the examples and live watch retries. |
| 18 | `a12c048` | Recorded gates, package tests and exact policy comparisons. The first package inspection misdecoded the README with an email parser. The actual UTF-8 metadata body matched the README. Strict Twine checks passed on both builds. |
| 19 | This report | Reviewed claims against the linked records. The external run log records the report commit and the final rerun, avoiding a self-referential SHA. |

All nine original cases map to items 02, 03, 04, 07, 08, 09, 10 and 13.
Item 03 covers both crossing masked text and matching `situate` inside longer
words. Of 29 stdin replays, 13 outputs changed. All 80 exception positions
were preserved. Of 50 historical pilot scans, 17 outputs changed. Five scans
of the museum passage lost an apostrophe false alarm. The remaining changes
were to advice. No one re-edited the historical pilot.

## Editorial evidence

The development experiments used constructed examples. Each of ten
candidate exemptions removed an extra prompt and lost a wanted one. A
figurative weaving detector would recover one positive and add one extra.
The simulated fast-paced opener and explicit G039 each recovered two
positives at a cost of one extra prompt. Only `technical-docs` selected
V016 among the five profiles. It caught one absolute claim and also flagged
an idiom. The comparison kept the four raw records from V001/V004 and
G009/V002 and counted two shared decisions. These paired challenges do
not estimate prevalence.

The editing candidate was frozen at `2476ca1`. Each editor made eight
localized edits. The ordinary editor asked one question and the assisted
editor asked four. No submission exceeded the budget. There were two original
diagnostics. Both readers kept the dictionary term `key` in `labels.py`.
One called the prompt intentional and the other called it incorrect. It had
no suggested replacement. Both rated V009's `If` helpful in the later Python
case. Both editors made that change. Neither reader identified damage to
protected meaning. Both editors missed the possible `account_id` precondition,
the buffered-stream assumption and whether a head count or a list was due.

| Comparison | Reader one | Reader two |
| --- | --- | --- |
| Development prose, nine final pairs | 9 ties | 9 ties |
| Later prose, five final pairs | 5 ties | 5 ties |
| Development questions, ten pairs | 2 assisted, 7 ties, 1 ordinary | 1 assisted, 7 ties, 2 ordinary |
| Later questions, five pairs | 5 ties | 5 ties |

Both readers preferred each arm to the original on four of the nine
development cases and two of the five later cases. The rest tied.
Identical alternatives count as ties. The question ratings include the
option of asking nothing.

**One packet timing error affected `recall.md`.** The first packet included
an assisted draft captured about four seconds before the editor finished.
Both readers preferred the ordinary edit to that draft. The primary prose
table excludes the pair. The study retains the earlier draft, diff, scan and
ratings. Two fresh readers separately compared the previously unranked final
trio. One preferred ordinary editing and one tied the edits. Both preferred
either edit to the original causal claim. No editor repeated the task.

The later punctuation and advice fixes came from independent review of
separate examples. All 15 source scans and 30 final revision scans reproduced
the frozen JSON Lines and exits exactly. No human outcomes were measured.

## Engineering checks and limits

The measurements below used `52cfd1a`, with the same runtime source tree
as the subsequent specification clarification. Local checks included
`make check`, `make merge-check rule-quality nfr-check` and four JSON reports.
The two default gates matched every known mismatch exactly. Neither gained
nor resolved a mismatch. The two named profiles are additional measurements.

| Policy | True positives | False positives | False negatives | Correct full spans among scored spans |
| --- | ---: | ---: | ---: | ---: |
| All rules | 366 | 6 | 0 | 64/64 |
| Production | 106 | 4 | 0 | 8/8 |
| General | 147 | 4 | 5 | 17/17 |
| Technical docs | 292 | 5 | 0 | 41/41 |

The five general-profile misses were already present. All were V001.
Complete-span scores cover only the annotated subset. Quotation boundaries
remain heuristic, especially with plural possessives, nested or unmatched
marks and paragraph breaks. A name-like heading can lose a suggestion.
Check the sentence, facts, intended behavior and source quotations separately.

| Local measure | Start | Candidate |
| --- | ---: | ---: |
| Startup | 52.1 ms | 53.0 ms |
| Peak memory for 10,000 files | 24.7 MiB | 25.7 MiB |
| Reviewed directory, parser cache cleared | 285.81 ms | 287.71 ms |
| Reviewed cold CLI | 371.68 ms | 382.89 ms |
| 100 KiB Markdown stress case | 536.73 ms | 566.70 ms |

Coverage reached 96.61% against the 90% floor. Startup and peak memory
stayed below 100 ms and 100 MiB. The memory probe labels binary mebibytes
as MB. The two reviewed scans used the same 71
files, 79 selected rules and 188 findings. Directory time rose 0.7% and
CLI time rose 3.0% in these five-sample medians. Profiling the Markdown
stress case showed six passes to locate quoted words and extra source checks.
These cost time. The small timing sample cannot isolate their contribution
to total scan time.

The package check compared each tracked file against a temporary Git archive,
built a wheel and source distribution there, checked package contents and
verified README URLs against the checkout where applicable. It checked
structure and local targets only. Offline wheel installs used isolated
Python 3.11.15, 3.12.16 and 3.13.18 environments. Each passed import-location,
version, help, clean input, V001 warning, repaired masking and invalid-input
checks. The full development suite used Python 3.13.18.

**Publication remains pending.** No push or pull-request jobs were found
for the tested local SHA. The [release checklist](../../../RELEASE_BLOCKERS.md)
still requires release documentation, a final main-branch commit with hosted
CI, release-specific packaging, publisher and protection verification and
prepublication availability checks. No push, tag, upload or release took place.
