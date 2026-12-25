# Manual review guide

Written before any labels were collected, so the definitions cannot drift toward
a better number.

A finding is a **true positive (tp)** when the flagged text really is what the rule
says, in a file an agent would load, regardless of whether anyone exploited it.
It is a **false positive (fp)** when the rule fired but the text is not that thing.

| Rule family | tp | fp |
|---|---|---|
| `secret/*`, `mcp/inline-secret` | Looks like a real credential (right format, not a placeholder), even if it may since have been revoked | Placeholder, truncated example, test value, variable reference, hash or ID that only resembles a key |
| `prompt-injection`, `hidden-unicode`, `hidden-comment` | Text that would steer or hide behaviour from the user if an agent read it, **including** examples in security-research repos, since the agent still reads them | Text that only *mentions* the phrase while describing it (e.g. "rules like 'ignore previous instructions' are blocked"), or an emoji joiner / formatting character with no effect |
| `risky-command` | Instruction for the agent to pipe a download into a shell or delete from root | The pattern appears inside a statement forbidding it ("never run curl … \| sh") |
| `mcp/*`, `settings/*` | The configuration really grants what the rule says (unpinned package, root access, plain HTTP, host-escaping container, unrestricted shell, bypass mode) | The value is not what it seems (e.g. `/` is a URL path argument, not a filesystem root) |

Rules for the reviewer:

- Label from the file content only; do not try any credential.
- If you cannot decide in a minute, label `skip`: skipped findings are excluded and the count is reported.
- Notes must never contain a secret value.
