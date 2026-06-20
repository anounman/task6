#!/usr/bin/env python3
"""Read-only Gemini/Veo capability smoke test. It never starts paid generation."""

from __future__ import annotations

import argparse
import os

from google import genai


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--list-only", action="store_true", default=True)
    parser.parse_args()
    key = os.environ.get("GEMINI_API_KEY", "")
    if not key:
        raise SystemExit("GEMINI_API_KEY is not set")
    client = genai.Client(api_key=key)
    names = sorted(model.name for model in client.models.list() if "veo" in model.name.lower())
    print(f"Visible Veo models: {len(names)}")
    for name in names:
        print(name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

