import os
import subprocess
import sys
import tempfile
from pathlib import Path

from backend.config import EXEC_TIMEOUT, GENERATED_DIR

PYTHON = sys.executable

def materialize(project_id: str, code_files: dict, tests: dict) -> Path:
    root = GENERATED_DIR / project_id
    root.mkdir(parents=True, exist_ok=True)
    for rel, content in {**code_files, **tests}.items():
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    return root

def run_tests(project_id: str, code_files: dict, tests: dict) -> dict:
    root = materialize(project_id, code_files, tests)
    test_files_rel = list(tests.keys())
    env = dict(os.environ)
    env["DB_PATH"] = str(root / "test.db")
    env["PYTHONPATH"] = str(root) + os.pathsep + env.get("PYTHONPATH", "")
    from backend.execution.sandbox import docker_available, run_in_docker, run_local
    if os.getenv("DOCKER_SANDBOX", "0") == "1" and docker_available():
        res = run_in_docker(root, test_files_rel, EXEC_TIMEOUT)
    else:
        res = run_local(root, test_files_rel, env, EXEC_TIMEOUT)
    res["root"] = str(root)
    return res

def run_shell(project_id: str, cmd: list, timeout=60) -> dict:
    root = GENERATED_DIR / project_id
    try:
        proc = subprocess.run(cmd, cwd=str(root), capture_output=True, text=True, timeout=timeout)
        return {"exit_code": proc.returncode, "stdout": proc.stdout, "stderr": proc.stderr}
    except Exception as e:
        return {"exit_code": -1, "stdout": "", "stderr": str(e)}