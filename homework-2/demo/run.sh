#!/usr/bin/env bash
# Start the Intelligent Customer Support System on http://localhost:8000
set -e
cd "$(dirname "$0")/.."
python -m uvicorn src.main:app --reload --port 8000
