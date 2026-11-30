import hashlib
import json
import os
from typing import Any, Dict, List, Optional

from backend.config import (
    LLM_PROVIDER, LLM_MODEL, LLM_API_KEY, LLM_BASE_URL,
    OPENAI_API_KEY, ANTHROPIC_API_KEY, has_llm_key,
)


_CACHE: dict = {}

class LLMClient:
    def __init__(self):
        self.provider = LLM_PROVIDER
        self.model = LLM_MODEL
        self.mock = not has_llm_key()

    def _resolve_model(self, default_openai="gpt-4o-mini", default_anthropic="claude-3-5-sonnet-20241022"):
        if self.model:
            return self.model
        if self.provider == "anthropic":
            return default_anthropic
        return default_openai

    def chat(self, system: str, user: str, temperature: float = 0.3, max_tokens: int = 4000) -> str:
        if self.mock:
            return self._mock(system, user)
        key = hashlib.sha256((system + "||" + user + "||" + str(temperature)).encode()).hexdigest()
        if key in _CACHE:
            return _CACHE[key]
        last = None
        for _ in range(3):
            try:
                if self.provider == "anthropic":
                    result = self._anthropic(system, user, temperature, max_tokens)
                else:
                    result = self._openai(system, user, temperature, max_tokens)
                _CACHE[key] = result
                return result
            except Exception as e:
                last = e
        raise last if last else RuntimeError("LLM call failed")

    def _openai(self, system, user, temperature, max_tokens):
        from openai import OpenAI
        key = LLM_API_KEY or OPENAI_API_KEY
        base = LLM_BASE_URL or None
        client = OpenAI(api_key=key if key else None, base_url=base)
        model = self._resolve_model()
        resp = client.chat.completions.create(
            model=model,
            messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return resp.choices[0].message.content or ""

    def _anthropic(self, system, user, temperature, max_tokens):
        import anthropic
        key = LLM_API_KEY or ANTHROPIC_API_KEY
        client = anthropic.Anthropic(api_key=key)
        model = self._resolve_model(default_anthropic="claude-3-5-sonnet-20241022")
        resp = client.messages.create(
            model=model,
            max_tokens=max_tokens,
            temperature=temperature,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        return "".join(b.text for b in resp.content if getattr(b, "text", None))

    def _mock(self, system, user):
        # Deterministic mock: detect agent role from system prompt keywords
        s = (system or "").lower()
        u = (user or "").lower()
        if "requirement analysis agent" in s:
            return MOCK_SPEC
        if "software architect agent" in s:
            return MOCK_ARCH
        if "frontend development agent" in s:
            return MOCK_FRONTEND
        if "backend development agent" in s:
            return MOCK_BACKEND
        if "testing agent" in s:
            return MOCK_TESTS
        if "debugging agent" in s:
            return MOCK_DEBUG
        if "performance review agent" in s:
            return MOCK_PERF
        if "security review agent" in s:
            return MOCK_SECURITY
        if "code review agent" in s:
            return MOCK_REVIEW
        if "documentation agent" in s:
            return MOCK_DOCS
        if "deployment agent" in s:
            return MOCK_DEPLOY
        return "OK"

    def parse_json(self, text: str) -> Optional[Dict[str, Any]]:
        text = text.strip()
        # try fenced
        if "```" in text:
            for part in text.split("```"):
                part = part.strip()
                if part.startswith("json"):
                    part = part[4:].strip()
                try:
                    return json.loads(part)
                except Exception:
                    continue
        # try direct
        try:
            return json.loads(text)
        except Exception:
            pass
        # try find braces
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            try:
                return json.loads(text[start:end+1])
            except Exception:
                return None
        return None


# ---------- Mock payloads ----------
MOCK_SPEC = '''```json
{
  "project_name": "todo-app",
  "summary": "A simple todo application with CRUD operations.",
  "features": ["Create todo", "List todos", "Update todo", "Delete todo", "Mark complete"],
  "entities": [{"name": "Todo", "fields": ["id", "title", "description", "completed", "created_at"]}],
  "api_endpoints": [
    {"method": "GET", "path": "/todos", "description": "List all todos"},
    {"method": "POST", "path": "/todos", "description": "Create a todo"},
    {"method": "PUT", "path": "/todos/{id}", "description": "Update a todo"},
    {"method": "DELETE", "path": "/todos/{id}", "description": "Delete a todo"}
  ],
  "non_functional": ["JSON REST API", "SQLite storage", "Input validation"]
}
```'''

MOCK_ARCH = '''```json
{
  "style": "layered monolith",
  "backend": "FastAPI + SQLAlchemy + SQLite",
  "frontend": "React (Vite) consuming REST API",
  "components": ["api router", "service layer", "repository", "models", "schemas"],
  "database_schema": "todos(id INTEGER PK, title TEXT, description TEXT, completed BOOLEAN, created_at TIMESTAMP)",
  "folders": ["backend/app", "backend/app/models", "backend/app/schemas", "backend/app/services", "frontend/src"]
}
```'''

MOCK_BACKEND = '''```python
# file: backend/app/main.py
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional
import sqlite3, os, datetime

DB = os.getenv("DB_PATH", "todos.db")

def init_db():
    conn = sqlite3.connect(DB)
    conn.execute("""CREATE TABLE IF NOT EXISTS todos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        description TEXT,
        completed INTEGER DEFAULT 0,
        created_at TEXT
    )""")
    conn.commit()
    conn.close()

app = FastAPI(title="Todo API")

# Ensure schema exists even when startup events are not triggered (e.g. TestClient without context manager).
init_db()

class TodoIn(BaseModel):
    title: str
    description: Optional[str] = None
    completed: bool = False

class Todo(TodoIn):
    id: int
    created_at: str

@app.on_event("startup")
def startup():
    init_db()

@app.get("/todos", response_model=List[Todo])
def list_todos():
    conn = sqlite3.connect(DB)
    rows = conn.execute("SELECT id,title,description,completed,created_at FROM todos").fetchall()
    conn.close()
    return [Todo(id=r[0], title=r[1], description=r[2], completed=bool(r[3]), created_at=r[4]) for r in rows]

@app.post("/todos", response_model=Todo, status_code=201)
def create_todo(t: TodoIn):
    conn = sqlite3.connect(DB)
    now = datetime.datetime.utcnow().isoformat()
    cur = conn.execute("INSERT INTO todos(title,description,completed,created_at) VALUES (?,?,?,?)",
                       (t.title, t.description, int(t.completed), now))
    conn.commit()
    tid = cur.lastrowid
    conn.close()
    return Todo(id=tid, title=t.title, description=t.description, completed=t.completed, created_at=now)

@app.put("/todos/{tid}", response_model=Todo)
def update_todo(tid: int, t: TodoIn):
    conn = sqlite3.connect(DB)
    cur = conn.execute("UPDATE todos SET title=?,description=?,completed=? WHERE id=?",
                       (t.title, t.description, int(t.completed), tid))
    if cur.rowcount == 0:
        conn.close()
        raise HTTPException(404, "not found")
    conn.commit()
    row = conn.execute("SELECT id,title,description,completed,created_at FROM todos WHERE id=?", (tid,)).fetchone()
    conn.close()
    return Todo(id=row[0], title=row[1], description=row[2], completed=bool(row[3]), created_at=row[4])

@app.delete("/todos/{tid}", status_code=204)
def delete_todo(tid: int):
    conn = sqlite3.connect(DB)
    cur = conn.execute("DELETE FROM todos WHERE id=?", (tid,))
    if cur.rowcount == 0:
        conn.close()
        raise HTTPException(404, "not found")
    conn.commit()
    conn.close()
```
'''

MOCK_FRONTEND = '''FILE: frontend/package.json
```json
{
  "name": "frontend",
  "version": "0.1.0",
  "private": true,
  "scripts": { "dev": "vite", "build": "vite build", "preview": "vite preview" },
  "dependencies": { "react": "^18.2.0", "react-dom": "^18.2.0" },
  "devDependencies": { "@vitejs/plugin-react": "^4.0.0", "vite": "^5.0.0" }
}
```

FILE: frontend/vite.config.js
```js
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
export default defineConfig({ plugins: [react()], server: { proxy: { "/todos": "http://localhost:8000" } } });
```

FILE: frontend/index.html
```html
<!DOCTYPE html>
<html lang="en">
  <head><meta charset="UTF-8" /><title>Todo App</title></head>
  <body><div id="root"></div><script type="module" src="/src/main.jsx"></script></body>
</html>
```

FILE: frontend/src/main.jsx
```jsx
import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App.jsx";
ReactDOM.createRoot(document.getElementById("root")).render(<App />);
```

FILE: frontend/src/App.jsx
```jsx
import { useEffect, useState } from "react";

export default function App() {
  const [todos, setTodos] = useState([]);
  const [title, setTitle] = useState("");

  const load = () => fetch("/todos").then(r => r.json()).then(setTodos).catch(()=>{});
  useEffect(() => { load(); }, []);

  const add = async (e) => {
    e.preventDefault();
    await fetch("/todos", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({title}) });
    setTitle("");
    load();
  };

  const toggle = async (t) => {
    await fetch(`/todos/${t.id}`, { method: "PUT", headers: {"Content-Type":"application/json"}, body: JSON.stringify({...t, completed: !t.completed}) });
    load();
  };

  const remove = async (id) => {
    await fetch(`/todos/${id}`, { method: "DELETE" });
    load();
  };

  return (
    <div style={{maxWidth:600, margin:"2rem auto", fontFamily:"sans-serif"}}>
      <h1>Todos</h1>
      <form onSubmit={add}>
        <input value={title} onChange={e=>setTitle(e.target.value)} placeholder="New todo" />
        <button>Add</button>
      </form>
      <ul>
        {todos.map(t => (
          <li key={t.id}>
            <span onClick={()=>toggle(t)} style={{textDecoration: t.completed?"line-through":"none", cursor:"pointer"}}>{t.title}</span>
            <button onClick={()=>remove(t.id)} style={{marginLeft:8}}>x</button>
          </li>
        ))}
      </ul>
    </div>
  );
}
```'''

MOCK_TESTS = '''```python
# file: tests/test_api.py
import os, tempfile
fd, path = tempfile.mkstemp(suffix=".db")
os.close(fd)
os.environ["DB_PATH"] = path

from fastapi.testclient import TestClient
from backend.app.main import app

client = TestClient(app)

def test_create_and_list():
    r = client.post("/todos", json={"title": "first"})
    assert r.status_code == 201
    r2 = client.get("/todos")
    assert r2.status_code == 200
    assert any(t["title"] == "first" for t in r2.json())

def test_update_and_delete():
    r = client.post("/todos", json={"title": "second"})
    tid = r.json()["id"]
    r2 = client.put(f"/todos/{tid}", json={"title": "second", "completed": True})
    assert r2.status_code == 200
    assert r2.json()["completed"] is True
    r3 = client.delete(f"/todos/{tid}")
    assert r3.status_code == 204
```'''

MOCK_DEBUG = '''```json
{
  "root_cause": "Database path not initialized before TestClient import; tests set env after import.",
  "fixes": [
    {"file": "tests/test_api.py", "action": "set DB_PATH env before importing app", "patch": "# ensure env set at top of file before import"}
  ],
  "notes": "Mock debug suggestion."
}
```'''

MOCK_REVIEW = '''```json
{
  "score": 7.5,
  "strengths": ["Clear REST endpoints", "Input validation via pydantic", "Simple storage"],
  "issues": ["No error handling for DB failures", "No pagination", "Frontend not wired to backend build"],
  "security": ["No authentication", "SQL uses parameterized queries (ok)"],
  "recommendations": ["Add auth", "Add tests for 404", "Add Docker healthcheck"]
}
```'''

MOCK_SECURITY = '''```json
{
  "risk_level": "low",
  "findings": [],
  "passed": true
}
```'''

MOCK_DEPLOY = '''```dockerfile
# file: Dockerfile
# Stage 1: build frontend
FROM node:20-alpine AS frontend
WORKDIR /app/frontend
COPY frontend/package.json frontend/vite.config.js ./
RUN npm install
COPY frontend ./
RUN npm run build

# Stage 2: backend
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
COPY --from=frontend /app/frontend/dist /app/frontend/dist
ENV DB_PATH=/data/todos.db
EXPOSE 8000
CMD ["uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

```yaml
# file: docker-compose.yml
version: "3.9"
services:
  app:
    build: .
    ports:
      - "8000:8000"
    volumes:
      - ./data:/data
    environment:
      - DB_PATH=/data/todos.db
```

```yaml
# file: .github/workflows/ci.yml
name: CI
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - uses: actions/setup-node@v4
        with:
          node-version: "20"
      - run: pip install -r requirements.txt pytest httpx
      - run: python -m pytest -q
      - name: Build frontend
        run: |
          cd frontend
          npm install
          npm run build
```'''

MOCK_DOCS = '''FILE: README.md
```markdown
# Generated Application

Auto-generated by AgentForge.

## Run backend
```bash
pip install -r requirements.txt
uvicorn backend.app.main:app --reload
```

## Run frontend
```bash
cd frontend && npm install && npm run dev
```

## Tests
```bash
pytest -q
```
```'''

MOCK_PERF = '''```json
{
  "score": 8.0,
  "hotspots": [],
  "recommendations": ["Add caching for DB calls", "Use connection pooling"],
  "passed": true
}
```'''
