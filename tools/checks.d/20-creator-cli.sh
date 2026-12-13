#!/usr/bin/env bash
set -uo pipefail

unset PYTHONHOME PYTHONPATH
python=.venv/bin/python
ruff=.venv/bin/ruff
if [[ ! -x $python || ! -x $ruff ]] ||
    ! "$python" -I -B -c 'import sys, pydantic; sys.exit(sys.version_info[:2] != (3, 12))'; then
    echo 'Creator CLI checks need the Python 3.12 .venv and locked packages. See README.md.'
    exit 2
fi

if [[ ! -f tests/cli/test_cli.py || ! -f tests/cli/test_draft.py ]]; then
    echo 'Missing required CLI test module.'
    exit 1
fi

result=0
"$python" -B -m unittest discover -s tests/cli || result=1
"$ruff" check --no-cache creator_identity tests/cli || result=1
"$ruff" format --check --no-cache creator_identity tests/cli || result=1
exit "$result"
