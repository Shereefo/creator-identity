#!/usr/bin/env bash
set -euo pipefail

# A missing test module must fail instead of silently discovering zero tests.
python3 -I -B tests/workflow/test_validation.py
