import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# force mock mode
os.environ.setdefault("OPENAI_API_KEY", "")
os.environ.setdefault("ANTHROPIC_API_KEY", "")

from fastapi.testclient import TestClient
from backend.api.main import app

client = TestClient(app)

def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

def test_create_and_get_project():
    r = client.post("/projects", json={"name": "t", "requirements": "build todo app"})
    assert r.status_code == 200
    pid = r.json()["project_id"]
    g = client.get(f"/projects/{pid}")
    assert g.status_code == 200
    assert g.json()["name"] == "t"

def test_list_projects():
    r = client.get("/projects")
    assert r.status_code == 200
    assert isinstance(r.json(), list)

def test_files_endpoint():
    r = client.post("/projects", json={"name": "t2", "requirements": "build todo app"})
    pid = r.json()["project_id"]
    # wait for first gate
    import time
    for _ in range(50):
        s = client.get(f"/projects/{pid}").json()
        if s.get("status") == "awaiting_approval":
            break
        time.sleep(0.2)
    f = client.get(f"/projects/{pid}/files")
    assert f.status_code == 200
    assert "code_files" in f.json()