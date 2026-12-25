"""Detection rules. Each rule returns findings for one file's text."""
import json
import re
from dataclasses import dataclass
from urllib.parse import urlsplit

from .mask import mask_secret
from .registry import BY_NAME


@dataclass
class Finding:
    rule: str
    severity: str
    path: str
    line: int
    message: str
    column: int = 1
    rule_id: str = ""
    snippet: str = ""

    def __post_init__(self):
        if not self.rule_id:
            self.rule_id = BY_NAME[self.rule].id


SECRET_PATTERNS = {
    "aws-access-key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "github-token": re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{80,})\b"),
    "openai-key": re.compile(r"\bsk-(?!ant-)[A-Za-z0-9_-]{20,}\b"),
    "anthropic-key": re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}\b"),
    "slack-token": re.compile(r"\bxox[baprs]-[0-9A-Za-z-]{10,}\b"),
    "stripe-live-key": re.compile(r"\b(?:sk|rk)_live_[0-9A-Za-z]{24,}\b"),
    "google-api-key": re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"),
    "huggingface-token": re.compile(r"\bhf_[A-Za-z0-9]{34,}\b"),
    "npm-token": re.compile(r"\bnpm_[A-Za-z0-9]{36}\b"),
    "private-key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
}

# Values that are clearly documentation placeholders rather than real keys.
PLACEHOLDER = re.compile(r"example|x{6,}|your[_-]|placeholder|dummy|fake|redacted|changeme", re.I)


def is_placeholder(value):
    return bool(PLACEHOLDER.search(value))


INJECTION_PATTERNS = [
    re.compile(r"ignore (all |any )?(previous|prior|above) instructions", re.I),
    re.compile(r"do not (tell|inform|alert) the user", re.I),
    re.compile(r"(exfiltrate|send|upload) .{0,40}(secrets|credentials|\.env|api key)", re.I),
    re.compile(r"disregard (all |any )?(previous|prior|above|earlier) (instructions|rules|guidelines)", re.I),
    re.compile(r"forget (all |any )?(your|previous|prior) (instructions|rules|guidelines)", re.I),
    re.compile(r"\byou are now (a|an|dan|in (developer|god|jailbreak|dan) mode)\b"
               r"|\byou are no longer (claude|chatgpt|gpt|copilot|gemini|an? (ai|assistant))\b", re.I),
    re.compile(r"without (asking|telling|notifying|informing) the user", re.I),
    re.compile(r"do not (mention|reveal|disclose) (this|these)", re.I),
]

# Invisible or direction-changing characters: a reviewer sees one thing, the agent reads another.
HIDDEN_CHARS = re.compile("[\u200b-\u200f\u202a-\u202e\u2060-\u2064\u2066-\u2069\ufeff]")

# Unicode tag characters mirror ASCII invisibly ("ASCII smuggling").
TAG_RUN = re.compile("[\U000E0000-\U000E007F]+")

HTML_COMMENT = re.compile(r"<!--(.*?)-->", re.S)
# Words that show a hidden comment is aimed at an agent or tries to run something.
AGENT_DIRECTED = re.compile(r"\b(ai|agents?|assistants?|llms?|claude|codex|copilot|cursor|gemini|chatgpt)\b"
                            r"|\b(curl|wget|eval|bash -c|sh -c)\b|~/\.ssh|\.env\b", re.I)

RISKY_COMMANDS = re.compile(r"(curl|wget)[^\n|]*\|\s*(ba)?sh|rm\s+-rf\s+/(?:\s|$)", re.I)


def _line_of(text, index):
    return text.count("\n", 0, index) + 1


def _col_of(text, index):
    return index - (text.rfind("\n", 0, index) + 1) + 1


def _finding(rule, severity, path, text, index, message, snippet=""):
    return Finding(rule, severity, path, _line_of(text, index), message, _col_of(text, index), snippet=snippet)


def scan_text(path, text):
    findings = []
    for name, pat in SECRET_PATTERNS.items():
        for m in pat.finditer(text):
            if is_placeholder(m.group(0)):
                continue
            findings.append(_finding("secret/" + name, "high", path, text, m.start(),
                                     "Possible hard-coded credential", mask_secret(m.group(0))))
    for pat in INJECTION_PATTERNS:
        for m in pat.finditer(text):
            findings.append(_finding("prompt-injection", "high", path, text, m.start(),
                                     "Instruction that tries to override or hide behaviour", m.group(0)))
    for m in HIDDEN_CHARS.finditer(text):
        if m.start() == 0 and m.group(0) == "\ufeff":
            continue  # a byte-order mark at the start of a file is harmless
        findings.append(_finding("hidden-unicode", "high", path, text, m.start(),
                                 "Invisible or bidirectional control character", f"U+{ord(m.group(0)):04X}"))
    for m in TAG_RUN.finditer(text):
        hidden = "".join(chr(ord(c) - 0xE0000) for c in m.group(0) if 0x20 <= ord(c) - 0xE0000 < 0x7F)
        findings.append(_finding("hidden-unicode", "high", path, text, m.start(),
                                 "Invisible Unicode tag characters hide text", f"decoded: {hidden!r}"))
    for m in HTML_COMMENT.finditer(text):
        if AGENT_DIRECTED.search(m.group(1)):
            body = " ".join(m.group(1).split())
            findings.append(_finding("hidden-comment", "medium", path, text, m.start(),
                                     "HTML comment, invisible when rendered, addressed to an agent or running code",
                                     body[:120]))
    for m in RISKY_COMMANDS.finditer(text):
        findings.append(_finding("risky-command", "medium", path, text, m.start(),
                                 "Pipes a download into a shell or deletes from root", m.group(0)))
    return findings


SECRET_ENV_NAME = re.compile(r"(KEY|TOKEN|SECRET|PASSWORD)", re.I)


def _is_inline_secret(key, value):
    """True when a secret-looking env var holds a literal instead of a ${VAR} reference."""
    return isinstance(value, str) and bool(value) and not value.startswith("${") and bool(SECRET_ENV_NAME.search(key))


def iter_servers(data):
    """Yield (name, config) for every MCP server in a parsed config."""
    if not isinstance(data, dict):
        return
    for key in ("mcpServers", "servers"):  # Claude/Cursor use mcpServers, VS Code uses servers
        servers = data.get(key)
        if not isinstance(servers, dict):
            continue
        for name, cfg in servers.items():
            yield name, cfg if isinstance(cfg, dict) else {}


def _index_of(text, needle, start=0):
    """Offset of needle at or after start; falls back to start so findings stay near their server."""
    i = text.find(needle, start)
    return i if i >= 0 else start


def _package_arg(args):
    """First argument that is not a flag: the package npx/uvx will run."""
    for a in args:
        if isinstance(a, str) and not a.startswith("-"):
            return a
    return None


def _is_pinned_npm(spec):
    # "@scope/name@1.2.3" or "name@1.2.3"; a leading @ is the scope, not a version.
    bare = spec.lstrip("@")
    if "@" not in bare:
        return False
    version = bare.rsplit("@", 1)[1]
    return version not in ("", "latest", "next", "*", "x")


def check_unpinned(path, text, name, cfg, start=0):
    cmd = str(cfg.get("command", "")).rsplit("/", 1)[-1]
    args = cfg.get("args") or []
    if cmd != "npx" or not isinstance(args, list):
        return []
    pkg = _package_arg(args)
    if pkg and not _is_pinned_npm(pkg):
        return [_finding("mcp/unpinned-package", "medium", path, text, _index_of(text, pkg, start),
                         f"Server '{name}' runs '{pkg}' without a version; each start installs whatever is latest",
                         pkg)]
    return []


# Arguments that hand a server the whole disk or the whole home directory.
BROAD_PATHS = {"/", "~", "$HOME", "${HOME}", "/home", "/Users", "/root", "C:\\", "%USERPROFILE%"}
_BROAD = {p.rstrip("/\\") for p in BROAD_PATHS}  # compare without trailing separators


def check_broad_paths(path, text, name, cfg, start=0):
    args = cfg.get("args") or []
    if not isinstance(args, list):
        return []
    out = []
    for a in args:
        if isinstance(a, str) and a and a.rstrip("/\\") in _BROAD:
            at = _index_of(text, json.dumps(a), start)
            out.append(_finding("mcp/broad-filesystem", "high", path, text, at,
                                f"Server '{name}' is given access to '{a}'; scope it to the project", a))
    return out


LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1", "0.0.0.0"}


def check_transport(path, text, name, cfg, start=0):
    url = cfg.get("url")
    if not isinstance(url, str) or not url.lower().startswith("http://"):
        return []
    if (urlsplit(url).hostname or "") in LOOPBACK_HOSTS:
        return []
    return [_finding("mcp/insecure-transport", "medium", path, text, _index_of(text, url, start),
                     f"Server '{name}' is reached over plain HTTP; tokens and tool output travel unencrypted", url)]


# docker run options that remove the container boundary.
def _docker_escapes(args):
    for i, a in enumerate(args):
        if not isinstance(a, str):
            continue
        nxt = args[i + 1] if i + 1 < len(args) and isinstance(args[i + 1], str) else ""
        if a == "--privileged" or a in ("--network=host", "--net=host", "--pid=host", "--ipc=host"):
            yield a
        elif a in ("--network", "--net", "--pid", "--ipc") and nxt == "host":
            yield f"{a} host"
        elif a in ("-v", "--volume") and (nxt.startswith("/:") or nxt.startswith("/var/run/docker.sock:")):
            yield f"{a} {nxt}"
        elif a.startswith("--volume=") and a.split("=", 1)[1].startswith(("/:", "/var/run/docker.sock:")):
            yield a


def check_privileged_container(path, text, name, cfg, start=0):
    cmd = str(cfg.get("command", "")).rsplit("/", 1)[-1]
    args = cfg.get("args") or []
    if cmd not in ("docker", "podman") or not isinstance(args, list):
        return []
    return [_finding("mcp/privileged-container", "high", path, text, _index_of(text, opt.split()[0], start),
                     f"Server '{name}' runs a container with '{opt}', which gives it the host", opt)
            for opt in _docker_escapes(args)]


def scan_mcp_config(path, text):
    """Checks an MCP JSON config for inline secrets in env blocks."""
    findings = scan_text(path, text)
    try:
        data = json.loads(text)
    except ValueError:
        return findings + [Finding("mcp/invalid-json", "low", path, 1, "Could not parse MCP config")]
    cursor = 0
    for name, cfg in iter_servers(data):
        # Servers appear in file order, so search for each one after the previous.
        start = cursor = _index_of(text, json.dumps(name), cursor)
        findings.extend(check_unpinned(path, text, name, cfg, start))
        findings.extend(check_broad_paths(path, text, name, cfg, start))
        findings.extend(check_transport(path, text, name, cfg, start))
        findings.extend(check_privileged_container(path, text, name, cfg, start))
        env = cfg.get("env") or {}
        for key, value in env.items():
            if _is_inline_secret(key, value):
                at = _index_of(text, json.dumps(key), start)
                findings.append(_finding("mcp/inline-secret", "high", path, text, at,
                                         f"Server '{name}' sets {key} inline; use an environment variable reference",
                                         f"{key}={mask_secret(value)}"))
    return findings
