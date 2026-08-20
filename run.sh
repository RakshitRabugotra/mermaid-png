#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

uv sync --quiet
uv run playwright install chromium
exec uv run uvicorn app.main:app --reload --port 8000
