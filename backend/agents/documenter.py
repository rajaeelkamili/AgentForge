from backend.agents.base import BaseAgent
from backend.agents.developer import parse_files

SYSTEM = """You are the Documentation Agent. Generate a README.md for the generated application.
Output code files. For EACH file, output a header line exactly: FILE: <relative path>
followed by a fenced code block. Include README.md with setup, run, and API docs.
No prose outside files."""

class DocumenterAgent(BaseAgent):
    def __init__(self):
        super().__init__("documenter", SYSTEM)

    def run(self, state):
        import json
        user = (f"Specification:\n{json.dumps(state.get('spec', {}), indent=2)}\n\n"
                f"Files: {list(state.get('code_files', {}).keys())}\n\nGenerate README.md.")
        raw = self.llm.chat(self.system, user, max_tokens=2000)
        files = parse_files(raw)
        for p, c in files.items():
            state["code_files"][p] = c
        self.log(state, f"Generated {len(files)} doc files.")
        return state