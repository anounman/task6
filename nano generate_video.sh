#!/usr/bin/env bash
set -euo pipefail

if [[ -z "${GEMINI_API_KEY:-}" ]]; then
  echo "GEMINI_API_KEY is not set. Load it from the ignored .env file first." >&2
  exit 1
fi

python3.11 scripts/veo_smoke.py --list-only

