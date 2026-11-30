import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from backend.db.database import init_db, create_project, save_state, load_state
from backend.orchestrator.state import new_state, new_project_id
from backend.orchestrator.pipeline import run_pipeline, approve_gate

def main():
    init_db()
    name = "demo-todo"
    req = "Build a simple todo app with CRUD operations and a web UI."
    pid = new_project_id()
    create_project(pid, name, req)
    st = new_state(pid, name, req)
    save_state(pid, st)

    # run until first gate
    run_pipeline(st); save_state(pid, st)
    print("Stage:", st["stage"], "Status:", st["status"])
    # auto-approve all gates
    while st.get("status") == "awaiting_approval":
        gate = st["pending_gate"]
        print("Approving gate:", gate)
        approve_gate(st, gate, "auto-approved")
        save_state(pid, st)
        run_pipeline(st); save_state(pid, st)
        print("Stage:", st["stage"], "Status:", st["status"])
    print("Final status:", st["status"], st["stage"])
    print("Files:", list(st.get("code_files", {}).keys()) + list(st.get("tests", {}).keys()))
    print("Test results:", st.get("test_results"))

if __name__ == "__main__":
    main()