# Security Policy

This repository is **public**. Only source code and configuration belong here.

## Never commit

- API keys, tokens, passwords, or `.env` files
- Private notes, documents, learning materials, PDFs, or attachments
- Database files (`*.db`, `*.sqlite3`)
- Any user content from `data/`, `uploads/`, `private/`, or `notes/`

## Required local practices

1. Keep secrets in `.env` (gitignored). Start from `.env.example`.
2. Run `./scripts/audit-staged.ps1` before every commit.
3. Enable GitHub **Secret scanning** and **push protection** on the remote repository.
4. Keep pre-commit hooks installed (`pre-commit install`).
5. Use HTTPS in front of the app when exposing it remotely.
6. Review all pull requests; require at least one approval and green CI.

## Reporting a vulnerability

Open a private security advisory in GitHub. Do not post vulnerability details in public issues.
