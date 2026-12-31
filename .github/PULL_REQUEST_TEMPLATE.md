## Summary
<!-- Briefly explain what changed and why. -->

## Type of Change
- [ ] Feature (`feat`)
- [ ] Bug fix (`fix`)
- [ ] Tests (`test`)
- [ ] Documentation (`docs`)
- [ ] CI / tooling (`ci` / `chore`)

## Safety & Correctness Checklist
- [ ] Monetary math uses exact integer `paise` (no floating-point calculations)
- [ ] No real bank integrations, credentials, `.env`, or `*.db` files committed
- [ ] Backend `pytest -v` passes
- [ ] Frontend `npm run typecheck` and `npm run build` pass
- [ ] UI remains honest about synthetic demo data and simulated actions
