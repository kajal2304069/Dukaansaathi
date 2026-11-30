#!/usr/bin/env bash
# One-command start: installs deps, builds the UI if needed, runs everything on http://localhost:8000
set -e
cd "$(dirname "$0")"
[ -f backend/.env ] || cp backend/.env.example backend/.env
(cd backend && pip install -r requirements.txt)
[ -d frontend/dist ] || (cd frontend && npm install && npm run build)
cd backend && python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
