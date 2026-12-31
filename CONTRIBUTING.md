# Contributing to PaisaKavach

Thank you for helping make financial fraud investigation clearer, fairer, and more explainable!

## Core Principles
1. **Exact money only:** Use integer `paise` (`1 INR = 100 paise`) everywhere in the backend. Never introduce floating-point arithmetic for monetary math.
2. **No double-counting:** Preserve `retained + withdrawn + unresolved == disputed_amount_paise` across every tracing edge case.
3. **Honesty first:** Never fabricate bank integrations, police submissions, real account freezes, or calibrated ML probabilities.
4. **Offline-first demo:** Core workflows must run without paid LLM API keys or third-party external services.
5. **Untrusted input safety:** Pasted messages and URLs are plain text only—never fetched, executed, or rendered with raw HTML.

## Local Setup
```powershell
python -m venv backend/.venv
backend/.venv/Scripts/python -m pip install -r backend/requirements.txt
backend/.venv/Scripts/python scripts/reset_demo.py

Set-Location frontend
npm install
```

## Before Opening a Pull Request
- Run backend tests:
  ```powershell
  Set-Location backend
  .\.venv\Scripts\python -m pytest -v
  ```
- Run frontend typecheck and production build:
  ```powershell
  Set-Location frontend
  npm run typecheck
  npm run build
  ```
- Never commit `.env`, API keys, credentials, or local `*.db` files.
- Keep commits focused and descriptive using conventional prefixes (`feat:`, `fix:`, `test:`, `docs:`, `ci:`, `chore:`).
