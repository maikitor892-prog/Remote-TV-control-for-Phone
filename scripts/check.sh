#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/.."
.venv/bin/python -m pytest -q
(cd frontend && npm run build && npm test)
