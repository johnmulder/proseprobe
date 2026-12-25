#!/usr/bin/env bash
# Run from the repository root after building into an empty dist/ directory.
set -euo pipefail

# A valid archive can still be stale or belong to another revision.
python -I .github/check_dist.py
python -m twine check --strict dist/*.tar.gz dist/*.whl
sandbox=$(mktemp -d)
trap 'rm -rf "$sandbox"' EXIT
python -m venv "$sandbox"
bin="$sandbox/bin"
"$bin/python" -I -m pip install --no-index dist/*.whl
"$bin/python" -I -m pip check
unset PYTHONPATH
"$bin/proseprobe" version
"$bin/proseprobe" check --help > /dev/null
"$bin/python" -I -m proseprobe version
"$bin/python" -I -c 'import proseprobe'
