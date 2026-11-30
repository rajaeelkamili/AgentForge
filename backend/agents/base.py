from backend.llm.client import LLMClient

class BaseAgent:
    def __init__(self, name: str, role_system: str):
        self.name = name
        self.system = role_system
        self.llm = LLMClient()

    def log(self, state, msg):
        state.setdefault("events", []).append({"agent": self.name, "msg": msg})

    def run(self, state):
        raise NotImplementedError