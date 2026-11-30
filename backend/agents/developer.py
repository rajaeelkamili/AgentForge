import re
from backend.agents.base import BaseAgent

BACKEND_SYSTEM = """You are the Backend Development Agent. Generate backend source code for the given spec and architecture.
Output code files. For EACH file, output a header line exactly: FILE: <relative path>
followed by a fenced code block containing the file content.
Example:
FILE: backend/app/main.py
```python
...
```
Include: main app, models, schemas, services, requirements.txt. Use FastAPI + SQLite. No prose outside files."""

FRONTEND_SYSTEM = """You are the Frontend Development Agent. Generate frontend source code for the given spec and architecture.
Output code files. For EACH file, output a header line exactly: FILE: <relative path>
followed by a fenced code block containing the file content.
Include a minimal React (Vite) app consuming the REST API. No prose outside files."""

def parse_files(text: str) -> dict:
    files = {}
    # Pattern: FILE: path\n```lang\ncontent\n```
    pattern = re.compile(r"FILE:\s*(\S+)\s*\n```[a-zA-Z0-9]*\n(.*?)```", re.DOTALL)
    for m in pattern.finditer(text):
        path = m.group(1).strip()
        content = m.group(2)
        # strip a single leading newline
        if content.startswith("\n"):
            content = content[1:]
        if content.endswith("\n"):
            pass
        files[path] = content
    if not files:
        # fallback: look for # file: / // file: markers inside code blocks
        for m in re.finditer(r"```[a-zA-Z0-9]*\n(.*?)```", text, re.DOTALL):
            block = m.group(1)
            mm = re.search(r"(?:#|//)\s*file:\s*(\S+)", block)
            if mm:
                path = mm.group(1)
                # remove the marker line
                content = re.sub(r"(?:#|//)\s*file:\s*\S+\n", "", block, count=1)
                files[path] = content
    return files


class BackendDeveloper(BaseAgent):
    def __init__(self):
        super().__init__("backend-dev", BACKEND_SYSTEM)

    def run(self, state):
        import json
        user = (f"Specification:\n{json.dumps(state['spec'], indent=2)}\n\n"
                f"Architecture:\n{json.dumps(state['architecture'], indent=2)}\n\n"
                "Generate backend code files.")
        raw = self.llm.chat(self.system, user, max_tokens=6000)
        files = parse_files(raw)
        if not files:
            # mock fallback already returns fenced with # file? our mock uses comment style inside one block
            files = parse_files(MOCKISH(raw))
        if not files:
            files = {}
        for p, c in files.items():
            state["code_files"][p] = c
        # ensure requirements.txt
        if "requirements.txt" not in state["code_files"] and not any("requirements.txt" in k for k in state["code_files"]):
            state["code_files"].setdefault("requirements.txt", "fastapi\nuvicorn\npydantic\n")
        self.log(state, f"Generated {len(files)} backend files.")
        return state


class FrontendDeveloper(BaseAgent):
    def __init__(self):
        super().__init__("frontend-dev", FRONTEND_SYSTEM)

    def run(self, state):
        import json
        user = (f"Specification:\n{json.dumps(state['spec'], indent=2)}\n\n"
                f"Architecture:\n{json.dumps(state['architecture'], indent=2)}\n\n"
                "Generate frontend code files.")
        raw = self.llm.chat(self.system, user, max_tokens=6000)
        files = parse_files(raw)
        for p, c in files.items():
            state["code_files"][p] = c
        self.log(state, f"Generated {len(files)} frontend files.")
        return state


def MOCKISH(raw):
    return raw
from backend.llm.client import MOCK_BACKEND, MOCK_FRONTEND