<div align="center">

# 🛡️ PaisaKavach

### **Catch the money, not the innocent.**

*Explainable fraud-warning checks, exact-paise money-flow tracing, proportionate hold review, and tamper-evident case records — built for India (₹) and understandable even to a 12-year-old.*

[![CI](https://github.com/SymbioteX01/PaisaKavach/actions/workflows/ci.yml/badge.svg)](https://github.com/SymbioteX01/PaisaKavach/actions/workflows/ci.yml)
[![Live Demo](https://img.shields.io/badge/Live%20Demo-Vercel-17245C?logo=vercel&logoColor=white)](https://paisakavach-jade.vercel.app)
[![Python 3.12](https://img.shields.io/badge/Python-3.12-2F6BFF?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-16B978?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React 18](https://img.shields.io/badge/React-18-2F6BFF?logo=react&logoColor=white)](https://react.dev/)
[![TypeScript Strict](https://img.shields.io/badge/TypeScript-Strict-17245C?logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![Tests](https://img.shields.io/badge/pytest-33%20passed-16B978)](backend/tests/)
[![License: MIT](https://img.shields.io/badge/License-MIT-FFC531.svg)](LICENSE)

[**Live App**](https://paisakavach-jade.vercel.app) • [**Quickstart**](#-quickstart) • [**Screenshots**](#-product-tour) • [**Architecture**](#-architecture) • [**API Docs**](docs/api-reference.md) • [**3-Min Demo Script**](docs/demo-script.md) • [**Limitations**](docs/limitations.md)

<br />

<img src="docs/screenshots/01-home.png" alt="PaisaKavach Home Screen — Is your money safe?" width="100%" />

</div>

> **Honesty notice:** PaisaKavach is a **hackathon demo prototype** using synthetic demo data. It has **no real bank or NPCI connection**, makes **no live police or cybercrime submissions**, and **never freezes real funds**. All accounts, people, balances, and transactions shown are synthetic.

---

## 💡 Why PaisaKavach?

When money is lost to an online scam in India, two failures happen at once:
1. **Before paying:** Ordinary people face panic-driven urgency messages and can't quickly see *why* a request looks suspicious.
2. **After paying:** Downstream honest recipients (like a shopkeeper selling goods) risk blanket account freezes over money unrelated to the dispute.

PaisaKavach connects four transparent steps into **one coherent investigation workflow**:

| Stage | Goal | Key Guarantee |
| :--- | :--- | :--- |
| **CHECK** | Spot scam pressure tactics before paying | Offline deterministic rules (`0–100`) + format-only UPI check — **zero LLM API key required** |
| **CHASE** | Trace disputed money, account by account | Exact integer-paise **NetworkX** graph with `FIFO` & `Pro-rata` policies — **zero double-counting** |
| **CLEAR** | Review only the attributed share | Separates `₹2,000` linked funds from `₹48,000` untouched balance — **human approval required** |
| **VERIFY** | Keep an auditable case history | Canonical JSON + **SHA-256 hash-chained audit log** (not a blockchain) with live tamper demo |

---

## 📸 Product Tour

### 1. CHECK — Deterministic Scam-Warning Gauge (`DANGER 92 / 100`)
Inspects pasted SMS, WhatsApp messages, payment requests, and links purely as untrusted text (never fetches or executes links). Also includes a separate **UPI ID (format only)** checker that never fakes identity lookups.

<img src="docs/screenshots/02-check-danger.png" alt="Check Screen — Electricity scam scored DANGER 92 out of 100 with 3 plain-language reasons" width="100%" />

### 2. CHASE — Interactive Exact-Paise Money Flow (`@xyflow/react`)
Follows **Asha's `₹10,000`** through **Account A**, **Account B**, **Ravi**, and **Cash** with animated rupee indicators, click-to-inspect account drawers, FIFO vs Pro-rata switching, cycle detection, and a downloadable **draft-only** complaint summary (`NOT FILED`).

<img src="docs/screenshots/03-chase-graph.png" alt="Chase Screen — Interactive React Flow graph showing Asha ₹10k to Account A, Account B, Cash ₹7k, and Ravi ₹2k" width="100%" />

### 3. CLEAR — Proportionate Hold Review (`Ravi stays open!`)
Shows *why* only `₹2,000` of Ravi's illustrative `₹50,000` balance is proposed for review while `₹48,000` stays free to use and `₹7,000` cash withdrawal is tracked separately. Decisions require explicit confirmation, support idempotency keys, reject conflicting duplicates (`409 Conflict`), and never claim a real bank freeze.

<img src="docs/screenshots/04-clear-proportionate.png" alt="Clear Screen — BalanceJar donut ring showing ₹48,000 free to use and ₹2,000 proposed for review" width="100%" />

### 4. VERIFY — SHA-256 Hash-Chained Audit Record & Tamper Demo
Recomputes every SHA-256 fingerprint across canonical JSON payloads to verify chain integrity, and includes an **in-memory disposable copy** tamper demo that proves edits are caught without mutating the database.

<img src="docs/screenshots/05-verify-tamper.png" alt="Verify Screen — Green Record unchanged banner and red disposable tamper-detection proof" width="100%" />

### 5. Mobile-First Responsive Layout (`375×812`)
Automatic vertical flow graph layout on narrow screens with zero horizontal overflow and a compact bottom pill navigation bar for all five destinations.

<p align="center">
  <img src="docs/screenshots/06-mobile-home.png" alt="Mobile Home screen at 375px" width="42%" />
  &nbsp;&nbsp;&nbsp;&nbsp;
  <img src="docs/screenshots/07-mobile-chase.png" alt="Mobile Chase vertical graph at 375px" width="42%" />
</p>

---

## ⭐ Five Judge-Ready Differentiators

1. **Explainable money tracing** — Every proposed amount traces back through time-ordered synthetic transactions with visible UTC timestamps and references.
2. **Zero double-counting** — Integer-paise invariant enforced mathematically: `retained + withdrawn + unresolved == disputed_amount_paise`.
3. **Proportionate review** — Innocent recipients' unrelated balances are explicitly excluded from review proposals.
4. **Human oversight** — Simulated approvals require confirmation and never trigger an automatic bank freeze.
5. **Tamper-evident evidence** — Deterministic canonical JSON + SHA-256 hash chaining reveals silent edits, broken links, and sequence gaps.

---

## 🧮 Expected Synthetic Demo Results (`case_asha_001`)

| Flow Step | From → To | Amount | Running Explanation |
| :---: | :--- | ---: | :--- |
| 1 | Asha → Account A | `₹10,000` | Disputed payment leaves Asha (`opening: ₹10,000`) |
| 2 | Account A → Account B | `₹9,000` | Account A retains **`₹1,000`** |
| 3 | Account B → Ravi | `₹2,000` | Ravi had `₹48,000` → total becomes **`₹50,000`** (`₹2,000` attributed) |
| 4 | Account B → Cash | `₹7,000` | External cash withdrawal — **cannot be held in an account** |

**Exact reconciliation:** `₹1,000` (Account A) + `₹2,000` (Ravi) + `₹7,000` (Cash) = **`₹10,000`** (0 paise lost, 0 paise double-counted).

A secondary synthetic demo case (**Meera — `₹5,000`**, `case_meera_002`) demonstrates missing destination records surfaced honestly as `unresolved`.

---

## 🏗️ Architecture

```mermaid
flowchart LR
  User["User / Judge Browser"]
  FE["React 18 + TypeScript + Vite\n(Tailwind v4, @xyflow/react, Motion, RoughJS)"]
  API["FastAPI Backend\n(Pydantic v2, narrow CORS, idempotency)"]
  Check["risk_scoring.py\nDeterministic rules + UPI format"]
  Trace["tracing.py\nNetworkX + exact-paise FIFO / Pro-rata"]
  Hold["hold_recommendations.py\nBounded proportionate proposals"]
  Audit["audit_chain.py\nCanonical JSON + SHA-256 chain"]
  ML["account_risk_model.py\nOptional synthetic sklearn demo"]
  DB["SQLite (dev fallback)\nor Supabase PostgreSQL"]

  User --> FE --> API
  API --> Check
  API --> Trace
  API --> Hold
  API --> Audit
  API --> ML
  API --> DB
```

Deep-dive docs: [docs/architecture.md](docs/architecture.md) • [docs/api-reference.md](docs/api-reference.md) • [docs/threat-model.md](docs/threat-model.md) • [docs/limitations.md](docs/limitations.md)

---

## 🧰 Tech Stack

- **Frontend:** React 18, TypeScript (strict), Vite 6, Tailwind CSS v4, Motion (`motion/react`), `@xyflow/react`, `lucide-react`, `roughjs`, `canvas-confetti`, Zod, React Router v7.
- **Backend:** Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2.x, NetworkX, scikit-learn (optional synthetic demo model), `hashlib.sha256`, pytest.
- **Database:** Supabase PostgreSQL ready ([0001_initial_schema.sql](supabase/migrations/0001_initial_schema.sql)) with zero-setup SQLite fallback.
- **CI:** GitHub Actions workflow ([ci.yml](.github/workflows/ci.yml)) running `pytest -v`, `tsc --noEmit`, and `vite build`.

---

## 📂 Repository Structure

```text
PaisaKavach/
├── .github/
│   ├── workflows/ci.yml           # Backend pytest + frontend typecheck/build CI
│   ├── ISSUE_TEMPLATE/            # Bug report & feature request templates
│   └── PULL_REQUEST_TEMPLATE.md
├── docs/
│   ├── screenshots/               # Live desktop & mobile screenshots
│   ├── architecture.md            # System design & invariants
│   ├── api-reference.md           # Full FastAPI endpoint reference
│   ├── demo-script.md             # 3-minute hackathon judge walkthrough
│   ├── threat-model.md            # Security controls & production gaps
│   └── limitations.md             # Honest disclosures & scope boundaries
├── backend/
│   ├── app/
│   │   ├── api/                   # health, checks, cases, holds, demo
│   │   ├── database/              # SQLAlchemy base, session, deterministic seed
│   │   ├── models/                # ORM entities
│   │   ├── schemas/               # Pydantic v2 validation schemas
│   │   └── services/              # money, tracing, risk_scoring, hold_recommendations, audit_chain, account_risk_model, complaint_draft
│   ├── tests/                     # 33 unit & integration tests
│   ├── pyproject.toml
│   └── requirements.txt
├── frontend/
│   └── src/
│       ├── app/                   # App router & CaseContext
│       ├── components/            # Sticker UI kit, SVGs, RiskGauge, BalanceJar, AppShell
│       ├── features/chase/        # MoneyFlowGraph, AccountNode, CoinEdge, AccountDetailsPanel, ComplaintDraftModal
│       ├── hooks/                 # Reduced-motion hook
│       ├── lib/                   # API client, INR formatter, Zod validation, motion presets
│       ├── pages/                 # Home, Check, Chase, Clear, Verify
│       ├── styles/                # Centralized design tokens & Tailwind layers
│       └── types/                 # Shared TypeScript API contracts
├── supabase/migrations/
│   └── 0001_initial_schema.sql    # PostgreSQL / Supabase DDL
├── scripts/
│   ├── reset_demo.py              # CLI idempotent demo seed/reset
│   └── dev.ps1                    # Windows PowerShell launcher
├── .env.example                   # Placeholders only — no secrets committed
├── CONTRIBUTING.md
├── SECURITY.md
└── LICENSE                        # MIT
```

---

## ⚡ Quickstart

### Prerequisites
- **Python 3.11+** (tested on 3.12.10)
- **Node.js 18+** & npm (tested on Node 24)
- **Zero paid API keys required.**

### 1. Clone & configure environment (optional for local SQLite)
```powershell
git clone https://github.com/SymbioteX01/PaisaKavach.git
cd PaisaKavach
Copy-Item .env.example .env
```

For **Supabase PostgreSQL**, apply `supabase/migrations/0001_initial_schema.sql` and set `DATABASE_URL` in `.env`. Otherwise SQLite (`backend/paisakavach.db`) works automatically.

### 2. Install & seed backend
```powershell
python -m venv backend/.venv
backend/.venv/Scripts/python -m pip install -r backend/requirements.txt
backend/.venv/Scripts/python scripts/reset_demo.py
```

### 3. Start backend & frontend
```powershell
# Terminal 1 — FastAPI (http://127.0.0.1:8000)
Set-Location backend
.\.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000

# Terminal 2 — React + Vite (http://127.0.0.1:5173)
Set-Location frontend
npm install
npm run dev
```

*(On Windows, you can also run `./scripts/dev.ps1` after installing dependencies — supports `-BackendPort` and `-FrontendPort` if `8000`/`5173` are busy.)*

---

## 🧪 Tests & Verification

```powershell
# Backend automated suite (33 tests)
Set-Location backend
.\.venv\Scripts\python -m pytest -v

# Frontend strict TypeScript check & production build
Set-Location frontend
npm run typecheck
npm run build
```

Tested scenarios include: exact `₹10,000` Asha trace, partial transfers, missing destinations, insufficient balances, duplicate TX IDs, equal timestamps, graph cycles, overlapping victim claims, FIFO vs Pro-rata mixed funds, Ravi `₹2,000` vs `₹48,000` hold bounding, `92/100` electricity scam / `0/100` benign / UPI format / dedup / malicious text sanitization, hash-chain verification + tamper detection, idempotency, `409 Conflict`, and demo reset reproducibility.

---

## 🔐 Security, Privacy & Honest Limitations

- **Threat model & real-world requirements:** [docs/threat-model.md](docs/threat-model.md)
- **Known limitations & disclaimers:** [docs/limitations.md](docs/limitations.md)
- **Vulnerability reporting:** [SECURITY.md](SECURITY.md)

Key boundaries: no OIDC/RBAC/RLS auth yet, no bank/NPCI/police APIs, hash chain ≠ blockchain (no external WORM anchor), message risk score is rule-based (not a calibrated probability), and the optional `scikit-learn` logistic regression model trains on 240 synthetic rows solely for demonstration.

---

## 🤝 Contributing & License

Contributions are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md).
Released under the [MIT License](LICENSE).
