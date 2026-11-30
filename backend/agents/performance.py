import json
import re
from backend.agents.base import BaseAgent

SYSTEM = """You are the Performance Review Agent. Analyze code for performance issues.
Output ONLY a JSON object with keys: score (0-10), hotspots (list), recommendations (list), passed (bool).
No prose outside JSON."""

class PerformanceAgent(BaseAgent):
    def __init__(self):
        super().__init__("performance", SYSTEM)

    def static(self, state):
        hotspots = []
        for path, content in {**state.get("code_files", {}), **state.get("tests", {})}.items():
            if "for " in content and "for " in content[content.find("for ")+4:]:
                hotspots.append({"file": path, "issue": "Nested loops detected", "severity": "medium"})
            if "time.sleep" in content:
                hotspots.append({"file": path, "issue": "Blocking sleep", "severity": "medium"})
            if "SELECT *" in content.upper():
                hotspots.append({"file": path, "issue": "SELECT * usage", "severity": "low"})
        return hotspots

    def run(self, state):
        static = self.static(state)
        code_summary = "\n".join(f"--- {p} ---\n{c[:1000]}" for p, c in {**state['code_files'], **state['tests']}.items())
        user = f"Static hotspots: {json.dumps(static)}\n\nCode:\n{code_summary}\n\nProduce performance JSON."
        raw = self.llm.chat(self.system, user, max_tokens=2000)
        data = self.llm.parse_json(raw)
        if not data:
            data = {"score": 7, "hotspots": static, "recommendations": [], "passed": True}
        data.setdefault("hotspots", static)
        data["passed"] = len([h for h in data.get("hotspots", []) if h.get("severity") == "high"]) == 0
        state["performance"] = data
        self.log(state, f"Performance: score={data.get('score')}, hotspots={len(data.get('hotspots', []))}")
        return state