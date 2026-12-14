# Release status and blockers

ProseProbe 0.1.0 remains unpublished.

## Candidate preparation on December 13, 2026

The [implementation review](quality/reviews/2026-12-13-improvements/README.md)
records the nine corrections and the limits of the editing comparison.
At `9e2102f`, 4,259 tests and both regression gates passed locally.
Offline wheel checks passed on Python 3.11, 3.12 and 3.13.
The [installation guide](README.md#after-publication) separates the planned
PyPI, pipx and tagged hook commands from the current source installation.

The GitHub environment still requires review by `johnmulder` and allows
only `v*` tags. It permits self-review and administrator bypass. The public
PyPI project endpoint returned 404 and no GitHub releases or tags existed
at this check. Repeat these checks at publication time. Only the private
PyPI account can confirm the pending publisher.

## Verified source preparation

The source preflight at `2fff536944bb91dff0d5012625b337b2f6979bba` completed
with a clean worktree matching remote `master`:

- `make check dogfood rule-quality rule-quality-regression nfr-check` passed:
  3,996 tests, 96.35% coverage against the 90% floor, and the existing curated
  mismatch sets unchanged at six for all rules and four for production.
- The [hosted CI matrix](https://github.com/johnmulder/proseprobe/actions/runs/39544639711)
  passed for that exact source on Python 3.11, 3.12, and 3.13, including the docs
  and build jobs.
- The wheel and source archive built, `twine check --strict` passed, four
  isolated-wheel command/import checks passed, and all ten packaged README URLs
  returned HTTP 200.
- [`LICENSE`](LICENSE) already names John Mulder as the 2026 copyright holder.
- GitHub's `pypi` environment requires review by `johnmulder` and permits only
  `v*` tags. The remote `release.yml` matches the reviewed workflow, uses that
  environment, and grants `id-token: write` for trusted publishing.

These results qualify the recorded source. They do not freeze a final release
candidate after subsequent documentation or metadata changes. No release tag,
GitHub publication, PyPI upload, or protected-environment approval was performed.
The private pending PyPI publisher has not been verified.

## Remaining release work

- [ ] When the release date is set, replace the `0.1.0` `Unreleased` marker in
  [the changelog](CHANGELOG.md) with the ISO date and add an empty `Unreleased`
  section. Review the notes against the final diff. Update the README status
  and installation guidance to match availability.
- [ ] Freeze that final clean commit and confirm `main` matches
  `origin/main`. Repeat the commit-sensitive local checks and require the
  complete hosted CI matrix for the same final commit:

  ```console
  git status --short --branch
  git rev-parse HEAD
  git rev-parse origin/main
  make check dogfood rule-quality rule-quality-regression nfr-check
  ```

- [ ] Build and strictly validate distributions from the final candidate.
  Inspect its packaged README and external documentation/license links, then
  install its wheel in a new virtual environment and run the command/import
  smoke checks:

  ```console
  make build
  twine check --strict dist/*
  proseprobe version
  proseprobe check --help
  python -m proseprobe version
  python -c 'import proseprobe'
  ```

- [ ] Verify the pending PyPI trusted publisher in the private PyPI account
  with these exact values, and confirm it matches the protected GitHub workflow
  and environment:

  | Field | Value |
  | --- | --- |
  | PyPI project | `proseprobe` |
  | GitHub owner | `johnmulder` |
  | Repository | `proseprobe` |
  | Workflow | `release.yml` |
  | Environment | `pypi` |

- [ ] Immediately before publication, confirm no local or remote `v0.1.0` tag
  or GitHub release exists and the PyPI JSON endpoint returns 404. A pending
  trusted publisher does not reserve the project name. Recheck the environment
  and workflow protections if their configuration has changed.

## Publication boundary

Do not create `v0.1.0` or publish a GitHub release before the remaining gates
pass for the audited commit. Publishing that GitHub release starts the PyPI
workflow. After the build, the GitHub attachment job and the protected PyPI
job can run in parallel. The environment review applies only to the PyPI job.
Approving it authorizes publication to PyPI.
