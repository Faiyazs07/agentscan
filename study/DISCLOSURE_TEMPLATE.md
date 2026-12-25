# Private disclosure template

Send privately (see `SECURITY.md` for the channel order). Never include the full secret.

---

**Subject:** Possible exposed credential in `<owner>/<repo>`

Hi,

While researching AI agent configuration files in public repositories, I found
what looks like a live credential in your repository:

- File: `<path>` (line `<n>`), commit `<sha>`
- Type: `<e.g. GitHub token / OpenAI key>`, beginning `<first 4 characters>…`

I have not used or tested it. Because the value is in git history, removing the
file is not enough: please **revoke or rotate the credential** with the provider,
then consider removing it from history.

I am not publishing anything that identifies your repository. Happy to answer
questions.

Thanks,
`<name>`

---
