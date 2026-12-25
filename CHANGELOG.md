# Changelog

All notable changes are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

### Added
- Study pipeline (`study/`): corpus of 1,538 public repositories, anonymised findings, seeded review sample, Wilson precision, real-repository timing
- `SECURITY.md` and a private disclosure template
- Reusable GitHub Action with SARIF upload to code scanning, self-tested in CI
- `--fail-on high|medium|low|never` to choose which severity fails the run
- `--format sarif` (SARIF 2.1.0, validated against the official schema) and `-o/--output FILE`
- `AS403` settings/auto-enable-mcp: `enableAllProjectMcpServers: true`
- `AS402` settings/bypass-permissions: `defaultMode: bypassPermissions` committed to a repo
- `AS401` settings/wildcard-shell: `Bash` / `Bash(*)` in the Claude allow list
- Scans Claude Code settings (`.claude/settings.json`, `.claude/settings.local.json`)
- `AS305` mcp/privileged-container: `--privileged`, host network/PID/IPC, `/` or Docker socket mounts
- `AS304` mcp/insecure-transport: remote MCP servers over plain HTTP (loopback allowed)
- `AS303` mcp/broad-filesystem: MCP servers given `/`, `~`, `$HOME` or similar
- `AS302` mcp/unpinned-package: `npx` MCP servers without a pinned version
- Scans `CLAUDE.local.md`, `.windsurfrules`, `.clinerules`, `claude_desktop_config.json`, and VS Code `servers` MCP configs
- `AS102` hidden-comment: HTML comments, invisible when rendered, that address an agent or run a command
- `AS101` hidden-unicode: zero-width and bidirectional control characters (Trojan Source), and Unicode tag characters (ASCII smuggling) with the hidden text decoded
- Prompt-injection phrasings: disregard/forget previous instructions, persona swaps, acting without the user's knowledge
- Secret rule `AS010` secret/npm-token: npm access token
- Secret rule `AS009` secret/huggingface-token: Hugging Face access token
- Secret rule `AS008` secret/google-api-key: Google API key
- Secret rule `AS007` secret/stripe-live-key: Stripe live secret or restricted key
- Secret rule `AS006` secret/slack-token: Slack bot, user or app token
- Stable rule IDs (`AS001`…) on every finding, and `--list-rules`
- Masked snippet with each finding; secret values never appear in full in output
- `--version` flag
- Column numbers in findings (`path:line:col`)
- Lint (ruff) and a Python 3.10–3.13 CI matrix

### Changed
- Secret rules ignore obvious placeholders (`EXAMPLE`, `xxxxxx`, `your_key`, `changeme`…)
- Minimum Python is now 3.10 (3.9 is end-of-life and no longer on GitHub runners)
- Directory walk prunes `node_modules`, `.git` and virtualenvs instead of filtering afterwards
- Output order is sorted and deterministic

### Fixed
- MCP findings for repeated packages, paths or env keys pointed at the first server's line
- A list under `mcpServers` crashed the scanner
- Anthropic keys were reported twice (also matched the OpenAI pattern)
- An unreadable file is skipped with a warning instead of aborting the scan

## [0.0.1]
- Initial CLI with secret, prompt-injection, risky-command and MCP inline-secret checks
