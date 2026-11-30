import uuid
from typing import Any, Dict, List

STAGES = ["init", "requirements", "architecture", "development", "testing", "debugging", "review", "deployment", "done"]

GATES = {
    "requirements": "spec_approval",
    "architecture": "arch_approval",
    "review": "deploy_approval",
}

def new_state(project_id: str, name: str, requirements: str) -> Dict[str, Any]:
    return {
        "project_id": project_id,
        "name": name,
        "requirements": requirements,
        "status": "running",          # running | awaiting_approval | completed | failed | rejected
        "stage": "init",
        "spec": None,
        "architecture": None,
        "code_files": {},             # path -> content
        "tests": {},                  # path -> content
        "test_results": None,
        "debug_history": [],
        "review": None,
        "security": None,
        "performance": None,
        "deployment": {},
        "approvals": {},              # gate -> {status, comment}
        "pending_gate": None,
        "iteration": 0,
        "max_iterations": 3,
        "events": [],
        "error": None,
    }

def new_project_id() -> str:
    return "proj_" + uuid.uuid4().hex[:10]