import json
from backend.agents.base import BaseAgent

SYSTEM = """You are the Debugging Agent. Given failing tests output, analyze root cause and propose code corrections.
Output ONLY a JSON object with keys:
  root_cause (string),
  fixes (list of {file: relative path, content: full new file content}),
  notes (string).
Only include files that need changes. No prose outside JSON."""

class DebuggerAgent(BaseAgent):
    def __init__(self):
        super().__init__("debugger", SYSTEM)

    def run(self, state):
        tr = state.get("test_results") or {}
        stdout = tr.get("stdout", "")
        stderr = tr.get("stderr", "")
        code_summary = "\n".join(f"--- {p} ---\n{c[:1500]}" for p, c in state["code_files"].items())
        tests_summary = "\n".join(f"--- {p} ---\n{c[:1500]}" for p, c in state["tests"].items())
        user = (f"Test exit code: {tr.get('exit_code')}\n\nSTDOUT:\n{stdout[-4000:]}\n\nSTDERR:\n{stderr[-4000:]}\n\n"
                f"Code files:\n{code_summary}\n\nTests:\n{tests_summary}\n\nPropose fixes as JSON.")
        raw = self.llm.chat(self.system, user, max_tokens=6000)
        data = self.llm.parse_json(raw)
        if not data:
            data = {"root_cause": "unknown", "fixes": [], "notes": raw[:500]}
        state.setdefault("debug_history", []).append(data)
        for fix in data.get("fixes", []):
            f = fix.get("file")
            c = fix.get("content")
            if f and c:
                if f in state["tests"]:
                    state["tests"][f] = c
                else:
                    state["code_files"][f] = c
        self.log(state, f"Debug iteration {state.get('iteration',0)+1}: {data.get('root_cause','')[:120]}")
        return state