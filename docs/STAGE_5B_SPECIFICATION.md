# Stage 5B — Custom simulated assessment and debt settlement

Document: EAZY-S5B-SPEC-001 v0.1

Status: IMPLEMENTATION PROPOSAL — documentation authorized; implementation not authorized

Reviewed: 28 October 2026 (Asia/Kuala_Lumpur)

Baseline: Stage 5A merge `15037f05be3bf746e841bfebe6fafb9a3f7cad0f`, [PR #8](https://github.com/Thngyh/EaZy/pull/8)

## Authority and purpose

The user's instruction to continue after the Stage 5B pre-implementation review authorizes
preparing this specification and the [readiness review](STAGE_5B_READINESS.md). It does not
authorize financial implementation, merging this documentation PR, deployment or Stage 5C.
Sections labelled APPROVED REQUIREMENTS inherit existing product decisions; all Stage 5B
design choices below remain proposals. No existing feature has been changed by this document.

The proposed slice connects qualified **synthetic simulation evidence** to Custom assessments,
partial collection, outstanding obligations, debt-first funding, and referenced corrections.
It deliberately separates financial-engine verification from qualifying real telemetry for charging.
It must not promote a Stage 5A observed subtotal into a financial assessment.

## APPROVED REQUIREMENTS — inherited constraints

- Preserve the Python/FastAPI service/repository architecture, Flutter, current Owner/Tenant
  identities, point/property/tenancy relationships, private repository and emulator safeguards.
- Each prepaid Monitoring Point has its own Home Wallet. Monitoring-only points incur no
  deductions or outstanding obligations and cannot trigger automatic credit-zero cutoff.
- Financial authority stays on the backend. Use Decimal calculation and integer-sen balanced,
  immutable journal entries; no negative Personal or Home available balance.
- Assess cumulative cost differences, including previously unpaid assessed amounts. Repeated
  input/revision must not create another obligation or financial effect.
- New Home funding settles outstanding charges before becoming available credit. Preserve
  contributions, history, idempotency and current transaction-scoped authorization.
- Refunds belong to Home, preserve the reference cycle and retain original financial evidence.
  Ending a tenancy does not delete point funds/debt or redistribute balances.
- Malaysian calendar months, one-minute evaluation target and retained rate/algorithm evidence
  remain product requirements. Offline/missing input is unknown, not measured zero.
- Stage 3 PARTIAL/UNALLOCATED/reset evidence cannot be consumed as a complete period without
  approved reconciliation/allocation rules. Stage 5A GET pricing and preview stay non-posting,
  with no wallet discovery or financial writes, even for repeated or denied reads.
- A scheduled TNB mode cannot silently fall back to Custom. Stage 5C tariff verification remains
  separate; this slice supplies no numeric TNB assessment.

Sources: [billing](BILLING_SPECIFICATION.md), [wallets](WALLET_AND_AUTO_TRANSFER_SPECIFICATION.md),
[Stage 3](STAGE_3_TELEMETRY.md), [Stage 4](STAGE_4_WALLETS.md), [Stage 5A](STAGE_5A_SPECIFICATION.md).

## IMPLEMENTATION PROPOSALS — decisions requiring approval

Approval must identify the decision IDs below and this document version. A decision to defer
an item also defers affected behavior; it must not leave that behavior enabled with guessed rules.

| ID | Recommended decision for the first Stage 5B slice | Consequence / alternative |
| --- | --- | --- |
| S5B-P01 | Financial execution only for explicitly isolated emulator simulation points with immutable synthetic, contiguous interval evidence | Existing Stage 3 observations remain preview-only. Alternatively, first authorize telemetry reconciliation/eligibility as a separate prerequisite. |
| S5B-P02 | Reuse Decimal(50), bounded fixed-point input and cumulative ROUND_HALF_UP sen for Custom simulation | Extend the 5A arithmetic choice explicitly to 5B; no TNB rounding claim. |
| S5B-P03 | Retain future-Malaysian-month Custom scheduling for this bounded slice; snapshot the effective rate | This is a new proposed 5B restriction, not an automatic extension of 5A approval. Intra-month effective dates remain a later requirement requiring allocation/segmentation. |
| S5B-P04 | Separate assessment, collection and outstanding; maintain per-period balances and collect oldest period first | Deterministic order is `(period_start, period_id)`; collection never advances assessed cost. |
| S5B-P05 | Route every Home credit path through atomic debt-first allocation, including direct top-up approval and Owner credit | Preserve each path's existing authorization and idempotency; Personal funding is unchanged. |
| S5B-P06 | Prevent ordinary Owner debit adjustments from reducing available credit while debt exists; they cannot erase debt | Correct obligations only through evidence-backed corrections; reject prepaid disable while credit or debt remains. |
| S5B-P07 | Persist reference-cycle metadata on successful positive Home funding; debt-only refill creates a zero-reference cycle with percentage unavailable | Never display 100% for zero reference. Threshold delivery and Auto Transfer remain deferred. |
| S5B-P08 | Corrections cancel original-period unpaid debt first, then refund original collected excess; refund credit settles other debt before any remainder becomes available | Preserve correction and settlement legs separately; no Personal refund and no reference reset. Cross-period netting requires explicit approval. |
| S5B-P09 | Add a separately allowlisted local billing operator capability, current Owner role and own-point scope; no public assessment POST route | The capability is neither a third app role nor an automatic consequence of Owner/test-verifier status. |
| S5B-P10 | Use bounded operator-driven due evaluation/catch-up at a one-minute target; no hosted scheduler or month-final close | Prove simulated cadence/restart behavior only; final close, production timing and late telemetry reconciliation remain open. |
| S5B-P11 | Adopt the proposed account signs, evidence schema, bounded transaction plan and numeric limits below | These require implementation review and emulator proof; the current wallet posting helper does not yet support these entries. |

### Scope and explicit exclusions

Proposed implementation includes simulation qualification, Custom assessment/collection,
outstanding, all Home funding paths, correction allocation, scoped history, Flutter financial
state presentation and meaningful regression tests. It does not add cloud deployment, real
payments, TNB numbers, automatic transfer, notifications, physical control, a final bill,
telemetry interpolation/reset reconciliation, or production eligibility certification.
GET preview must remain a separate informational path. Current features on non-opted-in
points retain Stage 4/5A behavior; a default-off switch cannot mutate existing financial state.

## IMPLEMENTATION PROPOSALS — simulation evidence and eligibility

New billing enrollment, assessment and correction execution require existing financial
simulation guards, a separate default-off billing simulation switch, `demo-*` project,
development/test and validated loopback emulators. Ordinary Stage 4 wallet paths retain their
existing simulation guard. Once billing state exists, disabling new assessment never disables
debt-first Home funding, debt reads or prepaid/debit guards: those paths must still honor
persisted debt under the existing financial simulation boundary. There is no fallback to
direct available-credit funding that bypasses outstanding obligations.
Changing the selected mode to TNB blocks new numeric TNB assessments; it does not erase
older Custom obligations or suspend their debt-first settlement.
Neither ordinary app users nor a request-body flag may qualify evidence or enable billing.

The operator may explicitly enroll a fresh isolated point for synthetic billing scenarios.
Enrollment requires current owned/prepaid point scope, no active or historical device binding,
no accepted telemetry/epochs/aggregates, no existing billing state, and a zero-balance Home
Wallet (or no Home Wallet). It references an immutable scenario manifest and records an
enrollment version. A synthetic scope cannot claim physically verified coverage; existing
`coverage_status` and Stage 3 quality flags stay unchanged.

Enrollment and device binding/ingestion/prepaid edits must share the same authoritative point
read/write guard. Synthetic enrollment blocks binding/ingestion on that point; evaluation
rechecks that no telemetry was attached. Concurrent enrollment versus binding/ingestion must
have a single valid outcome. Other points retain normal telemetry behavior. This guard is an
explicit prerequisite, not something current code already implements.

Synthetic evidence is produced by a deterministic local scenario tool from a retained manifest,
not by copying a monthly aggregate, submitting an arbitrary RM amount, or relabelling PARTIAL
as COMPLETE. The manifest declares exact interval samples, point identity and simulation purpose.
Evidence captures `scenario_id`, manifest hash, point/period/enrollment IDs, coverage-policy
version, half-open UTC bounds, assessed-through time, cumulative kWh string and predecessor ID.
Point/rate/role identifiers are references to existing entities, not parallel identity models.

Qualification requires contiguous known coverage from the Malaysian period start through the
assessed-through instant, no reset/gap/unallocated interval, an unchanged isolated point scope,
nonnegative bounded cumulative usage, and one effective Custom rate covering that interval.
Synthetic endpoints must explicitly cover midnight; a crossing interval with no exact allocation
is rejected. For an ongoing month this is complete **through the evidence watermark**, not a
complete month or calibrated physical consumption claim. Entire evidence snapshots are immutable.

Normal synthetic revisions append forward. A changed past kWh value needs an explicitly linked
correction with retained original manifest/evidence; it cannot overwrite evidence or silently
move a forward watermark backwards. Missing, baseline-only, partial, TNB, foreign-point,
conflicting, stale, future-dated or inactive-scope evidence fails closed. A measured-zero interval
can yield an assessment record of zero; absence of input cannot.

## IMPLEMENTATION PROPOSALS — financial state and conservation

For each point and period use cumulative **net** values:

```text
A = net_assessed_sen                 # cumulative assessed amount, after corrections
C = net_collected_sen                # net collection allocated to this period
D = outstanding_sen = A - C
B = Home available_sen
0 <= C <= A; D >= 0; B >= 0
point_outstanding_sen = sum(open-period D)
```

`A`, `C`, and `D` are authoritative transactional projections supported by immutable events.
Preserve historical gross charges/collections/refunds through event history, not destructive
counter replacement. `C` can decrease only through a linked refund of previously collected
money. Separate assessment source progress from the financial result and record both.

For cumulative Custom evidence `U` and the snapshotted rate:

```text
raw_rm = Decimal(U) * Decimal(rate_rm_per_kwh)     # precision 50
A_new = ROUND_HALF_UP(raw_rm * 100)
delta = A_new - A_previous                       # not minus C
```

A positive delta creates additional obligation. Collect `min(B, total_due)` against oldest
outstanding periods, then reduce B by that collection. A repeat of the same evidence is a
pure replay of its existing assessment result, even after funding; it does not create a new
collection. Home credit paths settle existing debt themselves. A new zero-cost evidence
revision may append a zero-delta assessment reference but must not create a zero-value journal
or fake receipt. Negative deltas are accepted only through the correction workflow.

### Proposed signed account mapping

These are internal simulated ledger accounts, not real tax/accounting claims. They extend
the existing signed-entry convention where a positive wallet entry increases available credit.
An outstanding receivable carries a negative balance; period `D` is its negation.

| Event | Balanced signed entries in sen |
| --- | --- |
| Assess positive delta `d` | `billing_receivable:<point>:<period> -d`; `simulated_energy_income:<point>:<period> +d` |
| Collect `k` from Home | `wallet:<home> -k`; each period's `billing_receivable +allocated_k` |
| Personal contribution `t`, debt settlement `s` | `wallet:<personal> -t`; `wallet:<home> +(t-s)`; each period's `billing_receivable +allocated_s` |
| Approved direct Home funding `t`, settlement `s` | `mock_clearing -t`; `wallet:<home> +(t-s)`; each period's `billing_receivable +allocated_s` |
| Owner credit `t`, settlement `s` | `mock_adjustment -t`; `wallet:<home> +(t-s)`; each period's `billing_receivable +allocated_s` |
| Correct original charge downward by `r`, cancel unpaid `u`, gross refund `f=r-u` | Original `simulated_energy_income -r`; original `billing_receivable +u`; `wallet:<home> +f` |
| Apply refund `s` to other debt | `wallet:<home> -s`; other periods' `billing_receivable +allocated_s` |

All legs of one root operation commit together; each constituent journal and the complete
root must balance to zero. Assessment and immediate collection can be distinct linked journals
inside the same transaction. There is no intermediate committed overdraft or unbalanced state.
Omit zero entries while retaining allocation evidence and the full contribution amount.

### Debt-first funding and existing operation replays

`t = settled_sen + credited_available_sen` for each successful Home funding operation. Debit
Personal by full `t` in an ordinary transfer, even if no spendable Home credit remains.
Shared history must show full contribution, settlement and available-credit effects separately.
The Home Wallet remains associated with the root receipt and receives its scoped history
projection even when its net available-credit delta is zero and its zero journal entry is omitted.
Preserve Stage 4 request keys, pending verifier decisions, amount limits, self-approval ban,
recent-auth checks and redaction; no caller-supplied authoritative debt or costs.

Read legacy operations as already-final historical outcomes. A previously posted transfer/top-up
must never be reinterpreted by the new allocator on replay; existing declined operations stay
declined. Pending top-up approval uses current authorized destination/debt state when it actually
posts. Replaying a financial operation still rechecks current access without charging again.
After current access checks, final legacy results are returned before applying new-operation
amount, funds, debt or cycle guards; a new debt policy must not turn a historical posted result
into a fresh allocation or a new insufficient-funds failure.

For proposed P07, every new successful positive Home transfer, approved direct top-up or Owner
credit starts a cycle whose `reference_sen` is available credit after debt settlement. If it is
zero, store a zero reference and return `percentage=null` / `DEBT_ONLY_REFILL`; refunds and debits
do not start cycles. Old history is not backfilled with invented cycles; absent legacy cycle
metadata remains unavailable until the next qualifying funding event. Warning dispatch and
automatic transfers are not implemented by storing this metadata.

### Corrections

A correction targets an original period and exact prior assessment/evidence version. Verify
the new qualified cumulative value, retained rate/algorithm, reason and prior version. Never
retroactively substitute a newly scheduled rate for that original rate.

For a reduction `r`, cancel `u=min(r,D_original)` and refund `f=r-u`, bounded by the original
period's remaining collected amount. Reduce original `A` by r and C by f; update D consistently.
The gross Home refund f is explicit evidence; any P08 settlement against other debt is a separate
linked leg, with only the remainder increasing B. Neither leg resets the reference cycle.
Positive corrections use the ordinary assessment/collection invariant. Replaying the correction
cannot refund twice. It must not be expressed as an arbitrary Owner balance adjustment.

Example across periods: original A=300/C=100/D=200, other debt=50, B=0; correcting original A
to 50 cancels original unpaid 200 and refunds 50. That refund settles the other debt 50. Final
original A/C/D=50/50/0, other debt=0, B=0; immutable evidence records the 50 refund and 50 settlement.
No final-period close or arbitrary official correction deadline is established here.

## IMPLEMENTATION PROPOSALS — storage and transaction boundary

Names below are proposed additions, not existing collections. Reuse the current repository
and deterministic Home identity; no parallel database or replacement ledger.

| Record | Purpose / write policy |
| --- | --- |
| `billingSimulationScopes/{point}` | Explicit isolated-scenario enrollment, enabled flag, manifest and version; controlled mutable metadata |
| `billingEvidence/{hash}` | Create-only immutable synthetic evidence or correction manifest reference |
| `billingPeriods/{hash(point,period)}` | Rate/algorithm snapshot, assessed-through/evidence reference, net A/C/D, version, status `OPEN_SIMULATION`; mutable transactional projection |
| `billingAssessments/{hash}` | Create-only exact input identity/digest, prior/new A, delta, root journal references, simulation label and outcome |
| `billingAllocations/{hash(root,period,leg)}` | Create-only collection/cancellation/refund allocations referencing original period/assessment |
| Existing `wallets` | Preserve identity, available credit and version; proposed Home point-outstanding and cycle metadata |
| Existing operations/ledger/history/audit | Atomic posted evidence and scoped projections; old fields and semantics retained |

No public client can write these records; retain deny-all Firestore/RTDB rules. Add all immutable
billing evidence collections to application create-only enforcement and test adapters, plus
explicit emulator direct-read/write denial tests. Prove new projections reconcile to journal
and allocation evidence. Existing Home wallets without billing fields default to zero debt only
when no corresponding billing period exists; inconsistent/missing state for an enrolled point
blocks posting rather than silently clearing debt. No bulk financial migration is proposed.

Proposed assessment identity is a domain-separated hash of point, period, enrollment version,
immutable evidence ID/digest, rate snapshot ID, algorithm and allocation-policy version. It is
global to the calculation input, not changed by the worker UID or retry request key. Correction
identity also binds its original assessment and expected period version. Existing result lookup
precedes forward-progress rejection so an old exact input remains a replay, not a second charge.
Conflicting content under an existing evidence/root ID is an immutable conflict.

Each root transaction must:

1. Recheck current point/property scope, simulation enrollment, prepaid flag, no device/telemetry,
   source qualifications and current wallet states; read the canonical point/Home/debt versions.
2. Read current period/rate snapshot, evidence, existing root result and all affected open periods.
   Home funding rechecks current tenancy, source wallet, verifier/recent auth as applicable.
3. Validate amounts, versions, forward or correction linkage, deterministic allocations and limits.
4. Queue complete state updates, operation result, immutable assessment/allocation/journals,
   history and audit together; commit all or none through the existing buffered UnitOfWork.

Allocate stable IDs and event timestamps outside retried callbacks. Firebase role resolution
occurs outside callbacks; all resource/membership checks are transactional. No notification,
RTDB projection, device command or external side effect runs inside a retry callback.

The current `WalletService.post` only balances wallet changes against a single counteraccount;
it cannot represent debt allocation as-is. Future work must extend a shared posting primitive
within one UnitOfWork, not call independently committed services to assemble a billing operation.
Preserve Stage 4 denial auditing: a sanitized denial audit may commit separately; no denied
attempt may advance assessed progress, create obligations/allocations or alter balances.

### Bounds and failure behavior

Recommended simulation bounds: existing Home/Personal balance cap 1,000,000,000 sen; same cap
for each period's net assessed amount and total point outstanding. Validate decimal input using
existing bounded fixed-point conventions. Existing maximum funding/adjustment request limits
remain unchanged. A new cumulative amount or net refund exceeding a limit blocks the whole
operation without clamping, partial allocation or advancing its financial watermark.

Read at most 12 open periods for the proposed oldest-first allocator and fetch one additional
record to detect overflow. New assessment that would open a thirteenth period is rejected.
Funding/correction that discovers inconsistent or over-limit debt fails closed; it cannot ignore
the unseen remainder. Verify query/index and write count in real emulator execution before
claiming readiness; do not claim emulator performance establishes production capacity.

Zero-debt periods retain their evidence and remain available for referenced corrections. Query
only nonzero outstanding periods for settlement, bounded separately from historical pagination.
Positive assessment, funding, correction, enrollment and prepaid edits all serialize on the
canonical point/Home financial guard so phantom new debt cannot escape a settlement query.
Reject disabling prepaid while either B or total debt is positive. A zero-finance point may be
disabled, retaining history; enrollment becomes inactive atomically and must be explicitly
requalified before re-enabling simulated evaluation. No automatic refund, debt deletion or
new enrollment cycle is implied by changing prepaid status.

## IMPLEMENTATION PROPOSALS — invocation, API and Flutter

P09 proposes a dedicated local operator command accepting an existing manifest/evidence ID,
not an arbitrary cost payload. Require an explicit trusted billing-operator UID allowlist,
current Owner role, owned point, simulation guards and an enrolled synthetic scope on every
execution. Revoked role/capability must fail closed on the next invocation. Do not reuse test
verification permission automatically or expose evaluation as a tenant-accessible route.

P10 proposes a bounded operator-run due sweep over explicitly selected enrolled points. A
server-controlled clock determines one-minute due slots. If no new qualified evidence exists,
record an unavailable/skipped operational result without fabricating usage or financial writes.
Restart/catch-up evaluates retained evidence once; skipped minutes are not invented readings.
Protect concurrent invocation with the assessment identity and financial guard, not a process-only
mutex. No cloud scheduler, public device route or production reliability claim is included.

Proposed read APIs under `/api/v1`:

| Method / path | View |
| --- | --- |
| GET `/monitoring-points/{id}/billing` | Current scoped simulation status, B, total debt, qualified-through marker and unavailable/block reasons |
| GET `/monitoring-points/{id}/billing/periods` | Bounded cursor history of period A/C/D, rate and evidence references; no final-bill label |
| GET `/monitoring-points/{id}/billing/assessments` | Scoped immutable assessment/correction references and allocated collection/refund effects |

Use existing ID validation, strict extra-field rejection, error envelope and explicit point grants.
Reads never discover wallets or post, even when a scope is eligible. An unenrolled point returns
an explicit not-enabled/unavailable view, not a fabricated zero-cost result. Non-prepaid points
continue to use the unchanged preview path. Reuse authenticated wallet receipts/history where a
real simulated ledger record exists; an uncollected assessment is not a payment receipt.

Owner and currently authorized Tenant views distinguish **Preview**, **Assessed**, **Collected**,
**Outstanding** and **Available**; label all Stage 5B amounts as simulated. Show contribution t,
debt settlement s and spendable credit t-s separately, including a debt-only contribution.
History must retain Stage 4 Personal-wallet privacy and omit contributor UIDs/private wallet IDs.
Clear financial rows and pagination state on 401/403/404; explicit authorization restart loads
page one, while transport errors remain separately retryable. The frontend cannot edit costs,
evidence qualification, debt, operator capabilities or financial watermarks.

## IMPLEMENTATION PROPOSALS — acceptance and approval gate

The [readiness test matrix](STAGE_5B_READINESS.md) defines required assertions. At minimum,
real emulator execution must prove balanced journals, projection reconciliation, duplicate worker
replay, debt-first funding on every path, correction allocation, revocation races, prepaid edits,
simulation enrollment isolation, immutable evidence, default-deny rules and atomic rollback.
Retain all Stage 0–5A regressions, especially the preview no-financial-write invariant.

Implementation may begin only after separate user approval of a versioned scope and P01–P11
(or documented replacements). Keep a dedicated feature branch and Draft PR, record actual
passes/failures/blocked/skipped checks, and obtain separate merge authorization. Documentation
approval alone does not satisfy an implementation, merge or deployment gate.

## UNVERIFIED TECHNICAL ASSUMPTIONS

The new collections, compound queries/indexes, worst-case transaction size, historical allocation
pagination and posting-helper changes have not been implemented or tested. Immutable evidence
retention must survive any future telemetry TTL. Synthetic scenario completeness is not physical
metrology, real coverage, official tariff validity or production billing eligibility.

## FUTURE DEPLOYMENT VALIDATION

Require separately approved telemetry reconciliation/coverage, real meter calibration and time,
production identity/IAM, protected scheduler delivery, rate limiting, backups/recovery, contention,
operational reconciliation and retention before any real charging. TNB packages and official
examples remain Stage 5C. Auto Transfer, notifications and hardware control remain later stages.
