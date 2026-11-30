import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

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
@app.middleware("http")
async def api_key_guard(request: Request, call_next):
    if API_KEY and request.url.path not in ("/health",):
        key = request.headers.get("x-api-key") or request.query_params.get("api_key")
        if key != API_KEY:
            return JSONResponse({"detail": "invalid or missing api key"}, status_code=401)
    return await call_next(request)

init_db()

class CreateProjectReq(BaseModel):
    name: str
    requirements: str

class ApprovalReq(BaseModel):
    gate: str
    approved: bool
    comment: Optional[str] = ""

@app.get("/health")
def health():
    return {"status": "ok"}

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