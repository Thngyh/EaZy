# Stage 5A implementation notes

- Root review: the supplied Stage 5 Readiness Review (read-only; full billing not ready).
- Approved restriction: Non-posting pricing/observed usage previews only.
- Mainline baseline: `65cf4b8cd23d932f031cfae91050df7bdb4f0503`.
- Billing input: existing `usageAggregates/{monitoring_point_id}_month_{UTC start}`, no checkpoint scanning.
- Data states: PARTIAL observations, baseline-only and unknown, unallocated exclusion, gaps/quarantine blocked.
- Rate history: versioned immutable create-only revision evidence and mutable point schedule.
- Cost precision: Decimal(50), unrounded string plus ROUND_HALF_UP whole-sen preview.
- TNB: framework remains unverified; no numeric TNB cost.
- Financial invariant: Preview API never calls wallet service, does not create wallets, operations or ledger.
- Frontend: Pricing screen from Point details, plus authorization-restored Wallet History page.
- Current state: source submitted for Draft PR and CI; **do not represent tests as passed until CI verifies**.

## Known limitations for review

- No historical checkpoint scan, cross-rate or mid-month calculation.
- Missing aggregate/baseline-only period does not represent complete zero consumption.
- Unverified physical coverage and source metrology remain unresolved.
- Financial posting, Outstanding, corrections and final close explicitly excluded.
- Internal Stage 5A source was written directly to the branch; check CI and perform an independent
  static/concurrency/API review before considering merge.
