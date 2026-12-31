# Threat Model & Security Considerations

## Scope

This threat model covers the **PaisaKavach hackathon demo prototype**. It is **not** a certified financial service or production banking system.

## Trust Boundaries

1. **Untrusted user input (`POST /check`)** — Pasted SMS, WhatsApp messages, URLs, and UPI IDs are treated strictly as untrusted data, never executed, never fetched, and never interpreted as instructions.
2. **Browser ↔ FastAPI boundary** — Input sizes are capped (`MAX_INPUT_LENGTH = 4000`), validated with both Zod (frontend) and Pydantic v2 (backend), and CORS is restricted to configured local origins.
3. **Database boundary** — Parameterized SQLAlchemy ORM queries prevent SQL injection. Foreign keys and check constraints enforce structural integrity.

## Mitigations Implemented in the Prototype

| Threat | Mitigation |
|---|---|
| XSS via malicious pasted messages | React plain-text rendering only; zero `dangerouslySetInnerHTML`. |
| SSRF / drive-by downloads from pasted URLs | Regex-based plain-text URL inspection only; backend never makes outbound HTTP requests. |
| Prompt injection | Core risk checker is 100% deterministic Python rules — zero LLM in the critical path. |
| Double-counting or floating-point rounding abuse | Integer paise exclusively + strict sum invariant assertion. |
| Duplicate or conflicting hold decisions | Idempotency-key replay returns existing state; conflicting transitions return `409 Conflict`. |
| Silent audit log modification | Canonical JSON + SHA-256 hash chaining verified on demand. |
| Secret leakage | `.env` ignored by Git; `.env.example` contains placeholders only; frontend receives only `VITE_API_BASE_URL`. |
| Over-retention of pasted messages | Stores SHA-256 hash + short redacted preview (URLs/phones/codes masked) and supports `DELETE /checks/{check_id}`. |

## What Would Be Required Before Real-World Deployment

1. **Authentication & RBAC** — OIDC/SSO (e.g., Supabase Auth / enterprise IdP) with distinct victim, investigator, and approver roles and MFA.
2. **Authorization & Tenant Isolation** — PostgreSQL Row-Level Security (RLS) and server-side case-level access checks.
3. **External Anchoring of Audit Logs** — Periodic WORM storage or external timestamping so privileged DB admins cannot rewrite the entire hash chain.
4. **Encrypted Secrets & Transport** — TLS everywhere, KMS-managed encryption keys, strict secret rotation.
5. **Legal & Regulatory Compliance** — Alignment with RBI guidelines, DPDP Act 2023 consent/retention/erasure obligations, and institutional legal sign-off on attribution policies.
6. **Independent Security Review** — Penetration testing, dependency scanning, rate limiting, and audit logging of read access.
7. **Authorized Banking Data Feeds** — Real account balances, transaction UTRs, and hold requests require licensed rails (e.g., NPCI/bank APIs); PaisaKavach never pretends to hold these.
