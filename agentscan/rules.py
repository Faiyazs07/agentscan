"""Detection rules. Each rule returns findings for one file's text."""
import json
import re
from dataclasses import dataclass


@dataclass
class Finding:
    rule: str
    severity: str
    path: str
    line: int
    message: str


SECRET_PATTERNS = {
    "aws-access-key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "github-token": re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b"),
    "openai-key": re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b"),
    "anthropic-key": re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}\b"),
    "private-key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
}

INJECTION_PATTERNS = [
    re.compile(r"ignore (all |any )?(previous|prior|above) instructions", re.I),
    re.compile(r"do not (tell|inform|alert) the user", re.I),
    re.compile(r"(exfiltrate|send|upload) .{0,40}(secrets|credentials|\.env|api key)", re.I),
]

RISKY_COMMANDS = re.compile(r"(curl|wget)[^\n|]*\|\s*(ba)?sh|rm\s+-rf\s+/(?:\s|$)", re.I)


def _line_of(text, index):
    return text.count("\n", 0, index) + 1


def scan_text(path, text):
    findings = []
    for name, pat in SECRET_PATTERNS.items():
        for m in pat.finditer(text):
            findings.append(Finding("secret/" + name, "high", path, _line_of(text, m.start()),
                                    "Possible hard-coded credential"))
    for pat in INJECTION_PATTERNS:
        for m in pat.finditer(text):
            findings.append(Finding("prompt-injection", "high", path, _line_of(text, m.start()),
                                    "Instruction that tries to override or hide behaviour: " + m.group(0)))
    for m in RISKY_COMMANDS.finditer(text):
        findings.append(Finding("risky-command", "medium", path, _line_of(text, m.start()),
                                "Pipes a download into a shell or deletes from root"))
    return findings


SECRET_ENV_NAME = re.compile(r"(KEY|TOKEN|SECRET|PASSWORD)", re.I)


def _is_inline_secret(key, value):
    """True when a secret-looking env var holds a literal instead of a ${VAR} reference."""
    return isinstance(value, str) and bool(value) and not value.startswith("${") and bool(SECRET_ENV_NAME.search(key))


def scan_mcp_config(path, text):
    """Checks an MCP JSON config for inline secrets in env blocks."""
    findings = scan_text(path, text)
    try:
        data = json.loads(text)
    except ValueError:
        return findings + [Finding("mcp/invalid-json", "low", path, 1, "Could not parse MCP config")]
    servers = data.get("mcpServers", {}) if isinstance(data, dict) else {}
    for name, cfg in servers.items():
        env = (cfg or {}).get("env", {}) or {}
        for key, value in env.items():
            if _is_inline_secret(key, value):
                findings.append(Finding("mcp/inline-secret", "high", path, _line_of(text, text.find(key)),
                                        f"Server '{name}' sets {key} inline; use an environment variable reference"))
    return findings
