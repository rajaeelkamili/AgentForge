@echo off
title AgentForge
start "agentforge-backend" cmd /k "python -m uvicorn backend.api.main:app --host 127.0.0.1 --port 8000"
timeout /t 3 /nobreak >nul
start "agentforge-frontend" cmd /k "streamlit run frontend/app.py"
echo AgentForge started. Open http://localhost:8501