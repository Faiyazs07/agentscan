# Roadmap

Every item lands as small commits that each pass tests on their own.
Numbers in the README are added only after they are measured, with the
script and data that produced them committed alongside.

## Phase 0 – Foundations
- Lint (ruff) and a CI matrix across supported Python versions
- Stable rule IDs and a rule registry
- Findings carry column and a masked snippet
- CONTRIBUTING and CHANGELOG

## Phase 1 – Detection
- More secret patterns, placeholder allowlist, masking in all output
- Prompt injection: hidden Unicode, HTML comments, exfiltration links, role overrides
- Unsafe tool access: wildcard permissions, permission bypass, unpinned `npx -y`,
  over-broad filesystem servers, plain-HTTP remote servers, privileged containers
- More agent files: `.claude/settings.json`, `.cursor/mcp.json`, `.vscode/mcp.json`,
  `claude_desktop_config.json`, `.github/copilot-instructions.md`, `.windsurfrules`, `.clinerules`

## Phase 2 – CLI
- `--format text|json|sarif`, `--fail-on`, `--exclude`, `--list-rules`
- Inline `agentscan-ignore` suppressions and a `.agentscan.toml` config

## Phase 3 – SARIF 2.1.0 output, validated against the schema in tests

## Phase 4 – Reusable GitHub Action with code-scanning upload

## Phase 5 – Performance
- Directory pruning, benchmark script, measured p50/p95 scan times

## Phase 6 – Packaging and PyPI release via trusted publishing

## Phase 7 – Study
- Collect public repositories containing agent files
- Scan them, storing only masked findings (never raw secrets)
- Manually label a random sample of 100 findings; report precision with Wilson intervals
- Fix false-positive patterns with regression tests and re-measure

## Phase 8 – Responsible disclosure
- SECURITY.md, private report template, disclosure log without secret values

## Phase 9 – Documentation
- Per-rule docs, architecture notes, README with measured results only
