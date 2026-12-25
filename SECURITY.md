# Security policy

## Reporting a vulnerability in agentscan

Please use GitHub's private vulnerability reporting on this repository
(Security tab → "Report a vulnerability"). Do not open a public issue.

## Secrets found by the study

The [study](study/README.md) scans public repositories. When a finding looks like
a live credential:

1. No credential is ever used or tested.
2. The maintainer is told privately: GitHub private vulnerability reporting if the
   repository has it enabled, otherwise the security contact in its `SECURITY.md`,
   otherwise a maintainer's public email. The template is in
   [`study/DISCLOSURE_TEMPLATE.md`](study/DISCLOSURE_TEMPLATE.md).
3. Nothing that identifies the repository or the secret is published. Committed
   study data uses salted repository IDs and masked values.
4. Each report is logged privately (date, channel, response), and only aggregate
   counts are published.

Secrets in public repositories are also subject to GitHub secret scanning and
provider-side revocation; a private report still helps because history keeps the
value even after the file is fixed.
