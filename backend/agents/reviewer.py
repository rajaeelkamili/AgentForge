import json
from backend.agents.base import BaseAgent

SYSTEM = """You are the Code Review Agent. Evaluate code quality, maintainability, security, adherence to standards.
Output ONLY a JSON object with keys: score (0-10 number), strengths (list), issues (list), security (list), recommendations (list).
No prose outside JSON."""

class ReviewerAgent(BaseAgent):
    def __init__(self):
        super().__init__("reviewer", SYSTEM)

    def run(self, state):
        code_summary = "\n".join(f"--- {p} ---\n{c[:1200]}" for p, c in {**state['code_files'], **state['tests']}.items())
        user = f"Review the following generated project:\n{code_summary}\n\nProduce review JSON."
        raw = self.llm.chat(self.system, user, max_tokens=3000)
        rev = self.llm.parse_json(raw)
        if not rev:
            rev = {"score": 0, "strengths": [], "issues": [], "security": [], "recommendations": [raw[:300]]}
        state["review"] = rev
        self.log(state, f"Code review score: {rev.get('score')}")
        return state