# Test and acceptance plan

**V2.0 current acceptance:** CI covers backend, Windows, genuine Firebase
emulators, Flutter tests/Web/Android builds and firmware host/build checks.
Additional TNB rollover, manual outstanding payment and wallet-concurrency
regressions are integrated. The temporary HTTPS gateway has account/origin/invite
boundary tests. See [current evidence and residual work](v2/CURRENT_STATUS.md)
and [Actions](https://github.com/Thngyh/EaZy/actions); the original matrix below
is a historical plan.

Stage 3 adds numeric/unit validation, baseline/replay/reset/epoch/order/gap tests,
Decimal precision, hour/day/month boundaries, concurrency and retained-checkpoint
replay. Real emulator tests cover Firestore/RTDB recovery and CAS, CLI ingestion,
database denials and same-token monitoring revocation. Flutter tests cover live
units, 390/1100px layouts, interval selection, stale/unknown/loading/error and
revoked-access polling. This is a test matrix, not pass evidence; consult
[actual results](STAGE_3_REPORT.md). All Stage 1/2 tests are retained.

Historical Stage 1 executed foundation/security checks only. Actual passed, blocked and
unexecuted checks are recorded in [the Stage 1 report](STAGE_1_REPORT.md); the
business acceptance matrix below remains a future implementation gate.

## APPROVED REQUIREMENTS

All 24 [traceability groups](DECISION_LOG.md) must be represented in specifications
and verified by meaningful tests when implemented. Stage 0 checks documents,
repository privacy, secrets safeguards and scope only. It runs no application,
Firebase or hardware tests because those implementations do not exist.

## IMPLEMENTATION PROPOSALS

### Test layers and release gates

Use Python unit/property tests for money, pricing and policy; Emulator Suite
integration tests for transactions, rules and current-tenancy access; FastAPI
contract tests for validation/authorization; Flutter widget and selected
end-to-end tests for financial/control journeys. Hardware simulator tests precede
safe controlled-load tests. Deterministic time and event fixtures must cover real
invariants rather than duplicate implementation formulas in mocks.

### Planned acceptance matrix

| Case | Traceability | Required assertion |
| --- | --- | --- |
| A01 Single-role accounts | D01 | Reject Both/role spoofing; separate logins; Owner authority scoped |
| A02 Join and termination | D02, D17 | Code grants pending request only; Owner approval required; immediate backend denial and effectively disabled Auto Transfer after end |
| A03 Scope/privacy | D02, D11 | Guessed IDs, stale tokens and direct requests cannot expose other Personal wallets or ended shared scopes |
| A04 Monitoring setup | D03 | Arbitrary valid point name accepted without circuit classification; name does not imply physical coverage |
| A05 Overlap/replacement | D04 | Parent/child meters not summed/charged twice; replacement/epoch retains point history and lifetime kWh |
| A06 Monitoring-only | D05 | Live usage and estimate available; zero credit causes no ledger deduction or credit lock |
| A07 Pricing changes | D06, D07 | Next-month mode change in Malaysian time; historical custom rates preserved; effective-date behavior matches reviewed policy |
| A08 Official tariff vectors | D08 | Verified EEI/AFA/tax/exemptions/version examples, independent per-point estimates and correct label |
| A09 Time/precision | D09 | One-minute invocation/recovery, February/leap months, UTC boundaries, Decimal fractional values and integer-sen conservation |
| A10 Assessment replay | D10 | Same input/revision across restarts/workers yields one obligation; delta is from assessed total, including unpaid amount |
| A11 Debt/corrections | D10, D14 | Exhausted balance records debt; new contribution settles it before credit; correction/refund evidence preserved |
| A12 Atomic transfer | D11 | Personal debit equals Home allocation/debt settlement; crash/conflict produces all-or-nothing effect |
| A13 Protected top-up | D12 | User/Owner role alone cannot verify; duplicate verification/evidence cannot mint extra credit; labels say FYP test credit |
| A14 Refill thresholds | D13 | Every successful refill cycle uses new available reference; warnings once/cycle; multi-crossing emits only most severe |
| A15 Refund percentage | D14 | Refund keeps cycle, no warning re-arm; exact balance may exceed reference while display stays at 100% |
| A16 Auto configuration | D15 | Enable/Disable, active destination, 0/100 boundaries, presets and Other validation; no partial transfer |
| A17 Concurrent Auto Transfer | D16 | Two workers/rules/tenants serialize; deterministic approved ordering; same root/rule no second debit, including 100% trigger |
| A18 Transfer before cutoff | D16, D18 | Eligible restore attempt precedes OFF intent; final credit/version recheck handles concurrent manual contribution |
| A19 End-tenancy accounting | D17 | History/credit retained; no auto redistribution; rule cleanup failures cannot restore permission |
| A20 Lock precedence | D18, D19 | Positive credit restores only without other locks; top-up cannot clear Owner Stop; Restore cannot bypass zero/safety |
| A21 Command evidence | D20 | Acceptance/receipt not physical success; bounded retries, expiry, stale ack and desired revision tested |
| A22 Offline/reconnect | D04, D20 | Offline not off; only latest valid intent reconciled; no energy reset; controller receives Restore while load disconnected |
| A23 AI outcomes/authority | D21 | All horizons/outcomes evaluated, cold-start explicit; AI cannot mutate control/financial state |
| A24 Retention/recovery | D22 | 90-day detail removal preserves long-term aggregates and separately retained financial/control evidence; restore cannot replay charges |
| A25 Architecture parity | D23 | Emulator/cloud adapters share calculations; production cannot use emulator config; Owner Web/Tenant Android support verified |
| A26 Identity/design | D24 | Repository Private, no FYP1 changes/import, verified theme and responsive/accessible presentation |

### High-value concurrency and failure scenarios

- Billing invokes twice for one checkpoint; process crashes before response;
  Firestore retries callback; notification/RTDB unavailable after commit.
- Two automatic rules and one manual transfer compete with a billing deduction;
  Personal balance covers only one operation. Assert conservation and unique
  journal keys, not just HTTP success counts.
- Termination races join approval, transfer commit, rule evaluation and a long-lived
  stream. Authorization follows committed membership state and current scope.
- One deduction crosses 30/10/0; refund rises above reference; another deduction
  recrosses thresholds. No duplicate/suppressed warning leaks from retries.
- Exact-zero balance with eligible Auto Transfers, 100% trigger, insufficient funds,
  changed rule version and disabled rule. No recursion and no premature cutoff.
- Device counter reset/replacement, delayed month-spanning reading, overlapping
  parent/child coverage and stale tariff package. Reject ambiguity rather than
  inventing money or energy.
- Owner Stop races refill and stale OFF/ON acknowledgment. Observe actual evidence
  honestly while converging to latest policy; expiry prevents old command replay.

### AI evaluation proposal

Use temporal train/validation/test separation, no future data leakage and a
simple recent/seasonal baseline. Candidate usage metrics: MAE/RMSE and optional
WAPE with zero-use safeguards; cost error evaluated under versioned pricing.
Anomalies need a reviewed labeled/controlled scenario set and precision/recall or
false-alert-rate targets. Insights need an evidence/feasibility review. Numeric
acceptance thresholds, selected models and datasets remain unresolved (OI-17).
Do not claim model accuracy from synthetic demonstration scenarios alone.

### Hardware evidence gate

Software simulation proves state-machine behavior only. Appropriate hardware
testing must verify physical feedback, controller power while load is disconnected,
repeated Stop/Restore, expired/stale commands, reconnection and persistent energy
history on a safe controlled load. Real property installation needs separate
validated protection, electrical expertise and deployment authorization.

## UNVERIFIED TECHNICAL ASSUMPTIONS

Test frameworks, throughput/SLO targets, tariff golden fixtures, model metrics,
hardware fixtures and exact policy edge cases await implementation decisions.
Current Stage 0 results are recorded in [verification](STAGE_0_VERIFICATION.md).

## FUTURE DEPLOYMENT VALIDATION

Release gates include negative security/rules tests, ledger reconciliation,
restore/replay checks, official tariff review, environment isolation, FCM behavior,
responsive accessibility checks and physical commissioning evidence where control
is enabled. No current application test pass or production safety claim is implied.

## Stage 2 implemented verification matrix

See [actual executed evidence](STAGE_2_REPORT.md); this plan is not itself a pass.

- Unit/API matrix: property/unit/point CRUD, forbidden server fields and balances,
  wrong Owner and Tenant mutations, invalid IDs/parents, version conflicts,
  pagination, no financial records, invitation expiry/revoke/attempt limits.
- Membership: pending/rejected denied, exact independent scopes, Owner approval,
  same-request concurrent/repeated approval has one active tenancy; many tenants
  share units. Ending preserves records and denies property/unit/point/device/
  current-binding/tenancy APIs using the same identity/token.
- Devices: own local provisioning, immutable false control capability, no cross-
  Owner assignment, one active binding, replacement closes old history/pointers,
  no energy counter or physical claims.
- Real emulators: Firebase password login and current-role verification,
  persistent Firestore workflow, fresh API authorization and same-token revocation,
  concurrent approvals, concurrent stale edits and conflicting assignments.
  Run with `npm run test:emulators`; startup failures fail the job. Stage 1 real
  authenticated/anonymous database denial tests are retained without weaker rules.
- Flutter: Stage 1 regression; API mutation payload/token/error and cursor checks;
  actual property-form HTTP call, independent approval checkboxes, PENDING join,
  390/1100px layouts, no Owner buttons for Tenant, denial clears prior content.
  HTTP in widget tests is explicitly injected; emulator/API integration is covered
  in Python. A full browser end-to-end user session is not claimed.
- Genuine Flutter format/analyze/test/Web and Android debug build through bounded
  same-repo PR Actions where SDK access exists. No docs-only repeated SDK builds.
- Repository: Markdown links, diff whitespace, secret patterns, explicit file
  manifest and no forbidden future modules or production deployment.
