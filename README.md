# AgentForge — Autonomous AI Engineering Platform

A multi-agent software engineering platform that transforms natural-language requirements into functional, tested, deployable applications.

## Features
- 7 specialized agents: Requirement, Architect, Backend/Frontend Developers, Tester, Debugger, Reviewer, Deployer
- Human-in-the-loop approval gates (spec, architecture, deploy)
- Real test execution in a sandbox (pytest) with debug loop
- Automatic code review (score + recommendations)
- Docker + CI generation
- Streamlit dashboard + FastAPI API
- Mock mode (no API key) and real LLM mode (OpenAI/Anthropic)

## Tech Stack
- Backend: FastAPI (Python)
- Orchestration: custom staged pipeline
- LLMs: OpenAI / Anthropic (pluggable)
- Code execution: subprocess sandbox
- Version control: Git
- Database: SQLite
- Frontend: Streamlit (custom themed)
- Testing: pytest
- Deployment: Docker + docker-compose + GitHub Actions

## Setup
```bash
python -m pip install -r requirements.txt
cp .env.example .env   # optional API keys
```

## Run
```bash
start.bat            # Windows
# or
python -m uvicorn backend.api.main:app --host 127.0.0.1 --port 8000
streamlit run frontend/app.py
```

## Tests
```bash
python -m pytest -q
```

## Docker
```bash
docker compose up --build
```