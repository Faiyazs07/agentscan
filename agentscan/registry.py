"""Metadata for every rule: a stable ID, severity and a short description.

IDs never change once released, so suppressions and SARIF results stay valid.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Rule:
    id: str
    name: str
    severity: str
    description: str


RULES = [
    Rule("AS001", "secret/aws-access-key", "high", "AWS access key ID"),
    Rule("AS002", "secret/github-token", "high", "GitHub classic, fine-grained or app token"),
    Rule("AS003", "secret/openai-key", "high", "OpenAI API key"),
    Rule("AS004", "secret/anthropic-key", "high", "Anthropic API key"),
    Rule("AS005", "secret/private-key", "high", "PEM private key block"),
    Rule("AS006", "secret/slack-token", "high", "Slack bot, user or app token"),
    Rule("AS007", "secret/stripe-live-key", "high", "Stripe live secret or restricted key"),
    Rule("AS008", "secret/google-api-key", "high", "Google API key"),
    Rule("AS009", "secret/huggingface-token", "high", "Hugging Face access token"),
    Rule("AS010", "secret/npm-token", "high", "npm access token"),
    Rule("AS100", "prompt-injection", "high", "Instruction that overrides, hides or exfiltrates"),
    Rule("AS101", "hidden-unicode", "high", "Zero-width or bidirectional control character"),
    Rule("AS102", "hidden-comment", "medium", "HTML comment hidden from readers that addresses an agent"),
    Rule("AS200", "risky-command", "medium", "Download piped to a shell, or delete from root"),
    Rule("AS300", "mcp/inline-secret", "high", "MCP server env var holds a literal secret"),
    Rule("AS301", "mcp/invalid-json", "low", "MCP config is not valid JSON"),
    Rule("AS302", "mcp/unpinned-package", "medium", "MCP server launched with npx from an unpinned package"),
    Rule("AS303", "mcp/broad-filesystem", "high", "MCP server given the filesystem root or home directory"),
    Rule("AS304", "mcp/insecure-transport", "medium", "Remote MCP server reached over plain HTTP"),
    Rule("AS305", "mcp/privileged-container", "high", "MCP server container runs privileged or with host access"),
    Rule("AS400", "settings/invalid-json", "low", "Claude settings file is not valid JSON"),
    Rule("AS401", "settings/wildcard-shell", "high", "Claude settings allow every shell command"),
    Rule("AS402", "settings/bypass-permissions", "high", "Claude settings skip all permission prompts"),
    Rule("AS403", "settings/auto-enable-mcp", "medium", "Claude settings auto-approve all project MCP servers"),
]

BY_NAME = {r.name: r for r in RULES}
BY_ID = {r.id: r for r in RULES}
