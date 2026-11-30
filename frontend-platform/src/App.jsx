import { useEffect, useState, useCallback } from "react";

const API = "/api";

const styles = {
  root: { fontFamily: "Inter, sans-serif", background: "#0b1020", color: "#e6e9f2", minHeight: "100vh", display: "flex" },
  sidebar: { width: 280, background: "#121a33", padding: "1rem", borderRight: "1px solid #23305f", overflowY: "auto" },
  main: { flex: 1, padding: "1.5rem", overflowY: "auto" },
  card: { background: "#121a33", border: "1px solid #23305f", borderRadius: 12, padding: "1rem", marginBottom: "1rem" },
  btn: { padding: "0.5rem 1rem", background: "#7c5cff", color: "white", border: "none", borderRadius: 8, cursor: "pointer", fontWeight: 600 },
  btnDanger: { padding: "0.5rem 1rem", background: "#ef4444", color: "white", border: "none", borderRadius: 8, cursor: "pointer", fontWeight: 600 },
  tab: (active) => ({ padding: "0.5rem 1rem", cursor: "pointer", borderBottom: active ? "2px solid #7c5cff" : "2px solid transparent", color: active ? "#fff" : "#8b93b0", background: "transparent", border: "none", fontWeight: 600 }),
  badge: (color) => ({ display: "inline-block", padding: "0.15rem 0.6rem", borderRadius: 999, fontSize: "0.75rem", fontWeight: 600, background: color + "22", color, border: `1px solid ${color}55`, marginRight: "0.4rem" }),
};

export default function App() {
  const [projects, setProjects] = useState([]);
  const [selected, setSelected] = useState(null);
  const [state, setState] = useState(null);
  const [tab, setTab] = useState("spec");
  const [newName, setNewName] = useState("");
  const [newReq, setNewReq] = useState("Build a simple todo app with CRUD operations and a web UI.");
  const [files, setFiles] = useState({});
  const [selectedFile, setSelectedFile] = useState(null);
  const [events, setEvents] = useState([]);

  const loadProjects = useCallback(() => {
    fetch(`${API}/projects`).then(r => r.json()).then(setProjects).catch(() => {});
  }, []);

  const loadState = useCallback((pid) => {
    fetch(`${API}/projects/${pid}`).then(r => r.json()).then(setState).catch(() => {});
    fetch(`${API}/projects/${pid}/files`).then(r => r.json()).then(d => setFiles({ ...d.code_files, ...d.tests })).catch(() => {});
    fetch(`${API}/projects/${pid}/events`).then(r => r.json()).then(setEvents).catch(() => {});
  }, []);

  useEffect(() => { loadProjects(); const iv = setInterval(loadProjects, 5000); return () => clearInterval(iv); }, [loadProjects]);
  useEffect(() => { if (selected) { loadState(selected); const iv = setInterval(() => loadState(selected), 3000); return () => clearInterval(iv); } }, [selected, loadState]);

  const createProject = () => {
    fetch(`${API}/projects`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ name: newName, requirements: newReq }) })
      .then(r => r.json()).then(d => { setSelected(d.project_id); loadProjects(); });
  };

  const approve = (gate, approved) => {
    fetch(`${API}/projects/${selected}/approve`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ gate, approved, comment: "ui" }) })
      .then(() => loadState(selected));
  };

  const rerunTests = () => {
    fetch(`${API}/projects/${selected}/rerun_tests`, { method: "POST" }).then(() => loadState(selected));
  };

  const statusColor = (s) => ({ running: "#00d4ff", awaiting_approval: "#f59e0b", completed: "#22c55e", failed: "#ef4444", rejected: "#ef4444" }[s] || "#8b93b0");

  return (
    <div style={styles.root}>
      <aside style={styles.sidebar}>
        <h2 style={{ margin: "0 0 1rem" }}>🛠️ AgentForge</h2>
        <div style={styles.card}>
          <h4 style={{ margin: "0 0 0.5rem" }}>New Project</h4>
          <input placeholder="Name" value={newName} onChange={e => setNewName(e.target.value)} style={{ width: "100%", marginBottom: 6, padding: 6, borderRadius: 6, border: "1px solid #23305f", background: "#0b1020", color: "#fff" }} />
          <textarea placeholder="Requirements" value={newReq} onChange={e => setNewReq(e.target.value)} rows={3} style={{ width: "100%", marginBottom: 6, padding: 6, borderRadius: 6, border: "1px solid #23305f", background: "#0b1020", color: "#fff" }} />
          <button style={styles.btn} onClick={createProject}>🚀 Create & Run</button>
        </div>
        <h4>Projects</h4>
        <ul style={{ listStyle: "none", padding: 0, margin: 0 }}>
          {projects.map(p => (
            <li key={p.id} onClick={() => setSelected(p.id)} style={{ padding: "0.5rem", cursor: "pointer", background: selected === p.id ? "#1a2347" : "transparent", borderRadius: 6, marginBottom: 4, border: "1px solid #23305f" }}>
              <div style={{ fontWeight: 600 }}>{p.name}</div>
              <small style={{ color: "#8b93b0" }}>{p.status} · {p.stage}</small>
            </li>
          ))}
        </ul>
      </aside>

      <main style={styles.main}>
        {!state ? (
          <div style={styles.card}>Select or create a project.</div>
        ) : (
          <>
            <div style={{ display: "flex", gap: "1rem", marginBottom: "1rem", flexWrap: "wrap" }}>
              <div style={styles.card}><div style={{ color: "#8b93b0", fontSize: "0.75rem", textTransform: "uppercase" }}>Status</div><div style={{ fontSize: "1.3rem", fontWeight: 700 }}><span style={styles.badge(statusColor(state.status))}>{state.status}</span></div></div>
              <div style={styles.card}><div style={{ color: "#8b93b0", fontSize: "0.75rem", textTransform: "uppercase" }}>Stage</div><div style={{ fontSize: "1.3rem", fontWeight: 700 }}>{state.stage}</div></div>
              <div style={styles.card}><div style={{ color: "#8b93b0", fontSize: "0.75rem", textTransform: "uppercase" }}>Gate</div><div style={{ fontSize: "1.3rem", fontWeight: 700 }}><span style={styles.badge(state.pending_gate ? "#f59e0b" : "#8b93b0")}>{state.pending_gate || "none"}</span></div></div>
              <div style={styles.card}><div style={{ color: "#8b93b0", fontSize: "0.75rem", textTransform: "uppercase" }}>Progress</div><div style={{ fontSize: "1.3rem", fontWeight: 700 }}>{Math.round((["init","requirements","architecture","development","testing","debugging","review","performance","security","documentation","deployment","done"].indexOf(state.stage) / 11) * 100)}%</div></div>
            </div>

            {state.pending_gate && (
              <div style={{ ...styles.card, borderColor: "#f59e0b" }}>
                <h3 style={{ margin: "0 0 0.5rem" }}>🧍 Approval: {state.pending_gate}</h3>
                <button style={styles.btn} onClick={() => approve(state.pending_gate, true)}>✅ Approve</button>
                <button style={{ ...styles.btnDanger, marginLeft: 8 }} onClick={() => approve(state.pending_gate, false)}>❌ Reject</button>
              </div>
            )}

            <div style={{ display: "flex", gap: "0.5rem", marginBottom: "1rem", flexWrap: "wrap" }}>
              {["spec", "architecture", "files", "tests", "security", "performance", "review", "deployment", "events"].map(t => (
                <button key={t} style={styles.tab(tab === t)} onClick={() => setTab(t)}>{t}</button>
              ))}
            </div>

            {tab === "spec" && <div style={styles.card}><pre style={{ margin: 0, whiteSpace: "pre-wrap" }}>{JSON.stringify(state.spec, null, 2)}</pre></div>}
            {tab === "architecture" && <div style={styles.card}><pre style={{ margin: 0, whiteSpace: "pre-wrap" }}>{JSON.stringify(state.architecture, null, 2)}</pre></div>}
            {tab === "files" && (
              <div style={styles.card}>
                <div style={{ display: "flex", gap: "1rem" }}>
                  <div style={{ width: 240 }}>
                    {Object.keys(files).sort().map(f => (
                      <div key={f} onClick={() => setSelectedFile(f)} style={{ padding: "0.3rem 0.5rem", cursor: "pointer", background: selectedFile === f ? "#1a2347" : "transparent", borderRadius: 4, fontSize: "0.85rem", marginBottom: 2 }}>{f}</div>
                    ))}
                  </div>
                  <pre style={{ flex: 1, margin: 0, background: "#0b1020", padding: "0.8rem", borderRadius: 6, overflow: "auto", maxHeight: 400, fontSize: "0.8rem" }}>{selectedFile ? files[selectedFile] : "Select a file"}</pre>
                </div>
              </div>
            )}
            {tab === "tests" && (
              <div style={styles.card}>
                {state.test_results ? (
                  <>
                    <div><span style={styles.badge(state.test_results.passed ? "#22c55e" : "#ef4444")}>{state.test_results.passed ? "PASSED" : "FAILED"}</span> exit={state.test_results.exit_code}</div>
                    <pre style={{ background: "#0b1020", padding: "0.8rem", borderRadius: 6, overflow: "auto", maxHeight: 300, fontSize: "0.8rem", marginTop: 8 }}>{state.test_results.stdout?.slice(-3000)}</pre>
                    {state.test_results.stderr && <pre style={{ background: "#0b1020", padding: "0.8rem", borderRadius: 6, overflow: "auto", maxHeight: 200, fontSize: "0.8rem", color: "#ef4444" }}>{state.test_results.stderr.slice(-2000)}</pre>}
                  </>
                ) : <div>Tests not run yet.</div>}
                <button style={{ ...styles.btn, marginTop: 8 }} onClick={rerunTests}>🔁 Re-run tests</button>
              </div>
            )}
            {tab === "security" && (
              <div style={styles.card}>
                {state.security ? (
                  <>
                    <div><span style={styles.badge(state.security.passed ? "#22c55e" : "#ef4444")}>{state.security.passed ? "PASSED" : "FAILED"}</span> Risk: <b>{state.security.risk_level}</b></div>
                    <ul>{(state.security.findings || []).map((f, i) => <li key={i}>{f.file} — {f.issue} ({f.severity})</li>)}</ul>
                    {(state.security.findings || []).length === 0 && <div style={{ color: "#22c55e" }}>No security findings.</div>}
                  </>
                ) : <div>Security scan not yet run.</div>}
              </div>
            )}
            {tab === "performance" && (
              <div style={styles.card}>
                {state.performance ? (
                  <>
                    <div>Score: <b>{state.performance.score}/10</b> <span style={styles.badge(state.performance.passed ? "#22c55e" : "#ef4444")}>{state.performance.passed ? "PASSED" : "FAILED"}</span></div>
                    <ul>{(state.performance.hotspots || []).map((h, i) => <li key={i}>{h.file} — {h.issue} ({h.severity})</li>)}</ul>
                    <div style={{ marginTop: 8 }}><b>Recommendations:</b></div>
                    <ul>{(state.performance.recommendations || []).map((r, i) => <li key={i}>{r}</li>)}</ul>
                  </>
                ) : <div>Performance scan not yet run.</div>}
              </div>
            )}
            {tab === "review" && (
              <div style={styles.card}>
                {state.review ? (
                  <>
                    <div style={{ fontSize: "1.2rem", fontWeight: 700, marginBottom: 8 }}>Score: {state.review.score}/10</div>
                    <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1rem" }}>
                      <div><b>Strengths</b><ul>{(state.review.strengths || []).map((s, i) => <li key={i}>{s}</li>)}</ul></div>
                      <div><b>Issues</b><ul>{(state.review.issues || []).map((s, i) => <li key={i}>{s}</li>)}</ul></div>
                      <div><b>Security</b><ul>{(state.review.security || []).map((s, i) => <li key={i}>{s}</li>)}</ul></div>
                      <div><b>Recommendations</b><ul>{(state.review.recommendations || []).map((s, i) => <li key={i}>{s}</li>)}</ul></div>
                    </div>
                  </>
                ) : <div>Review not yet generated.</div>}
              </div>
            )}
            {tab === "deployment" && <div style={styles.card}><pre style={{ margin: 0, whiteSpace: "pre-wrap" }}>{JSON.stringify(state.deployment, null, 2)}</pre></div>}
            {tab === "events" && (
              <div style={styles.card}>
                {events.slice().reverse().map(e => (
                  <div key={e.id} style={{ padding: "0.3rem 0", borderBottom: "1px solid #23305f" }}>
                    <span style={{ color: "#8b93b0", fontSize: "0.75rem" }}>{new Date(e.ts * 1000).toLocaleTimeString()}</span> {e.message}
                  </div>
                ))}
              </div>
            )}
          </>
        )}
      </main>
    </div>
  );
}