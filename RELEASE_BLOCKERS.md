# Release status and blockers

ProseProbe 0.1.0 remains unpublished.

## Candidate evidence

The [December 25 run](https://github.com/johnmulder/proseprobe/actions/runs/51849460942)
passed all eight jobs at `aec409b`, including Python 3.11–3.13, the curated
quality checks and an isolated wheel install. Locally, 5,017 tests
passed with 96.69% coverage. On an Apple Silicon Mac with Python 3.13.18,
startup took 78.9 ms and the memory probe checked all 10,000 files with
25.7 MB peak traced memory. These measurements depend on the host.

The [editing study](quality/local-editing.md) used an earlier scanner.
Human assessments of suggestion quality remain open.

On December 25, GitHub restricted the `pypi` environment to `v*` tags and
required review by `johnmulder`. Self-review and administrator bypass were
allowed. The PyPI project endpoint returned 404. The repository had no
`v0.1.0` tag or release. Repeat these checks immediately before publication.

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
  as CI and the release workflow. They compare each archive with the
  candidate, run Twine in strict mode and test the installed CLI offline.
  Check the packaged README’s documentation and license links separately.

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
  requires review by `johnmulder`. Review the
  [release workflow](.github/workflows/release.yml) at the final commit.

## Publication boundary

Do not create `v0.1.0` or publish a GitHub release before the remaining gates
pass for the audited commit. Publishing that GitHub release starts the PyPI
workflow. After the build, the GitHub attachment job and the protected PyPI
job can run in parallel. The environment review applies only to the PyPI job.
Approving it authorizes publication to PyPI.
