# Stage 5B readiness review

Document: EAZY-S5B-READINESS-001 v0.1

Reviewed: 28 October 2026 (Asia/Kuala_Lumpur)

Status: IMPLEMENTATION PROPOSAL — ready for specification review, not implementation approval

## Verified baseline and authorization

- Repository [Thngyh/EaZy](https://github.com/Thngyh/EaZy) was verified PRIVATE, default branch `main`.
- `main` is `15037f05be3bf746e841bfebe6fafb9a3f7cad0f`, the merge of [Stage 5A PR #8](https://github.com/Thngyh/EaZy/pull/8).
- Stage 5A's final pre-merge source `914e8a15a8da4a16cbb773da035f4eff17e045f7` had a successful
  [full CI run](https://github.com/Thngyh/EaZy/actions/runs/40656104761). This is inherited evidence,
  not a new execution of this review and not Stage 5B validation.
- The user authorized proceeding with specifications/readiness after the local pre-implementation
  review. Work is restricted to documentation on `docs/stage-5b-specification`, a Draft PR,
  no implementation/merge/deployment and no Stage 5C work.
- This review inspected the baseline's actual Python models/services, transaction adapter,
  telemetry allocation, pricing and existing specifications. It does not assume an untracked
  parent Stage 5 architecture draft is a source of additional implementation permission.

## Findings and proposed reconciliation

| Finding at the verified baseline | Evidence | Proposed action / gate |
| --- | --- | --- |
| Aggregates are always `PARTIAL`, `complete=False`; live coverage is `UNVERIFIED` | [telemetry models](../backend/src/eazy/telemetry/models.py), [aggregation](../backend/src/eazy/telemetry/aggregation.py) | P01 proposes distinct synthetic financial evidence. Current aggregates stay preview-only; no eligibility flag shortcut. |
| A boundary-crossing delta can remain UNALLOCATED, and gaps/reset epochs remain unresolved | [Stage 3 evidence policy](STAGE_3_TELEMETRY.md) | Block ordinary telemetry billing. Synthetic manifests must explicitly allocate exact boundary coverage; physical reconciliation stays future work. |
| Stage 5A computes observed subtotals independently of billing eligibility | [pricing service](../backend/src/eazy/pricing/service.py), [5A specification](STAGE_5A_SPECIFICATION.md) | Preserve GET preview and its no-wallet/no-posting invariant; introduce a separately qualified assessment path only after approval. |
| Financial simulation guards and current point/tenancy authorization already exist | [wallet service](../backend/src/eazy/wallets/service.py), [management service](../backend/src/eazy/management/service.py) | Reuse them; propose an additional default-off billing switch and independent operator allowlist. |
| `WalletService.post` handles wallet deltas plus at most one balancing counter | [posting implementation](../backend/src/eazy/wallets/service.py) | Extend a shared transaction-local posting primitive for receivables and allocation evidence; do not compose independently committed operations. |
| Transfers, direct Home top-up approval and Owner credit currently increase available balance directly | [wallet service](../backend/src/eazy/wallets/service.py) | P05 requires debt-first allocation on all three paths, preserving verifier/recent-auth semantics and existing idempotency. |
| Existing operations are already finalized historical outcomes | [Stage 4 contract](STAGE_4_WALLETS.md) | Replays cannot apply a new allocation to an old posted operation. Pending approvals allocate using current state at posting. |
| Prepaid disable currently blocks funded wallets, but there is no debt guard | [management service](../backend/src/eazy/management/service.py) | P06 adds debt/enrollment checks in the same transaction; no debt discard or silent re-enrollment. |
| Device binding/ingestion do not know about a synthetic billing enrollment | [management service](../backend/src/eazy/management/service.py), [telemetry service](../backend/src/eazy/telemetry/service.py) | P01 requires enrollment versus binding/ingestion serialization on the point; enrollment must not be bypassable by racing writes. |
| Wallet projection contains available credit, no billing outstanding/reference-cycle state | [wallet models](../backend/src/eazy/wallets/models.py) | Add debt/cycle projections and explicit unavailable legacy values after approval; never backfill invented cycle history. |
| UnitOfWork buffers writes and Firestore supports create-only evidence | [Firestore adapter](../backend/src/eazy/management/firestore.py) | Reuse reads-before-flush, stable retry identities and atomic commit; extend immutable collection protection and test adapters. |
| Flutter financial history already clears state on authorization denial | [wallet UI](../apps/flutter/lib/wallets/wallets.dart), [widget tests](../apps/flutter/test/wallets_test.dart) | Extend the same behavior to proposed billing views, with no frontend financial authority. |

No deduction worker, billing period state, outstanding allocator, synthetic eligibility protocol,
correction handler or new billing UI was implemented by this review.

## IMPLEMENTATION PROPOSALS — decisions to approve

The detailed design and worked accounting are in [EAZY-S5B-SPEC-001 v0.1](STAGE_5B_SPECIFICATION.md).
P01–P11 all remain proposed. The following are the most consequential tradeoffs:

1. **P01: choose the input boundary.** Recommended first slice is an explicitly isolated,
   emulator-only synthetic scenario. It proves software accounting but does not consume normal
   Stage 3 telemetry. Choosing live telemetry instead requires an approved reconciliation,
   allocation/coverage and eligibility design before any financial assessment.
2. **P02/P03: choose arithmetic and effective dates.** Reusing Decimal(50)/cumulative HALF_UP and
   future-month-only Custom rates keeps this slice bounded. These extend 5A choices only if
   explicitly approved for 5B; they do not resolve general intra-month pricing or TNB rounding.
3. **P04/P05/P08: choose allocation.** Recommended oldest-period-first settlement, cancellation
   of original unpaid debt before refund, and use of that refund against other debt require
   approval. Contributions/refunds retain their gross amount and distinct settlement legs.
4. **P06/P07: choose debt lifecycle and cycles.** Recommended no discretionary debit while debt
   exists, no prepaid disable with funds/debt, and a zero-reference/unavailable-percentage cycle
   for debt-only funding. Notification delivery remains outside this slice.
5. **P09/P10/P11: choose invocation, schema and limits.** Recommended separate scoped local
   operator capability, bounded due sweeps, signed receivable mapping and 12-open-period limit.
   These are implementation proposals, not claims about current runtime support or capacity.

## Proposed accounting walkthroughs

All values are synthetic sen under Custom RM0.50/kWh. They are design acceptance vectors,
not results from an implemented Stage 5B evaluator.

| Vector | Initial / input | Required result |
| --- | --- | --- |
| Cumulative difference | U=2.000 then 2.400 kWh | A=100 then 120; second delta=20, independent of previous C |
| Fractional rounding | U=0.010 then 0.020 kWh | A=1 then 1; second delta=0, not two separately rounded minute costs |
| Insufficient credit | New A=300, B=100 | C=100, D=200, B=0; assessment progresses by 300 |
| Exact replay after exhaustion | Same evidence as previous row | No new A/C/D/ledger effect; original result returned |
| Debt-first refill | D=200, B=0, new contribution t=500 | s=200, B=300, D=0, source debit=500, proposed new reference=300 |
| Debt-only refill | D=200, B=0, t=100 | D=100, B=0, full contribution visible, reference=0 and percentage unavailable |
| Partial correction | Original A/C/D=300/100/200, reduce A to 250 | Cancel 50 unpaid; A/C/D=250/100/150, no cash refund |
| Cross-period correction | Original A/C/D=300/100/200; other D=50; reduce original A to 50 | Cancel original unpaid 200, gross refund 50, settle other debt 50; original A/C/D=50/50/0, B=0 |
| Fully paid correction | A/C/D=120/120/0, B=0; new A=110, no other debt | A/C/D=110/110/0, Home B=10, reference cycle unchanged |

The specification defines account-entry signs for every leg. Always assert that each journal
sums to zero, that allocation sums match its root, and that projected A/C/D/B reconcile to the
retained ledger. A successful API response alone is not sufficient verification.

## Proposed test matrix — all application tests NOT RUN for Stage 5B

| ID | Layer | Required invariant / failure scenario |
| --- | --- | --- |
| B01 | Unit and emulator | Default-off billing switch, non-loopback/cloud configuration, unlisted operator, wrong role/Owner and inactive scope cannot enroll or create assessments/corrections. Existing Stage 4 guard remains intact; test-verifier permission alone is insufficient. |
| B02 | Unit and emulator | Stage 3 PARTIAL/UNALLOCATED/gap/reset, missing/baseline-only data and unverified normal telemetry cannot be qualified by an ordinary API or by editing a request flag. |
| B03 | Emulator concurrency | Enroll versus binding/ingestion/prepaid edit has one valid serialized result; enrolled points reject telemetry and evaluation rejects changed enrollment/point state. |
| B04 | Unit and API | Fixed-point bounds, NaN/exponent/float rejection, Decimal precision, cumulative rounding and explicit measured zero; absence is not zero. |
| B05 | Unit and emulator | Exact evidence replay, worker restart, lost response and concurrent duplicate invocation yield one assessment and financial effect. Changed payload under an old ID conflicts. |
| B06 | Emulator | New evidence creates cumulative differences from A, not C; insufficient funds preserve full assessed watermark and no negative balance. |
| B07 | Emulator | All Home credits settle debt first: transfer, approved direct top-up and Owner credit, including after new assessment is disabled. A debt-only contribution retains its Home history/receipt association despite zero available delta. Personal funding does not settle unrelated Home debt. |
| B08 | Emulator | Legacy posted/failed operation replay is unchanged; a pending top-up uses current debt and authorization on approval, retaining verifier separation. |
| B09 | Emulator concurrency | Two contributions and an assessment serialize with no double collection, negative source balance or lost allocation; assert valid serial outcomes, not arbitrary timing order. |
| B10 | Emulator concurrency | Tenant termination versus transfer/approval, prepaid disable versus assessment, and correction versus new evidence recheck current versions/scope. |
| B11 | Unit and emulator | Correction vectors above, duplicate correction, positive correction, foreign original assessment and changed historical rate; no refund above net collected amount. |
| B12 | Emulator | Original-period cancellation plus refund-to-other-debt settlement is atomic; retained evidence and projections reconcile after retries/failures. |
| B13 | Emulator failure injection | Fail during root writes: no partial A/C/D/B, operation, allocation, journal, receipt or progress commit. Separately committed sanitized denial auditing may exist; it is not financial progress. |
| B14 | Emulator | Every journal balances, receivable balances negate period debt, retained income/assessment matches net A, and collection/refund allocations match C. |
| B15 | Unit and emulator | Amount/refund/period limit overflow and thirteenth open period fail closed; allocator does not settle only a truncated page or clamp amounts. |
| B16 | Emulator rules | Direct anonymous/authenticated client reads/writes to new billing records denied; immutable evidence cannot be overwritten through repository primitives. |
| B17 | Unit and emulator | Malaysia UTC 16:00 boundary, leap February, exact-boundary evidence, pending supersession and historical rate snapshot; no fabricated cross-boundary allocation. |
| B18 | Unit and emulator | One-minute due sweep with fake clock, duplicate due slot, restart/catch-up and missing evidence; no invented minute samples or public scheduler authority. |
| B19 | API and emulator | Monitoring-only points and all pricing/preview GETs create no wallets, debt, journal, watermark or financial audit, including denied/repeated/concurrent requests. |
| B20 | Flutter and API | Assessed/collected/outstanding/available/preview labels remain distinct; debt-only funding and zero reference render without division by zero. |
| B21 | Flutter and API | 401/403/404 clear billing rows/cursors and restart explicitly from page one; transport retry keeps its cursor without duplicate rows. Personal contributor details remain private. |
| B22 | Repository / CI | Preserve Stage 0–5A regression tests and rules; Ruff/mypy/Python/emulators, Windows runtime-only timezone, Flutter format/analyze/widgets/Web/Android and repository safeguards. |

Inspect emulator transaction/query behavior for the maximum allocation/correction case and
record write counts, indexes and retries. No production performance benchmark is implied.
Read-only paths have a stronger no-financial-write invariant than separately audited rejected
financial mutations; tests must not conflate those two contracts.

## Implementation work order after separate authorization

1. Record the approved specification version and P01–P11 decisions (including replacements)
   in contributor instructions and the decision/open-issue registers; refresh latest `main`.
2. Establish default-off operator/simulation boundaries and immutable synthetic evidence,
   enrollment isolation and fail-closed input tests before enabling a posting path.
3. Implement period state, assessment identity, shared transaction-local journals and collection;
   prove arithmetic, replay, concurrency, reconciliation and rollback.
4. Integrate every Home credit/debit/prepaid path and legacy operation behavior; prove debt-first
   settlement and cycle semantics before exposing outstanding in the UI.
5. Implement approved correction/refund allocation, scoped read APIs and Flutter views, retaining
   the independent Stage 5A preview and Stage 4 privacy/verification paths.
6. Run the matrix and unchanged CI, record actual failures/blocked/skipped checks, review the
   dedicated implementation Draft PR, and stop for separate merge authorization.

This sequence is a proposal, not permission to execute these steps now. If live telemetry is
selected instead of P01's synthetic boundary, step 2 must include a separately approved real
allocation/qualification design; this document supplies no shortcut around that blocker.

## Actual validation of this documentation slice

Source inspection and the baseline/privacy/branch checks above were executed. The repository
Markdown-link/secret-pattern safeguard passed: 146 selected files and 189 local Markdown links.
The diff whitespace check passed. A document consistency check verified that P01–P11 appear
in both the specification and open-issue register, checked the nine scenario walkthroughs and
nine balanced signed-journal vectors. The final change allowlist is restricted to `AGENTS.md`,
`docs/DEVELOPMENT_PLAN.md`, `docs/DECISION_LOG.md`, `docs/OPEN_ISSUES.md`,
`docs/STAGE_5B_SPECIFICATION.md` and `docs/STAGE_5B_READINESS.md`.
These are document consistency checks only, not application tests.

The first staged whitespace check detected five Markdown hard-break lines with trailing
spaces in the two new documents. They were replaced with blank-line paragraph separators;
the final staged whitespace check then passed.

**New Stage 5B application tests executed: 0.** No implementation exists in this slice. Python,
Firebase Emulator, Flutter analysis/widgets and Web/Android builds were not rerun for documentation;
the workflow's path filter does not select these documentation-only changes. No new Stage 5B
CI pass, financial simulation execution, deployment or production readiness is claimed.

## Unresolved and future gates

The [open-issue register](OPEN_ISSUES.md) tracks the P01–P11 decisions without promoting them to
approved rules. General intra-month rate dates, telemetry reset/late-data reconciliation, verified
coverage/overlap, month-final close/correction deadlines, official tariffs, production scheduler,
IAM, retention/backup and real hardware/payment behavior remain unresolved or separately staged.

Specification review can proceed now. Financial implementation is blocked on explicit scope
approval and a decision on the input/qualification boundary; production remains outside scope
regardless of any future synthetic-emulator test success.
