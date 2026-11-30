import json
import os
import sqlite3
import time
from pathlib import Path
from backend.config import DB_PATH

DATABASE_URL = os.getenv("DATABASE_URL", "")

def _is_pg():
    return DATABASE_URL.startswith("postgres")

def _adapt(sql):
    if _is_pg():
        return sql.replace("?", "%s")
    return sql

def conn():
    if _is_pg():
        import psycopg2
        import psycopg2.extras
        c = psycopg2.connect(DATABASE_URL)
        c.autocommit = True
        return c
    c = sqlite3.connect(str(DB_PATH))
    c.row_factory = sqlite3.Row
    return c

SCHEMA_SQLITE = """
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

SCHEMA_PG = """
CREATE TABLE IF NOT EXISTS projects (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    requirements TEXT NOT NULL,
    status TEXT NOT NULL,
    stage TEXT NOT NULL,
    state_json TEXT NOT NULL,
    created_at DOUBLE PRECISION NOT NULL,
    updated_at DOUBLE PRECISION NOT NULL
);
CREATE TABLE IF NOT EXISTS events (
    id SERIAL PRIMARY KEY,
    project_id TEXT NOT NULL,
    ts DOUBLE PRECISION NOT NULL,
    level TEXT NOT NULL,
    message TEXT NOT NULL
);
"""

def init_db():
    c = conn()
    if _is_pg():
        cur = c.cursor()
        for stmt in SCHEMA_PG.strip().split(";"):
            if stmt.strip():
                cur.execute(stmt)
        c.commit()
        c.close()
    else:
        c.executescript(SCHEMA_SQLITE)
        c.commit()
        c.close()

def now():
    return time.time()

def create_project(pid, name, requirements):
    init_db()
    c = conn()
    sql = _adapt("INSERT INTO projects(id,name,requirements,status,stage,state_json,created_at,updated_at) VALUES (?,?,?,?,?,?,?,?)")
    c.execute(sql, (pid, name, requirements, "pending", "init", "{}", now(), now()))
    if not _is_pg():
        c.commit()
    c.close()

def save_state(pid, state):
    init_db()
    c = conn()
    sql = _adapt("UPDATE projects SET status=?, stage=?, state_json=?, updated_at=? WHERE id=?")
    c.execute(sql, (state.get("status","pending"), state.get("stage","init"), json.dumps(state), now(), pid))
    if not _is_pg():
        c.commit()
    c.close()

def load_state(pid):
    init_db()
    c = conn()
    cur = c.cursor()
    sql = _adapt("SELECT state_json FROM projects WHERE id=?")
    cur.execute(sql, (pid,))
    row = cur.fetchone()
    c.close()
    if not row:
        return None
    val = row[0] if _is_pg() else row["state_json"]
    return json.loads(val)

def list_projects():
    init_db()
    c = conn()
    cur = c.cursor()
    cur.execute("SELECT id,name,status,stage,created_at,updated_at FROM projects ORDER BY created_at DESC")
    rows = cur.fetchall()
    c.close()
    out = []
    for r in rows:
        if _is_pg():
            out.append({"id": r[0], "name": r[1], "status": r[2], "stage": r[3], "created_at": r[4], "updated_at": r[5]})
        else:
            out.append(dict(r))
    return out

def log_event(pid, level, message):
    init_db()
    c = conn()
    sql = _adapt("INSERT INTO events(project_id,ts,level,message) VALUES (?,?,?,?)")
    c.execute(sql, (pid, now(), level, message))
    if not _is_pg():
        c.commit()
    c.close()

def get_events(pid, after_id=0):
    init_db()
    c = conn()
    cur = c.cursor()
    sql = _adapt("SELECT id,ts,level,message FROM events WHERE project_id=? AND id>? ORDER BY id")
    cur.execute(sql, (pid, after_id))
    rows = cur.fetchall()
    c.close()
    out = []
    for r in rows:
        if _is_pg():
            out.append({"id": r[0], "ts": r[1], "level": r[2], "message": r[3]})
        else:
            out.append(dict(r))
    return out