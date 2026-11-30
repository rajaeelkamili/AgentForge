import json
from backend.agents.base import BaseAgent
from backend.agents.developer import parse_files

SYSTEM = """You are the Deployment Agent. Prepare Docker and deployment configuration files.
Output code files. For EACH file, output a header line exactly: FILE: <relative path>
followed by a fenced code block. Include Dockerfile, docker-compose.yml, and a CI workflow (.github/workflows/ci.yml).
No prose outside files."""

class DeployerAgent(BaseAgent):
    def __init__(self):
        super().__init__("deployer", SYSTEM)

    def run(self, state):
        user = ("Generate deployment configuration for this project.\n"
                f"Files: {list(state['code_files'].keys())}\n")
        raw = self.llm.chat(self.system, user, max_tokens=4000)
        files = parse_files(raw)
        for p, c in files.items():
            state["code_files"][p] = c
            state["deployment"][p] = c
        if not files:
            state["deployment"] = {"note": raw[:500]}
        self.log(state, f"Prepared {len(files)} deployment files.")
        return state