# Release status and blockers

ProseProbe 0.1.0 remains unpublished.

## Earlier evidence

The [December 13 implementation review](quality/reviews/2026-12-13-improvements/README.md)
records nine corrections and the limits of the editing comparison.
At `9e2102f`, 4,259 tests and both regression gates passed locally.
Offline wheel checks passed on Python 3.11, 3.12 and 3.13.
The earlier [hosted CI matrix](https://github.com/johnmulder/proseprobe/actions/runs/39544639711)
covers `2fff536944bb91dff0d5012625b337b2f6979bba` only.
Repeat the checks on the final candidate.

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

- [ ] Build from a clean checkout with an active development environment
  and an empty `dist/`. Run the same [distribution checks](.github/check-dist.sh)
  as CI and the release workflow. They run Twine in strict mode, install
  the wheel offline in a fresh environment and test both CLI entry points
  and the package import. Inspect the packaged README and check its
  external documentation and license links separately.

  ```console
  python -m pip install twine
  python -m build
  bash .github/check-dist.sh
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
  trusted publisher does not reserve the project name.
- [ ] Confirm that GitHub still limits the `pypi` environment to `v*` tags and
  requires review by `johnmulder`. The December 13 check found that self-review
  and administrator bypass were both allowed. Review the
  [release workflow](.github/workflows/release.yml) at the final commit.

## Publication boundary

Do not create `v0.1.0` or publish a GitHub release before the remaining gates
pass for the audited commit. Publishing that GitHub release starts the PyPI
workflow. After the build, the GitHub attachment job and the protected PyPI
job can run in parallel. The environment review applies only to the PyPI job.
Approving it authorizes publication to PyPI.
