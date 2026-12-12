#!/usr/bin/env bash
set -uo pipefail

usage() {
    printf '%s\n' \
        'Usage: bash tools/validate.sh [--read-only] [--base REF]' \
        '  --read-only  Run tracking checks and skip project scripts.' \
        '  --base REF   Compare decision history with a local commit (default HEAD).' \
        '  --help       Show this help.' \
        'Exit codes: 0 passed, 1 failed, 2 invalid arguments or incomplete checks.'
}

read_only=false
base=HEAD
while (( $# )); do
    case "$1" in
        --read-only) read_only=true ;;
        --base)
            if [[ -z ${2:-} || $2 == -* ]]; then
                usage >&2
                exit 2
            fi
            base=$2
            shift
            ;;
        --help) usage; exit 0 ;;
        *) usage >&2; exit 2 ;;
    esac
    shift
done

for tool in python3 git; do
    if ! command -v "$tool" >/dev/null; then
        printf '[NOT RUN] Missing required tool: %s\nResult: INCOMPLETE\n' "$tool"
        exit 2
    fi
done

if ! python3 -I -B -c 'import sys; sys.exit(sys.version_info < (3, 9))'; then
    printf '[NOT RUN] Python 3.9 or newer is required\nResult: INCOMPLETE\n'
    exit 2
fi

script_dir=$(dirname "$0") || exit 2
cd "$script_dir/.." || exit 2
export LC_ALL=C
export PYTHONDONTWRITEBYTECODE=1 GIT_OPTIONAL_LOCKS=0 GIT_NO_LAZY_FETCH=1
printf 'Creator Identity | Workflow validation\n\n'

# Preserve incomplete results even if a later check passes or fails.
result=0
python3 -I -B tools/validate_workflow.py "$base" || result=$?
if [[ $read_only == true ]]; then
    printf '[SKIP] Project scripts (--read-only)\n'
else
    shopt -s nullglob
    found=false
    for check in tools/checks.d/*.sh; do
        found=true
        if bash "$check"; then
            printf '[PASS] %s\n' "$check"
        else
            status=$?
            case $status in
                2|126|127)
                    printf '[NOT RUN] %s (exit %s)\n' "$check" "$status"
                    result=2
                    ;;
                *)
                    printf '[FAIL] %s (exit %s)\n' "$check" "$status"
                    if (( result == 0 )); then result=1; fi
                    ;;
            esac
        fi
    done
    if [[ $found == false ]]; then
        printf '[NOT RUN] No project checks found in tools/checks.d/\n'
        result=2
    fi
fi

case $result in
    0) printf 'Result: PASSED\n' ;;
    1) printf 'Result: FAILED\n' ;;
    *) printf 'Result: INCOMPLETE\n'; exit 2 ;;
esac
exit "$result"
