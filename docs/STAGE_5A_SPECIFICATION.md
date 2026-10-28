# Stage 5A — approved non-posting pricing & preview slice

Document: EAZY-S5A-SPEC-001 v1.1 | Status: Implementation authorized 28 Oct 2026
Parent: EAZY-S5-SPEC-001 v1.0 (architecture review draft)
Baseline: Stage 4 merge `65cf4b8cd23d932f031cfae91050df7bdb4f0503`

## Approved business decisions

- Initial and replacement rates begin at **future Malaysian month starts** only. No backdating or intra-month segmentation. This is a Stage 5A-only restriction; later stages retain the product's Owner-selected effective-date requirement.
- Custom rate uses Python Decimal precision **50**. Return exact unrounded RM and whole-sen preview rounded **ROUND_HALF_UP** at the cumulative subtotal. This is not a TNB rounding claim.
- A PARTIAL monthly aggregate may produce an **observed subtotal** if it contains at least one measured, month-allocated delta and has no GAP or blocked epoch affecting the calculation. Missing/baseline-only input is unavailable; an accepted measured zero delta may calculate an actual zero subtotal. Unallocated energy is excluded and clearly warned.
- Read only the Stage 3 **monthly usage aggregate** for calculation. No checkpoint scans or invented splitting. Apply a rate only when a single effective Custom rate covers that month.
- Owner can supersede one pending schedule using `expected_version`; immutable prior revision remains stored. Configuration's mutable record refers to append-only version IDs; historical rate evidence is not overwritten.
- Incomplete TNB has **no numeric estimate**. Show selected/scheduled TNB mode, verification-incomplete reason and an unavailable result.

## Persistence invariant

GET pricing and GET billing/preview never invoke wallet discovery or any mutation of:

`wallets`, `walletOperations`, `ledgerTransactions`, `walletTransactions`,
`financialDecisions`, `financialAuditEvents`.

Even denied/repeated/concurrent preview requests must leave these collections unchanged.
Owner pricing PATCH writes only `pricingPolicies` and create-only `rateVersions`; no amount is charged.
No `outstanding_sen`, billing receivable, journal, financial receipt, posting watermark, final close,
Auto Transfer, notification, device control, payment gateway, production setup or deployment.

## API

- `GET /api/v1/monitoring-points/{id}/pricing` — scoped active, scheduled, historical versions
- `PATCH /api/v1/monitoring-points/{id}/pricing` — Owner-only future period scheduling, expected_version
- `GET /api/v1/monitoring-points/{id}/billing/preview?period=YYYY-MM` — authenticated, read-only observed-usage subtotal

Preview returns `calculation_availability` independently from `usage_completeness`, including
source `aggregate_id` and `aggregate_revision`, `rate_version_id`, `algorithm_version`, period UTC bounds,
warnings, non-posting flag, unrounded RM string, whole-sen preview or `null`, and calculation timestamp.
Identical evidence/version yields identical financial numbers/references; timestamps may differ.
`null` cost does not mean RM0.00. Monitoring-only points can preview without Home wallets.

## Flutter scope

A pricing and estimated-cost entry is available from Monitoring Point details; Owner can schedule
rates. Tenant access is read-only, backend-authorized. Historical financial screens clear protected
rows/cursors on 401/403/404 and require explicit reauthorization from page one. Transient network
failure remains independently retryable.

## Unresolved/deferred

This work does **not** establish billing eligibility, verified meter coverage, TNB official accuracy,
cross-month kWh reconciliation, arrears, bill payment, true bill, production settlement, or physical
cutoff. TNB official golden tests and component rules remain Stage 5C. Monetary obligations remain Stage 5B.

Additional constraints: future rates can produce unavailable current-month costs;
never silently apply upcoming rates to past observations. Financial claims remain simulated-only.

## Development / merge gate

Work must remain on `feat/stage-5a-pricing-preview` and in a **Draft PR**.
Test Python unit and real Firebase Emulator, Flutter widgets/analysis,
Web/Android debug builds, and Windows timezone. Record actual results (including failures).
No merge, auto-merge, production deployment, or FYP1 modification without separate authorization.
