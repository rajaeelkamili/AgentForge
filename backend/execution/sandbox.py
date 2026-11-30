import os
import subprocess
import sys
from pathlib import Path

PYTHON = sys.executable

def docker_available() -> bool:
    try:
        r = subprocess.run(["docker", "info"], capture_output=True, text=True, timeout=10)
        return r.returncode == 0
    except Exception:
        return False

def run_in_docker(project_root: Path, test_files: list, timeout: int = 180) -> dict:
    # Mount project root into a python container and run pytest
    cmd = [
        "docker", "run", "--rm",
        "-v", f"{project_root}:/app",
        "-w", "/app",
        "-e", "DB_PATH=/app/test.db",
        "-e", "PYTHONPATH=/app",
        "python:3.12-slim",
        "sh", "-c",
        "pip install -q pytest fastapi httpx pydantic 2>/dev/null; python -m pytest -q " + " ".join(test_files),
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return {"exit_code": proc.returncode, "stdout": proc.stdout, "stderr": proc.stderr,
                "passed": proc.returncode == 0, "mode": "docker"}
    except subprocess.TimeoutExpired as e:
        return {"exit_code": -1, "stdout": e.stdout or "", "stderr": "TIMEOUT", "passed": False, "mode": "docker"}
    except Exception as e:
        return {"exit_code": -1, "stdout": "", "stderr": str(e), "passed": False, "mode": "docker"}

def run_local(project_root: Path, test_files: list, env: dict, timeout: int) -> dict:
    cmd = [PYTHON, "-m", "pytest", "-q"] + test_files
    try:
        proc = subprocess.run(cmd, cwd=str(project_root), capture_output=True, text=True, timeout=timeout, env=env)
        return {"exit_code": proc.returncode, "stdout": proc.stdout, "stderr": proc.stderr,
                "passed": proc.returncode == 0, "mode": "local"}
    except subprocess.TimeoutExpired as e:
        return {"exit_code": -1, "stdout": e.stdout or "", "stderr": "TIMEOUT", "passed": False, "mode": "local"}
    except Exception as e:
        return {"exit_code": -1, "stdout": "", "stderr": str(e), "passed": False, "mode": "local"}