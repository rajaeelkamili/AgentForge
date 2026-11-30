import json
from backend.agents.base import BaseAgent
from backend.llm.client import LLMClient

SYSTEM = """You are the Requirement Analysis Agent of an autonomous software engineering platform.
Transform the user's natural-language request into a structured software specification as JSON.
Output ONLY a JSON object with keys: project_name, summary, features (list), entities (list of {name,fields}),
api_endpoints (list of {method,path,description}), non_functional (list).
No prose outside JSON."""

class RequirementAgent(BaseAgent):
    def __init__(self):
        super().__init__("requirement", SYSTEM)

    def run(self, state):
        user = f"User request:\n{state['requirements']}\n\nProduce the structured specification JSON."
        raw = self.llm.chat(self.system, user)
        spec = self.llm.parse_json(raw)
        if not spec:
            spec = {"project_name": state["name"], "summary": state["requirements"], "features": [],
                    "entities": [], "api_endpoints": [], "non_functional": []}
        state["spec"] = spec
        self.log(state, "Produced structured specification.")
        return state