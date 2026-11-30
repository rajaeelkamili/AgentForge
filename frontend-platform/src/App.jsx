import { useEffect, useState } from "react";

const API = "/api";

export default function App() {
  const [projects, setProjects] = useState([]);
  const [selected, setSelected] = useState(null);
  const [state, setState] = useState(null);

  const loadProjects = () => fetch(`${API}/projects`).then(r => r.json()).then(setProjects).catch(()=>{});
  const loadState = (pid) => fetch(`${API}/projects/${pid}`).then(r => r.json()).then(setState).catch(()=>{});

  useEffect(() => { loadProjects(); }, []);
  useEffect(() => { if (selected) loadState(selected); }, [selected]);

  const approve = (gate) => {
    fetch(`${API}/projects/${selected}/approve`, { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({gate, approved: true, comment: "ok"}) })
      .then(() => loadState(selected));
  };

  return (
    <div style={{fontFamily:"sans-serif", padding:"1rem", background:"#0b1020", color:"#e6e9f2", minHeight:"100vh"}}>
      <h1>🛠️ AgentForge Platform</h1>
      <div style={{display:"flex", gap:"1rem"}}>
        <aside style={{width:260}}>
          <h3>Projects</h3>
          <ul style={{listStyle:"none", padding:0}}>
            {projects.map(p => (
              <li key={p.id} onClick={() => setSelected(p.id)} style={{padding:"0.5rem", cursor:"pointer", background: selected===p.id?"#1a2347":"transparent", borderRadius:6, marginBottom:4}}>
                {p.name} <small style={{color:"#8b93b0"}}>({p.status})</small>
              </li>
            ))}
          </ul>
        </aside>
        <main style={{flex:1}}>
          {state && (
            <>
              <div style={{display:"flex", gap:"1rem", marginBottom:"1rem"}}>
                <div><b>Status:</b> {state.status}</div>
                <div><b>Stage:</b> {state.stage}</div>
                <div><b>Gate:</b> {state.pending_gate || "none"}</div>
              </div>
              {state.pending_gate && (
                <button onClick={() => approve(state.pending_gate)} style={{padding:"0.5rem 1rem", background:"#7c5cff", color:"white", border:"none", borderRadius:8, cursor:"pointer"}}>
                  Approve {state.pending_gate}
                </button>
              )}
              <pre style={{background:"#121a33", padding:"1rem", borderRadius:8, overflow:"auto", maxHeight:400}}>
                {JSON.stringify(state.spec || {}, null, 2)}
              </pre>
            </>
          )}
        </main>
      </div>
    </div>
  );
}