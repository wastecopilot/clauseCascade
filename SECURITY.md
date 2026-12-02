# Security and data handling

This is a local single-user hackathon prototype. Bind only to 127.0.0.1; do not expose directly on the internet. Do not use confidential agreements without permission to send extracted text to the selected AI provider. Provider requests may be retained according to provider terms. Never publish .env, keys, virtual environments or the workspace. Review manually imported JSON as untrusted data. Source matching does not prove contractual truth. Do not execute arbitrary Cypher or expose MCP to remote clients. Review dependencies and licensing before deployment.

For a public repository use a clean extraction, check `git status` and `git diff --cached`, and confirm `git check-ignore .env` before committing. Rotate any accidentally exposed credentials.
