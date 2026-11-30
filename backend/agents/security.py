import json
import re
from backend.agents.base import BaseAgent

SYSTEM = """You are the Security Review Agent. Scan the generated code for security issues.
Output ONLY a JSON object with keys:
  risk_level (low|medium|high),
  findings (list of {file, issue, severity, recommendation}),
  passed (boolean).
No prose outside JSON."""

PATTERNS = [
    (r"eval\s*\(", "Use of eval()", "high"),
    (r"exec\s*\(", "Use of exec()", "high"),
    (r"subprocess\.\w+.*shell\s*=\s*True", "Shell injection risk", "high"),
    (r"password\s*=\s*['\"]", "Hardcoded password", "high"),
    (r"api[_-]?key\s*=\s*['\"]", "Hardcoded API key", "high"),
    (r"secret\s*=\s*['\"]", "Hardcoded secret", "high"),
    (r"token\s*=\s*['\"]", "Hardcoded token", "high"),
    (r"SELECT.*\+.*", "Potential SQL injection (string concat)", "medium"),
    (r"pickle\.loads", "Unsafe deserialization", "high"),
    (r"os\.system\s*\(", "os.system usage", "medium"),
    (r"innerHTML\s*=", "Potential XSS via innerHTML", "medium"),
    (r"document\.write\s*\(", "Potential XSS via document.write", "medium"),
    (r"\.\./", "Path traversal pattern", "medium"),
    (r"verify\s*=\s*False", "TLS verification disabled", "high"),
    (r"DEBUG\s*=\s*True", "Debug mode enabled", "low"),
]

class SecurityAgent(BaseAgent):
    def __init__(self):
        super().__init__("security", SYSTEM)

    def static_scan(self, state):
        findings = []
        for path, content in {**state.get("code_files", {}), **state.get("tests", {})}.items():
            for pat, issue, sev in PATTERNS:
                if re.search(pat, content, re.IGNORECASE):
                    findings.append({"file": path, "issue": issue, "severity": sev,
                                    "recommendation": "Review and remediate."})
        return findings

    def run(self, state):
        static = self.static_scan(state)
        code_summary = "\n".join(f"--- {p} ---\n{c[:1200]}" for p, c in {**state['code_files'], **state['tests']}.items())
        user = f"Security scan findings (static): {json.dumps(static)}\n\nCode:\n{code_summary}\n\nProduce security JSON."
        raw = self.llm.chat(self.system, user, max_tokens=2000)
        data = self.llm.parse_json(raw)
        if not data:
            data = {"risk_level": "unknown", "findings": static, "passed": len(static) == 0}
        # merge static findings
        data.setdefault("findings", [])
        for f in static:
            if f not in data["findings"]:
                data["findings"].append(f)
        data["passed"] = len([f for f in data["findings"] if f.get("severity") == "high"]) == 0
        if not data.get("risk_level"):
            highs = len([f for f in data["findings"] if f.get("severity") == "high"])
            data["risk_level"] = "high" if highs else ("medium" if data["findings"] else "low")
        state["security"] = data
        self.log(state, f"Security scan: risk={data.get('risk_level')}, findings={len(data.get('findings', []))}")
        return state