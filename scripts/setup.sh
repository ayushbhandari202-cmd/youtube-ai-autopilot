#!/usr/bin/env bash
set -e
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
[ -f .env ] || cp .env.example .env
echo "Now: add credentials.json (docs/GOOGLE_CLOUD_OAUTH.md), then run: yt-autopilot auth"
