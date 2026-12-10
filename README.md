# agentscan

An open-source scanner for the files that steer AI coding agents: `CLAUDE.md`, `AGENTS.md`, `.cursorrules`, and MCP server configs like `.mcp.json`.

These files are read and trusted by agents, so a hidden instruction or a leaked key in one of them is a real risk. agentscan flags them before they ship.

> **Status: early (v0.0.1).** The CLI and the rules below work and are tested. The GitHub Action, SARIF output, and the large-scale study are on the roadmap. Results are only added once they are measured.

## What it checks today

| Rule | Severity | Example |
|---|---|---|
| `prompt-injection` | high | "ignore previous instructions", "do not tell the user" |
| `secret/*` | high | AWS keys, GitHub tokens, OpenAI/Anthropic keys, private keys |
| `mcp/inline-secret` | high | an MCP server env var like `API_TOKEN` set to a literal value |
| `risky-command` | medium | `curl ... \| sh`, `rm -rf /` |

## Usage

```bash
pip install -e .
agentscan path/to/repo          # human-readable output
agentscan path/to/repo --json   # machine-readable output
```

Each finding is printed as `path:line:col: [severity] rule: message`.
Exit code is 1 when any high-severity finding is present, so it can fail a CI job.

## Development

See [CONTRIBUTING.md](CONTRIBUTING.md) and the [roadmap](docs/ROADMAP.md).

```bash
pip install -e . pytest ruff
ruff check .
pytest -q
```

## Benchmarks

Performance numbers are only quoted with a receipt: see [benchmarks/](benchmarks/README.md)
for the corpus, the runner and every recorded result with its commit hash.

## Roadmap

- [x] CLI with secret, prompt-injection, risky-command and MCP checks
- [x] Unit tests and CI
- [ ] Reusable GitHub Action
- [ ] SARIF output for GitHub code scanning
- [ ] Publish to PyPI
- [ ] Large-scale study across public repositories: findings, false-positive rate, scan time
- [ ] Responsible disclosure process for any live secrets found

## Responsible use

If agentscan finds a live secret in someone else's repository, report it privately to the maintainer. Do not publish it.

## License

MIT
