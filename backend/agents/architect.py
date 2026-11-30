from backend.agents.base import BaseAgent

SYSTEM = """You are the Software Architect Agent. Given a structured spec, design the system architecture.
Output ONLY a JSON object with keys: style, backend, frontend, components (list), database_schema, folders (list).
No prose outside JSON."""

class ArchitectAgent(BaseAgent):
    def __init__(self):
        super().__init__("architect", SYSTEM)

    def run(self, state):
        import json
        user = f"Specification:\n{json.dumps(state['spec'], indent=2)}\n\nProduce architecture JSON."
        raw = self.llm.chat(self.system, user)
        arch = self.llm.parse_json(raw)
        if not arch:
            arch = {"style": "monolith", "backend": "FastAPI", "frontend": "React", "components": [], "database_schema": "", "folders": []}
        state["architecture"] = arch
        self.log(state, "Produced architecture design.")
        return state