# 3-Minute Judge Demonstration Script

## Pre-demo Checklist
1. Backend running at `http://127.0.0.1:8000` (`GET /health` returns `"status": "ok"`).
2. Frontend running at `http://127.0.0.1:5173`.
3. Click **Reset demo** in the top bar (or run `python scripts/reset_demo.py`) so Asha’s exact `₹10,000` state is fresh.
4. Works 100% offline with **zero LLM API keys** and zero external banking APIs.

---

## Live Script

### 0:00 – 0:20 — Hook & Home (`/`)
- Point out the sticker-book tagline: **"Catch the money, not the innocent."**
- Note the persistent honesty strip: **Demo data — No real bank connection. No real funds are frozen.**
- Hover over **Check**, **Chase**, and **Clear** to show the reactive shield mascot and explain the four connected stages: `CHECK → CHASE → CLEAR → VERIFY`.

### 0:20 – 0:55 — CHECK (`/check`)
- Click **"Electricity scam (₹10,000)"** and click **Check message**.
- Expected result: Coral hero flips to **"Stop! Don't pay"**, gauge sweeps to **`DANGER 92 / 100`**, showing 3 reasons: Threat (`32`), Demand (`26`), Urgency (`24`) + Combo (`10`) = `92`.
- Briefly click **"Safe-looking statement"** → **Check message** → Green **`LOW SIGNS 0 / 100`**, and point out the honest disclaimer: *"Green is not a guarantee of safety."*
- Optional 5-second note: Show **UPI ID (format only)** tab explaining it does format checks without faking identity verification.

### 0:55 – 1:40 — CHASE (`/chase`)
- Click **Open Asha’s ₹10,000 trace**.
- Show the interactive `@xyflow/react` graph with animated rupee coins gliding along the dashed path:
  - **Asha** sends `₹10,000` → **Account A** retains `₹1,000`, forwards `₹9,000` → **Account B** sends `₹2,000` to **Ravi** and `₹7,000` to **Cash**.
- Highlight the exact proof badge: **`Total: ₹10,000 / ₹10,000`** (`₹1,000 + ₹2,000 + ₹7,000 = ₹10,000`, zero double-counting, computed in integer paise).
- Click **Ravi** to open the details drawer showing `₹48,000` prior balance + `₹2,000` incoming = `₹50,000` total, plus expandable optional synthetic ML pattern disclosure.
- Click **Draft my complaint** to show the copyable/downloadable draft marked `NOT FILED`.

### 1:40 – 2:20 — CLEAR (`/clear`)
- Click **Review hold** to open `/clear`.
- Show the headline: **"Ravi stays open! Only ₹2,000 of ₹50,000 is proposed for review."**
- Point to the donut balance jar separating `₹48,000` free to use vs `₹2,000` proposed for review, while `₹7,000` cash is clearly kept separate.
- Click **Approve ₹2,000 hold (demo)** → enter reviewer name `"Judge Demo"` → click **Record demo approval**.
- Show status updates to **`Approved in demo`** with a clear notice that no real bank funds were frozen.

### 2:20 – 2:55 — VERIFY (`/verify`)
- Navigate to **Verify**.
- Show the numbered audit timeline now includes step **5 — Hold approved (demo)**.
- Click **Verify record** → green banner: **"Record integrity verified for the checked entries."**
- Click **Test tamper detection (disposable copy)** → red callout proves altering a field on an in-memory disposable copy breaks verification immediately while the real database chain stays valid!

### 2:55 – 3:00 — Reset & Close
- Mention **Reset demo** restores the exact starting state in one click.
- Close with the 5 differentiators: Explainable tracing, zero double-counting, proportionate review, human oversight, tamper-evident audit trail.

---

## Fallback Steps
- If frontend cannot reach port `8000`, restart backend with `uvicorn app.main:app --host 127.0.0.1 --port 8000` inside `backend/`.
- If browser fonts are blocked offline, `Baloo 2` and `Nunito` fall back gracefully to system sans-serif without breaking layout.
