# Step 10 package verification

**December 15, 2026.** The installed wheel reproduced the frozen candidate
on every saved scan. The [step 9 decision](../2026-12-15-decision/README.md)
supports keeping the matching and advice corrections for accuracy. It found
no reason to add rules to the scanner or change the five profiles.

For a local model, use the [tested prompt](../../../docs/agent-integration.md#a-single-pass-with-a-local-model)
with the brief and draft. Check the revision against the source. Review
scanner findings separately. In the development study, only one generated
draft received different notes from the two scanner builds. Independent
human preference and author acceptance remain unknown.

## Scope of the change

- Retain the [matching corrections](../../../tests/test_rules/test_mapped_phrases.py)
  and [advice safeguards](../../../tests/test_rules/test_advice_safety.py)
  already present in candidate C. All 31 installed Python modules matched
  the candidate source bytes.
- Keep the [experimental checks](../2026-12-15-decision/families.md)
  outside the package. Metadata for all 102 rules, effective profile
  settings and selections match the original build and C. No new IDs, defaults,
  thresholds, dependencies or output fields. The skill and plugin copies
  remain identical.
- Preserve the curated labels, regression ledgers and existing baseline.
  A changed message can make a version 1 entry stale. Use
  [baseline summary](../../../docs/configuration.md#baseline-lifecycle)
  to review differences without writing.
- Record the changes in the [changelog](../../../CHANGELOG.md). With no
  rule addition or configuration format change, the unreleased version
  stays at 0.1.0 under the [version policy](../../../SPEC.md#10-versioning).
  No publication or external holdout review took place.

## Installed CLI replay

The [verification script](replay.py) ran the installed console script
with the wheel environment's isolated Python interpreter. Compared with
the source checkout, the working directory, import paths and installation
metadata changed. The [receipt](receipt.json) identifies the installed
package together with the same development evaluator used in the
[freeze](../2026-12-15-decision/freeze.json). Only the scanner ships
in the wheel. The evaluator and study materials stay in the repository.

| Input | Draft scans | Distinct edit requests | Completed edit scans | Failed requests |
| --- | ---: | ---: | ---: | ---: |
| 24 briefs on two models | 48 | 60 | 59 | 1 |
| Six authored challenges on two models | 12 | 28 | 28 | 0 |

All 147 scans matched the saved candidate records, including source
hashes, flags, exit status, standard output and standard error. Only
elapsed time was excluded. We rebuilt the candidate notes from those
scans, used the original stored scans for the historical control and
checked all 88 distinct editing requests against the saved inputs.
The shared GPT-OSS request on T01 still counts as a length failure.
We verified the saved answers without running either model again.

We scored the original readings and rulings again and reproduced the
[step 9 results](../2026-12-15-decision/results.json) byte for byte.
In separate checks the script rejected an altered implementation digest
and an extra word in the model's notes.

## Local checks

Python 3.12 and 3.13 each passed all 4,717 tests. Python 3.11 passed
4,716 and skipped one test for newer type syntax. Coverage ranged from
96.59% to 96.64%. Strict typing, lint, documentation, merge and performance
checks passed. Both regression gates retained the exact known mismatches,
six across all rules and four in production. The general and technical
documentation quality reports matched step 9.

Startup took 56.8 ms. Peak memory was 25.7 MB for 10,000 files.
We compared five scans per build on the same 71 files in `quality/corpus`
using `technical-docs`. The following medians are in milliseconds.

| Scan | Original build | Candidate |
| --- | ---: | ---: |
| In memory, warm | 271.72 | 280.68 |
| In memory, parser caches cleared | 273.43 | 285.42 |
| Directory, warm | 290.50 | 305.12 |
| Directory, parser caches cleared | 292.35 | 305.59 |
| New CLI process | 391.33 | 402.72 |

The candidate ran about 3–5% slower on these workloads. Timing depends on
machine load. The project tracks throughput without a fixed release limit.
Two independent local builds produced identical wheels with SHA-256
`fbd2dc41e8b5ae991588c095c2d6512a6aa26c257944cf3c83df2626506f6b8a`.

## Reproduction

Run the [public tests](../../../tests/test_decision.py) with
`rtk proxy .venv/bin/python -m pytest tests/test_decision.py`. They use
the public briefs and the prompt in the guide. CI needs no model or
private readings.

For a full replay, use the original private run including its
`answers` directory. From the project root, choose a fresh output
directory. The example uses a POSIX environment with Hatchling, the
Python build frontend and uv available locally.

```sh
rtk proxy .venv/bin/python -m build --wheel --no-isolation --outdir .cache/rebuild/dist
rtk proxy .venv/bin/python -m venv --without-pip .cache/rebuild/wheel
rtk proxy uv pip install --offline --no-deps --no-cache --link-mode copy --python .cache/rebuild/wheel/bin/python .cache/rebuild/dist/proseprobe-0.1.0-py3-none-any.whl
rtk proxy env PYTHONPATH=. .venv/bin/python quality/reviews/2026-12-15-migration/replay.py .cache/decision-1215 .cache/rebuild/wheel > .cache/rebuild/receipt.json
rtk proxy cmp quality/reviews/2026-12-15-migration/receipt.json .cache/rebuild/receipt.json
rtk proxy env PYTHONPATH=. .venv/bin/python quality/reviews/2026-12-15-decision/report.py .cache/decision-1215 .cache/rebuild/results.json
rtk proxy cmp quality/reviews/2026-12-15-decision/results.json .cache/rebuild/results.json
```
