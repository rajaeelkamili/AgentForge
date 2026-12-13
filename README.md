# AgentForge — Autonomous AI Engineering Platform

[![CI](https://github.com/rajaeelkamili/AgentForge/actions/workflows/ci.yml/badge.svg)](https://github.com/rajaeelkamili/AgentForge/actions/workflows/ci.yml) [![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

> **Status: work in progress.** The pipeline runs end to end in mock mode (no API key needed) and is covered by a small test suite. Generated code is not executed in an isolated sandbox yet, so run it only on a machine you trust.

![Python](https://img.shields.io/badge/Python-3.12-blue?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688?logo=fastapi&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-1.30+-FF4B4B?logo=streamlit&logoColor=white)
![Tests](https://img.shields.io/badge/Tests-pytest-green?logo=pytest&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-ready-2496ED?logo=docker&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-yellow)

A multi-agent software engineering platform that transforms natural-language requirements into functional, tested, deployable applications.

## Architecture

```mermaid
flowchart LR
    U[User Requirements] --> R[Requirement Agent]
    R --> A[Architect Agent]
    A --> D[Dev Agents<br/>Backend + Frontend]
    D --> T[Testing Agent]
    T -->|fail| DBG[Debugging Agent]
    DBG --> T
    T -->|pass| SEC[Security Agent]
    SEC --> RV[Code Review Agent]
    RV -->|approve| DEP[Deployment Agent]
    DEP --> OUT[Docker + CI + Git]
    R -. HITL .-> H[Human Approval Gates]
    A -. HITL .-> H
    RV -. HITL .-> H
```

## Dashboard Preview

> Run `streamlit run frontend/app.py` and open http://localhost:8501 to see the live dark-themed dashboard with status cards, approval gates, and artifact viewers.

## Features
- 10 specialized agents: Requirement, Architect, Developer, Tester, Debugger, Reviewer, Security, Performance, Documenter, Deployer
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

## Optional: PostgreSQL
```bash
DATABASE_URL=postgres://user:pass@localhost:5432/agentforge python -m uvicorn backend.api.main:app
```

## Monitoring (Prometheus + Grafana)
```bash
docker compose -f docker-compose.monitoring.yml up -d
# Prometheus: http://localhost:9090  Grafana: http://localhost:3000 (admin/admin)
```

## Kubernetes
```bash
kubectl apply -f k8s/
```

## React Platform UI (alternative to Streamlit)
```bash
cd frontend-platform
# Local (requires no Windows Application Control restriction):
npm install && npm run dev   # http://localhost:5173
# Or via Docker (bypasses Windows restriction):
docker build -t agentforge-frontend . && docker run -p 5174:5173 -e VITE_API_TARGET=http://host.docker.internal:8000 agentforge-frontend
```