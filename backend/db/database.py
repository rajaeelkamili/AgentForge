import json
import sqlite3
import time
from pathlib import Path
from backend.config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS projects (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    requirements TEXT NOT NULL,
    status TEXT NOT NULL,
    stage TEXT NOT NULL,
    state_json TEXT NOT NULL,
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id TEXT NOT NULL,
    ts REAL NOT NULL,
    level TEXT NOT NULL,
    message TEXT NOT NULL
);
"""

def conn():
    c = sqlite3.connect(str(DB_PATH))
    c.row_factory = sqlite3.Row
    return c

def init_db():
    c = conn()
    c.executescript(SCHEMA)
    c.commit()
    c.close()

def now():
    return time.time()

def create_project(pid, name, requirements):
    init_db()
    c = conn()
    c.execute("INSERT INTO projects(id,name,requirements,status,stage,state_json,created_at,updated_at) VALUES (?,?,?,?,?,?,?,?)",
              (pid, name, requirements, "pending", "init", "{}", now(), now()))
    c.commit()
    c.close()

def save_state(pid, state):
    init_db()
    c = conn()
    c.execute("UPDATE projects SET status=?, stage=?, state_json=?, updated_at=? WHERE id=?",
              (state.get("status","pending"), state.get("stage","init"), json.dumps(state), now(), pid))
    c.commit()
    c.close()

def load_state(pid):
    init_db()
    c = conn()
    row = c.execute("SELECT state_json FROM projects WHERE id=?", (pid,)).fetchone()
    c.close()
    if not row:
        return None
    return json.loads(row["state_json"])

def list_projects():
    init_db()
    c = conn()
    rows = c.execute("SELECT id,name,status,stage,created_at,updated_at FROM projects ORDER BY created_at DESC").fetchall()
    c.close()
    return [dict(r) for r in rows]

def log_event(pid, level, message):
    init_db()
    c = conn()
    c.execute("INSERT INTO events(project_id,ts,level,message) VALUES (?,?,?,?)", (pid, now(), level, message))
    c.commit()
    c.close()

def get_events(pid, after_id=0):
    init_db()
    c = conn()
    rows = c.execute("SELECT id,ts,level,message FROM events WHERE project_id=? AND id>? ORDER BY id", (pid, after_id)).fetchall()
    c.close()
    return [dict(r) for r in rows]