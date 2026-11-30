import os
import time
import requests
import streamlit as st

API = os.getenv("API_BASE", "http://127.0.0.1:8000")

st.set_page_config(
    page_title="AgentForge · Autonomous AI Engineering",
    page_icon="🛠️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------- Styling ----------
st.markdown("""
<style>
:root {
  --bg: #0b1020;
  --card: #121a33;
  --card2: #1a2347;
  --accent: #7c5cff;
  --accent2: #00d4ff;
  --ok: #22c55e;
  --warn: #f59e0b;
  --bad: #ef4444;
  --muted: #8b93b0;
}
.stApp { background: radial-gradient(1200px 600px at 10% -10%, #1a2347 0%, #0b1020 60%); }
.block-container { padding-top: 1.2rem; }
h1,h2,h3 { letter-spacing: -0.02em; }
.hero {
  background: linear-gradient(135deg, #7c5cff33, #00d4ff22);
  border: 1px solid #2a3566;
  border-radius: 16px;
  padding: 1.4rem 1.8rem;
  margin-bottom: 1rem;
}
.hero h1 { margin: 0; font-size: 2rem; }
.hero p { color: var(--muted); margin: 0.3rem 0 0; }
.card {
  background: var(--card);
  border: 1px solid #23305f;
  border-radius: 14px;
  padding: 1rem 1.2rem;
  margin-bottom: 0.8rem;
}
.badge {
  display: inline-block;
  padding: 0.2rem 0.7rem;
  border-radius: 999px;
  font-size: 0.78rem;
  font-weight: 600;
  margin-right: 0.4rem;
}
.b-ok { background:#22c55e22; color:#22c55e; border:1px solid #22c55e55; }
.b-warn { background:#f59e0b22; color:#f59e0b; border:1px solid #f59e0b55; }
.b-bad { background:#ef444422; color:#ef4444; border:1px solid #ef444455; }
.b-info { background:#00d4ff22; color:#00d4ff; border:1px solid #00d4ff55; }
.b-idle { background:#8b93b022; color:#8b93b0; border:1px solid #8b93b055; }
.metric-row { display:flex; gap:0.8rem; flex-wrap:wrap; }
.metric {
  flex:1; min-width:160px;
  background: var(--card);
  border:1px solid #23305f;
  border-radius:12px;
  padding:0.9rem 1rem;
}
.metric .label { color:var(--muted); font-size:0.78rem; text-transform:uppercase; letter-spacing:0.06em; }
.metric .value { font-size:1.5rem; font-weight:700; margin-top:0.2rem; }
.stButton>button { border-radius:10px; font-weight:600; }
.stTabs [data-baseweb="tab"] { font-weight:600; }
footer { visibility:hidden; }
</style>
""", unsafe_allow_html=True)

if "project_id" not in st.session_state:
    st.session_state.project_id = None
if "auto_refresh" not in st.session_state:
    st.session_state.auto_refresh = False

# ---------- Sidebar ----------
with st.sidebar:
    st.markdown("## 🛠️ AgentForge")
    st.caption("Autonomous AI Engineering Platform")
    st.divider()

    st.markdown("### ➕ New Project")
    name = st.text_input("Project name", "my-app", key="pname")
    req = st.text_area("Requirements", "Build a simple todo app with CRUD operations and a web UI.", height=110, key="preq")
    if st.button("🚀 Create & Run", use_container_width=True, type="primary"):
        try:
            r = requests.post(f"{API}/projects", json={"name": name, "requirements": req}, timeout=30)
            r.raise_for_status()
            st.session_state.project_id = r.json()["project_id"]
            st.success("Started: " + st.session_state.project_id)
        except Exception as e:
            st.error(str(e))
    st.divider()

    st.markdown("### 📁 Projects")
    try:
        projs = requests.get(f"{API}/projects", timeout=10).json()
        ids = [p["id"] for p in projs]
        if ids:
            idx = ids.index(st.session_state.project_id) if st.session_state.project_id in ids else 0
            sel = st.selectbox("Load project", ids, index=idx, key="proj_sel")
            if sel != st.session_state.project_id:
                st.session_state.project_id = sel
        else:
            st.info("No projects yet.")
    except Exception as e:
        st.error("API unreachable: " + str(e))
        st.stop()

    st.divider()
    st.toggle("Auto-refresh (2s)", key="auto_refresh")

pid = st.session_state.project_id
if not pid:
    st.markdown('<div class="hero"><h1>AgentForge</h1><p>Create a project in the sidebar to start the autonomous engineering pipeline.</p></div>', unsafe_allow_html=True)
    st.stop()

# ---------- Fetch state ----------
try:
    st_state = requests.get(f"{API}/projects/{pid}", timeout=10).json()
except Exception as e:
    st.error(str(e))
    st.stop()

status = st_state.get("status", "unknown")
stage = st_state.get("stage", "init")
gate = st_state.get("pending_gate")

STAGE_ORDER = ["init", "requirements", "architecture", "development", "testing", "debugging", "review", "deployment", "done"]
try:
    progress = STAGE_ORDER.index(stage) / (len(STAGE_ORDER) - 1)
except ValueError:
    progress = 0.0

# ---------- Hero ----------
st.markdown(f'<div class="hero"><h1>🚀 {st_state.get("name", pid)}</h1><p>Project ID: <code>{pid}</code> · Stage: <b>{stage}</b> · Status: <b>{status}</b></p></div>', unsafe_allow_html=True)

# ---------- Metrics ----------
status_badge = {
    "running": "b-info", "awaiting_approval": "b-warn",
    "completed": "b-ok", "failed": "b-bad", "rejected": "b-bad",
}.get(status, "b-idle")
gate_badge = "b-warn" if gate else "b-idle"

st.markdown(f"""
<div class="metric-row">
  <div class="metric"><div class="label">Status</div><div class="value"><span class="badge {status_badge}">{status}</span></div></div>
  <div class="metric"><div class="label">Stage</div><div class="value">{stage}</div></div>
  <div class="metric"><div class="label">Pending Gate</div><div class="value"><span class="badge {gate_badge}">{gate or "none"}</span></div></div>
  <div class="metric"><div class="label">Progress</div><div class="value">{int(progress*100)}%</div></div>
</div>
""", unsafe_allow_html=True)
st.progress(progress)

# ---------- Approval ----------
if gate:
    st.markdown('<div class="card">', unsafe_allow_html=True)
    st.subheader("🧍 Human-in-the-Loop Approval")
    st.write(f"Gate awaiting approval: **{gate}**")
    comment = st.text_input("Comment (optional)", key="comment")
    c1, c2, c3 = st.columns([1, 1, 4])
    if c1.button("✅ Approve", type="primary", use_container_width=True):
        try:
            requests.post(f"{API}/projects/{pid}/approve", json={"gate": gate, "approved": True, "comment": comment}, timeout=30)
            st.rerun()
        except Exception as e:
            st.error(str(e))
    if c2.button("❌ Reject", use_container_width=True):
        try:
            requests.post(f"{API}/projects/{pid}/approve", json={"gate": gate, "approved": False, "comment": comment}, timeout=30)
            st.rerun()
        except Exception as e:
            st.error(str(e))
    st.markdown('</div>', unsafe_allow_html=True)

# ---------- Tabs ----------
tabs = st.tabs(["📋 Spec", "🏗️ Architecture", "📂 Files", "🧪 Tests", "🛡️ Security", "🔍 Review", "🐳 Deployment", "📜 Events"])
with tabs[0]:
    spec = st_state.get("spec")
    if spec:
        st.json(spec)
    else:
        st.info("Spec not yet generated.")

with tabs[1]:
    arch = st_state.get("architecture")
    if arch:
        st.json(arch)
    else:
        st.info("Architecture not yet generated.")

with tabs[2]:
    try:
        files = requests.get(f"{API}/projects/{pid}/files", timeout=10).json()
    except Exception as e:
        st.error(str(e)); files = {}
    allf = {**files.get("code_files", {}), **files.get("tests", {})}
    if allf:
        choice = st.selectbox("File", sorted(allf.keys()), key="file_sel")
        lang = "python" if choice.endswith(".py") else ("javascript" if choice.endswith(".jsx") else None)
        st.code(allf[choice], language=lang)
    else:
        st.info("No files yet.")

with tabs[3]:
    tr = st_state.get("test_results")
    if tr:
        col = "b-ok" if tr.get("passed") else "b-bad"
        st.markdown(f'<span class="badge {col}">{"PASSED" if tr.get("passed") else "FAILED"}</span> exit={tr.get("exit_code")}', unsafe_allow_html=True)
        st.text_area("stdout", tr.get("stdout", "")[-4000:], height=220)
        if tr.get("stderr"):
            st.text_area("stderr", tr.get("stderr", "")[-2000:], height=120)
    else:
        st.info("Tests not run yet.")
    if st.button("🔁 Re-run tests", key="rerun"):
        try:
            requests.post(f"{API}/projects/{pid}/rerun_tests", timeout=120)
            st.rerun()
        except Exception as e:
            st.error(str(e))

with tabs[4]:
    sec = st_state.get("security")
    if sec:
        risk = sec.get("risk_level", "unknown")
        col = {"low": "b-ok", "medium": "b-warn", "high": "b-bad"}.get(risk, "b-idle")
        st.markdown(f'<span class="badge {col}">Risk: {risk.upper()}</span> <span class="badge {"b-ok" if sec.get("passed") else "b-bad"}">{"PASSED" if sec.get("passed") else "FAILED"}</span>', unsafe_allow_html=True)
        findings = sec.get("findings", [])
        if findings:
            for f in findings:
                st.write(f"• **{f.get('file')}** — {f.get('issue')} ({f.get('severity')})")
                st.caption(f.get('recommendation', ''))
        else:
            st.success("No security findings.")
    else:
        st.info("Security scan not yet run.")

with tabs[5]:
    rev = st_state.get("review")
    if rev:
        score = rev.get("score", 0)
        st.metric("Quality Score", f"{score} / 10")
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**Strengths**")
            for s in rev.get("strengths", []):
                st.write("• " + s)
            st.markdown("**Security**")
            for s in rev.get("security", []):
                st.write("• " + s)
        with c2:
            st.markdown("**Issues**")
            for s in rev.get("issues", []):
                st.write("• " + s)
            st.markdown("**Recommendations**")
            for s in rev.get("recommendations", []):
                st.write("• " + s)
    else:
        st.info("Review not yet generated.")

with tabs[6]:
    dep = st_state.get("deployment")
    if dep:
        st.json(dep)
    else:
        st.info("Deployment artifacts not yet generated.")

with tabs[7]:
    try:
        evs = requests.get(f"{API}/projects/{pid}/events", timeout=10).json()
    except Exception as e:
        st.error(str(e)); evs = []
    for e in reversed(evs):
        lvl = e.get("level", "info")
        icon = {"info": "ℹ️", "warn": "⚠️", "error": "❌"}.get(lvl, "•")
        st.write(f"{icon} `{e.get('ts')}` — {e.get('message')}")

# ---------- Auto refresh ----------
if st.session_state.auto_refresh and status in ("running", "awaiting_approval"):
    time.sleep(2)
    st.rerun()
