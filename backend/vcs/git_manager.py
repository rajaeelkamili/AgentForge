import os
import subprocess
from pathlib import Path

def _run(cwd, args):
    return subprocess.run(["git"] + args, cwd=str(cwd), capture_output=True, text=True)

def init_repo(project_root: Path):
    if not (project_root / ".git").exists():
        _run(project_root, ["init"])
        _run(project_root, ["config", "user.email", "platform@local"])
        _run(project_root, ["config", "user.name", "AI Platform"])
    return True

def commit_all(project_root: Path, message: str):
    init_repo(project_root)
    _run(project_root, ["add", "-A"])
    r = _run(project_root, ["commit", "-m", message])
    return r.returncode == 0, r.stdout + r.stderr