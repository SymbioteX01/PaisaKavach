# Security Policy

## Scope Notice
PaisaKavach is a **hackathon prototype** using synthetic demo data. It is **not** a certified financial service, does not connect to banks or NPCI, and does not process real funds or sensitive personal banking records.

## Reporting a Vulnerability
If you find a security issue (for example, XSS, injection, CORS misconfiguration, secret exposure, or audit-chain bypass):
1. Please **do not** open a public issue containing exploit details or credentials.
2. Report it privately to the repository owner via GitHub Security Advisories on this repository.
3. Include clear reproduction steps and expected vs actual behavior.

## Built-In Prototype Controls
- Plain-text handling of pasted messages & URLs (never fetched or executed).
- Input validation with Pydantic v2 (backend) and Zod (frontend) with max length caps.
- Parameterized SQLAlchemy queries with foreign-key & check constraints.
- Narrow configurable CORS origins.
- Minimized storage of check inputs (SHA-256 hash + short redacted preview) with deletion support.
- See [docs/threat-model.md](docs/threat-model.md) for full details and production requirements.
