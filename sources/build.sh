#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONHASHSEED=0
if [[ "${1:-}" == "--coverage" ]]; then
    shift
    exec python3 sources/build_coverage.py "$@"
fi
exec python3 sources/build.py "$@"
