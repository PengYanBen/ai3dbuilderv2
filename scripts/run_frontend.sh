#!/usr/bin/env bash
# Start the frontend dev server (http://localhost:3000)
set -e
cd "$(dirname "$0")/../frontend"
if [ ! -d node_modules ]; then npm install; fi
exec npm run dev
