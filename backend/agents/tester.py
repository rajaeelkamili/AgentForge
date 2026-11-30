from backend.agents.base import BaseAgent

SYSTEM = """You are the Testing Agent. Generate test files for the application.
Output code files. For EACH file, output a header line exactly: FILE: <relative path>
followed by a fenced code block containing the file content.
Use pytest for backend. Include at least smoke tests for API endpoints. No prose outside files."""

class TesterAgent(BaseAgent):
    def __init__(self):
        super().__init__("tester", SYSTEM)

    def run(self, state):
        import json
        user = (f"Specification:\n{json.dumps(state['spec'], indent=2)}\n\n"
                f"Code files:\n{list(state['code_files'].keys())}\n\n"
                "Generate test files.")
        raw = self.llm.chat(self.system, user, max_tokens=4000)
        from backend.agents.developer import parse_files
        files = parse_files(raw)
        for p, c in files.items():
            state["tests"][p] = c
        self.log(state, f"Generated {len(files)} test files.")
        return state