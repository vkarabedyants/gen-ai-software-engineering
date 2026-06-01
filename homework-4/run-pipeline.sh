#!/usr/bin/env bash
# Single-command entry point for the 4-agent pipeline (POSIX).
#   ./run-pipeline.sh            # offline check + tests (default)
#   ./run-pipeline.sh --live     # invoke Claude Code per stage
set -euo pipefail
cd "$(dirname "$0")"
exec python3 run_pipeline.py "$@"
