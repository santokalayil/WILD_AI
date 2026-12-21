# Security

## Never commit secrets

API keys, tokens, `.env` files, private keys, cloud credentials, datasets with personal data.
Real values live outside the repo and are read from environment variables.

Defenses, in order: `.gitignore`, a gitleaks pre-commit hook, a gitleaks CI scan, and GitHub secret scanning with push protection.

## If a secret leaks

1. **Revoke / rotate the key immediately.** Deleting the commit is not enough, history is public and cached.
2. Then clean history if needed.

## Reporting

Open a private security advisory on GitHub for this repo.
