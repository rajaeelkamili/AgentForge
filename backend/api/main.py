import asyncio
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from fastapi import WebSocket, WebSocketDisconnect

import jwt
from fastapi import Request
from fastapi.responses import JSONResponse

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List

from backend.db.database import init_db, create_project, load_state, save_state, list_projects, log_event, get_events
from backend.orchestrator.state import new_state, new_project_id
from backend.orchestrator.pipeline import run_pipeline, approve_gate, reject_gate

app = FastAPI(title="Autonomous AI Engineering Platform")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

API_KEY = os.getenv("API_KEY", "")
JWT_SECRET = os.getenv("JWT_SECRET", "")
JWT_USER = os.getenv("JWT_USER", "admin")
JWT_PASS = os.getenv("JWT_PASS", "admin")

def _make_token(user: str) -> str:
    return jwt.encode({"sub": user}, JWT_SECRET, algorithm="HS256")

@app.post("/auth/login")
def login(payload: dict):
    if not JWT_SECRET:
        return {"token": None, "auth_disabled": True}
    if payload.get("username") == JWT_USER and payload.get("password") == JWT_PASS:
        return {"token": _make_token(payload["username"])}
    return JSONResponse({"detail": "invalid credentials"}, status_code=401)

@app.middleware("http")
async def api_key_guard(request: Request, call_next):
    if request.url.path in ("/health", "/auth/login"):
        return await call_next(request)
    if not (API_KEY or JWT_SECRET):
        return await call_next(request)
    # accept either
    ok = False
    if API_KEY:
        key = request.headers.get("x-api-key") or request.query_params.get("api_key")
        if key == API_KEY:
            ok = True
    if (not ok) and JWT_SECRET:
        auth = request.headers.get("authorization", "")
        if auth.startswith("Bearer "):
            try:
                jwt.decode(auth[7:], JWT_SECRET, algorithms=["HS256"])
                ok = True
            except Exception:
                ok = False
    if not ok:
        return JSONResponse({"detail": "invalid or missing credentials"}, status_code=401)
    return await call_next(request)

init_db()

class CreateProjectReq(BaseModel):
    name: str
    requirements: str

class ApprovalReq(BaseModel):
    gate: str
    approved: bool
    comment: Optional[str] = ""

_RATE = {}
@app.middleware("http")
async def rate_limit(request: Request, call_next):
    import time
    if request.url.path in ("/health", "/metrics"):
        return await call_next(request)
    ip = request.client.host if request.client else "unknown"
    now = time.time()
    window = _RATE.setdefault(ip, [])
    window[:] = [t for t in window if now - t < 60]
    if len(window) >= 120:
        return JSONResponse({"detail": "rate limit exceeded"}, status_code=429)
    window.append(now)
    return await call_next(request)

@app.websocket("/ws/projects/{pid}")
async def ws_project(websocket: WebSocket, pid: str):
    await websocket.accept()
    last_id = 0
    try:
        while True:
            evs = get_events(pid, last_id)
            for e in evs:
                await websocket.send_json(e)
                last_id = e["id"]
            st = load_state(pid)
            await websocket.send_json({"type": "status", "status": st.get("status"), "stage": st.get("stage"), "gate": st.get("pending_gate")})
            await asyncio.sleep(1)
    except WebSocketDisconnect:
        pass
    except Exception:
        try:
            await websocket.close()
        except Exception:
            pass

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/metrics")
def metrics():
    from backend.db.database import list_projects
    try:
        n = len(list_projects())
    except Exception:
        n = 0
    body = (
        "# HELP agentforge_projects_total Total projects\n"
        "# TYPE agentforge_projects_total gauge\n"
        f"agentforge_projects_total {n}\n"
    )
    from fastapi.responses import PlainTextResponse
    return PlainTextResponse(body, media_type="text/plain")

@app.post("/projects")
def create_project_ep(req: CreateProjectReq, bg: BackgroundTasks):
    pid = new_project_id()
    create_project(pid, req.name, req.requirements)
    st = new_state(pid, req.name, req.requirements)
    save_state(pid, st)
    log_event(pid, "info", "Project created.")
    # run in background until first gate
    bg.add_task(_run_bg, pid)
    return {"project_id": pid, "status": "started"}

def _run_bg(pid):
    st = load_state(pid)
    run_pipeline(st)
    save_state(pid, st)

@app.get("/projects")
def list_projects_ep():
    return list_projects()

@app.get("/projects/{pid}")
def get_project(pid: str):
    st = load_state(pid)
    if not st:
        raise HTTPException(404, "not found")
    return st

@app.get("/projects/{pid}/events")
def events(pid: str, after: int = 0):
    return get_events(pid, after)

@app.post("/projects/{pid}/approve")
def approve(pid: str, req: ApprovalReq, bg: BackgroundTasks):
    st = load_state(pid)
    if not st:
        raise HTTPException(404, "not found")
    if req.approved:
        approve_gate(st, req.gate, req.comment or "")
    else:
        reject_gate(st, req.gate, req.comment or "")
    save_state(pid, st)
    if req.approved and st.get("status") == "running":
        bg.add_task(_run_bg, pid)
    return st

@app.get("/projects/{pid}/files")
def files(pid: str):
    st = load_state(pid)
    if not st:
        raise HTTPException(404, "not found")
    return {"code_files": st.get("code_files", {}), "tests": st.get("tests", {})}

@app.get("/projects/{pid}/file")
def file(pid: str, path: str):
    st = load_state(pid)
    if not st:
        raise HTTPException(404, "not found")
    content = st.get("code_files", {}).get(path) or st.get("tests", {}).get(path)
    if content is None:
        raise HTTPException(404, "file not found")
    return {"path": path, "content": content}

@app.post("/projects/{pid}/rerun_tests")
def rerun(pid: str):
    from backend.execution.runner import run_tests
    st = load_state(pid)
    if not st:
        raise HTTPException(404, "not found")
    res = run_tests(pid, st.get("code_files", {}), st.get("tests", {}))
    st["test_results"] = res
    save_state(pid, st)
    return res