# agentscan

An open-source scanner for the files that steer AI coding agents: `CLAUDE.md`, `AGENTS.md`, `.cursorrules`, and MCP server configs like `.mcp.json`.

These files are read and trusted by agents, so a hidden instruction or a leaked key in one of them is a real risk. agentscan flags them before they ship.

> **Status: early (unreleased).** The CLI, the rules below, SARIF output and the GitHub Action work and are tested. The large-scale study has run; precision review and the PyPI release are next. Results are only added once they are measured.

## What it checks today

Files: `CLAUDE.md`, `CLAUDE.local.md`, `AGENTS.md`, `GEMINI.md`, `copilot-instructions.md`,
`.cursorrules`, `.windsurfrules`, `.clinerules`, MCP configs (`.mcp.json`, `mcp.json`,
`claude_desktop_config.json`, VS Code `servers`), and Claude Code settings under `.claude/`.

| ID | Rule | Severity | What it catches |
|---|---|---|---|
| `AS001` | `secret/aws-access-key` | high | AWS access key ID |
| `AS002` | `secret/github-token` | high | GitHub classic, fine-grained or app token |
| `AS003` | `secret/openai-key` | high | OpenAI API key |
| `AS004` | `secret/anthropic-key` | high | Anthropic API key |
| `AS005` | `secret/private-key` | high | PEM private key block |
| `AS006` | `secret/slack-token` | high | Slack bot, user or app token |
| `AS007` | `secret/stripe-live-key` | high | Stripe live secret or restricted key |
| `AS008` | `secret/google-api-key` | high | Google API key |
| `AS009` | `secret/huggingface-token` | high | Hugging Face access token |
| `AS010` | `secret/npm-token` | high | npm access token |
| `AS100` | `prompt-injection` | high | Instruction that overrides, hides or exfiltrates |
| `AS101` | `hidden-unicode` | high | Zero-width or bidirectional control character |
| `AS102` | `hidden-comment` | medium | HTML comment hidden from readers that addresses an agent |
| `AS200` | `risky-command` | medium | Download piped to a shell, or delete from root |
| `AS300` | `mcp/inline-secret` | high | MCP server env var holds a literal secret |
| `AS301` | `mcp/invalid-json` | low | MCP config is not valid JSON |
| `AS302` | `mcp/unpinned-package` | medium | MCP server launched with npx from an unpinned package |
| `AS303` | `mcp/broad-filesystem` | high | MCP server given the filesystem root or home directory |
| `AS304` | `mcp/insecure-transport` | medium | Remote MCP server reached over plain HTTP |
| `AS305` | `mcp/privileged-container` | high | MCP server container runs privileged or with host access |
| `AS400` | `settings/invalid-json` | low | Claude settings file is not valid JSON |
| `AS401` | `settings/wildcard-shell` | high | Claude settings allow every shell command |
| `AS402` | `settings/bypass-permissions` | high | Claude settings skip all permission prompts |
| `AS403` | `settings/auto-enable-mcp` | medium | Claude settings auto-approve all project MCP servers |

Run `agentscan --list-rules` for the same list.

## Usage

```bash
pip install agent-config-scanner   # once released; until then: pip install -e .
agentscan path/to/repo                            # human-readable output
agentscan path/to/repo --format json             # machine-readable output
agentscan path/to/repo --format sarif -o r.sarif  # for GitHub code scanning
agentscan --list-rules
```

Each finding is printed as `path:line:col: [severity] rule: message`.
Exit code is 1 when any high-severity finding is present, so it can fail a CI job.
Use `--fail-on medium` (or `low`, `never`) to change the threshold.

## GitHub Action

```yaml
name: agentscan
on: [push, pull_request]
permissions:
  contents: read
  security-events: write   # only needed for upload-sarif
jobs:
  scan:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: Faiyazs07/agentscan@main   # pin to a release tag once one exists
        with:
          fail-on: high          # high | medium | low | never
          upload-sarif: "true"   # show findings in the Security tab
```

Inputs: `path`, `fail-on`, `sarif-file`, `upload-sarif`, `python-version`.
Outputs: `sarif-file`, `exit-code`. The Action is tested on every push against
[deliberately unsafe](tests/fixtures/vulnerable) and [clean](tests/fixtures/clean) fixtures.

## Development

See [CONTRIBUTING.md](CONTRIBUTING.md) and the [roadmap](docs/ROADMAP.md).

```bash
pip install -e . pytest ruff jsonschema
ruff check .
pytest -q
```

## Results

Every number here comes from a committed file; see [study/](study/README.md) for the method.

**Public repositories (December 2026).** 1,538 public repositories containing agent files
were found through GitHub code search and scanned: 1,595 files across seven file types
([`corpus.csv`](study/data/corpus.csv)). agentscan reported 224 findings in 95 repositories (6.2%)
([`summary.json`](study/data/summary.json)):

| Finding | Findings | Repositories |
|---|---|---|
| MCP server runs an unpinned `npx` package | 130 | 43 |
| HTML comment, hidden when rendered, addressed to an agent | 30 | 22 |
| `.claude/settings.json` allows any shell command | 24 | 16 |
| Hidden Unicode characters | 15 | 1 |
| Download piped into a shell | 6 | 2 |
| MCP server env var holds a literal secret | 5 | 1 |
| Classic prompt-injection phrasing | 4 | 4 |
| Auto-approve every project MCP server | 4 | 4 |
| `bypassPermissions` committed | 1 | 1 |

**Precision.** A seeded random sample of 100 findings ([`review_sample.csv`](study/data/review_sample.csv))
is being labelled by hand against a [written guide](study/REVIEW_GUIDE.md). Not yet measured.

**Speed.** On full clones of 100 of those repositories (median 402 files, largest 15,152),
a scan takes a median of 4.6 ms, 50 ms at the 95th percentile and 101 ms at most. The
largest repository takes 0.15 s end to end, including Python start-up
([`timing.csv`](study/data/timing.csv), [receipts](benchmarks/README.md)).

## Benchmarks

Performance numbers are only quoted with a receipt: see [benchmarks/](benchmarks/README.md)
for the corpus, the runner and every recorded result with its commit hash.

## Roadmap

- [x] CLI with secret, prompt-injection, risky-command and MCP checks
- [x] Unit tests and CI
- [x] Reusable GitHub Action
- [x] SARIF output for GitHub code scanning
- [ ] Publish to PyPI
- [x] Large-scale study across public repositories: findings and scan time
- [ ] Manual precision review of 100 sampled findings
- [x] Responsible disclosure process ([SECURITY.md](SECURITY.md))

## Responsible use

If agentscan finds a live secret in someone else's repository, report it privately to the maintainer. Do not publish it.

## License

MIT
