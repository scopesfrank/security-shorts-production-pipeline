# Security Policy

## What this repository is

A **sanitized technical case study** of a private production system. It documents architecture and
mechanics; it does not ship the live tooling or any production data.

## What is deliberately NOT in this repository

- **No secrets.** No API keys, cookies, OAuth client credentials, refresh tokens or platform
  credentials are kept in this repository. The OAuth refresh token lives locally, outside the repo,
  in the operator's environment.
- **No session data**, no operator/absolute paths, no channel credentials. The channel is
  referenced only by its public URL.
- **No raw voice data, no voice-clone model weights, no embeddings.** A voice embedding is
  biometric-adjacent and is kept out of the repository entirely - only the method is documented
  (see `docs/COMPLIANCE.md`).
- **Code excerpts are sanitized** (`examples/`): placeholders instead of real ids/paths, and only
  the mechanics needed to illustrate the design.

## Reporting a vulnerability

If you find a **real** security issue in this repository's own content (for example, session data
or a secret accidentally included in an example), please report it **privately** via
[GitHub private vulnerability reporting][gh] rather than opening a public issue.

[gh]: https://github.com/scopesfrank/security-shorts-production-pipeline/security/advisories/new

## Scope note

This project is **not** a high-risk AI system under the EU AI Act (public-safety education content,
no biometric identification, no critical infrastructure, no law enforcement). See
`docs/COMPLIANCE.md` for the transparency obligations that do apply (Art. 50).
