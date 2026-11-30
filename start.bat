@echo off
cd /d %~dp0
if not exist backend\.env copy backend\.env.example backend\.env
cd backend
pip install -r requirements.txt
cd ..
if not exist frontend\dist ( cd frontend && npm install && npm run build && cd .. )
cd backend
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
