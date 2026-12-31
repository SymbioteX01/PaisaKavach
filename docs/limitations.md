# Known Limitations & Honest Disclosures

1. **Synthetic Demo Data Only** — Asha, Account A, Account B, Ravi, Meera, Account X, Kiran Store, and all transactions/balances are synthetic demonstration records.
2. **No Real Bank or Payment Integration** — PaisaKavach does not connect to any bank, NPCI, UPI switch, police station, or cybercrime portal.
3. **No Real Freezes or Enforcement** — Clicking "Approve hold (demo)" records a simulated approval in the local database and audit log only. No funds are frozen.
4. **Risk Score ≠ Calibrated Probability** — The `0–100` message warning score is a transparent, rule-based warning index. A green result means no configured warning signs matched, **not** that a message is guaranteed safe.
5. **UPI Check Is Format-Only** — Offline pattern checking validates `name@handle` syntax and flags common lure keywords. It cannot verify account ownership or real identity.
6. **Attribution Policy Requires Legal Validation** — FIFO (default) and Pro-Rata are demonstrative accounting policies. Neither is universally legally binding across jurisdictions or disputes.
7. **Hash Chain ≠ Blockchain** — The audit log detects single-entry edits, sequence gaps, and broken links. It does **not** prove underlying real-world transactions are authentic, nor does it prevent a privileged administrator with full database write access from rewriting the entire chain from scratch unless externally anchored.
8. **Synthetic ML Model Only** — The optional `scikit-learn` logistic regression model trains on 240 generated synthetic examples. Its held-out synthetic metrics must not be presented as real-world fraud detection accuracy, and it must never be used to accuse or block an account holder.
9. **Local Prototype Auth Model** — To keep the hackathon demo zero-friction, the prototype uses a demo reviewer label rather than multi-user authentication. Production deployments require real auth, RBAC, and tenant isolation.
10. **Complaint Draft Is Draft-Only** — Generating a complaint draft produces a downloadable `.txt` summary marked `NOT FILED`. Real Indian fraud incidents should be reported directly to the victim's bank, helpline `1930`, or `cybercrime.gov.in`.
