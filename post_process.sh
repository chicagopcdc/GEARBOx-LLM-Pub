#!/usr/bin/env bash
# Merge a run's IC and EC JSON outputs into one CSV.
# Usage: ./post_process.sh <IC_run.json> [--ec <EC_run.json>] [-o <output.csv>]
#        ./post_process.sh --all <dir> [-o <output.csv>]
# Example: ./post_process.sh output/multi_run/NCT04915612_IC_run_1_20261117_134421.json
#          ./post_process.sh --all output/multi_run
# Relative paths are resolved from the directory you run the script in.

set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [[ $# -eq 0 ]]; then
  echo "Usage: $0 <IC_run.json> [--ec <EC_run.json>] [-o <output.csv>]" >&2
  echo "       $0 --all <dir> [-o <output.csv>]" >&2
  exit 1
fi

if [[ -n "${VIRTUAL_ENV:-}" && -x "${VIRTUAL_ENV:-}/bin/python" ]]; then
  PYTHON="$VIRTUAL_ENV/bin/python"
elif [[ -x "$ROOT/.venv/bin/python" ]]; then
  PYTHON="$ROOT/.venv/bin/python"
elif [[ -x "$ROOT/venv/bin/python" ]]; then
  PYTHON="$ROOT/venv/bin/python"
else
  PYTHON=python3
fi

exec "$PYTHON" "$ROOT/src/post_process.py" "$@"
