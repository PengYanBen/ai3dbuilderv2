#!/usr/bin/env bash
# Start the backend API (http://localhost:8000, docs at /docs)
set -e
cd "$(dirname "$0")/.."
exec uvicorn backend.main:app --host 127.0.0.1 --port "${PORT:-8000}" --reload
