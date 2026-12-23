# Electricity pricing and monthly billing

**V2.0 policy precedence:** [V2 Master Specification amendments](v2/MASTER_SPECIFICATION.md#approved-billing-and-ui-amendments--21-december-2026)
and the [implemented billing continuation](v2/BILLING_WALLET_CONTINUATION.md)
supersede older arrears, adjustment and rate-activation proposals below.
The first rate can activate from an eligible current-month baseline; only
verified assigned usage is charged. Closing a month creates remaining
outstanding debt without another automatic debit. The user explicitly selects
closed bills and pays the total atomically.

## APPROVED REQUIREMENTS

Bill each prepaid Monitoring Point independently in Malaysian calendar months
(`Asia/Kuala_Lumpur`), evaluating every ONE minute from validated cumulative kWh.
Use high-precision Decimal calculations, integer-sen ledger postings, cumulative
assessed-cost differences and idempotent deductions. Preserve month-end
assessments, historical rates and adjustments. Outstanding charges are settled
before new available credit. Monitoring-only points receive live monitoring and
estimated cost without credit deduction or automatic zero-credit cutoff.

Owner chooses `CUSTOM_FIXED_RATE` or `TNB_DOMESTIC_GENERAL`. Mode changes take
effect next billing period. Custom rate is Owner-defined RM/kWh with an
Owner-selected effective date and retained history. TNB Domestic General estimates
must reproduce verified applicable structure, EEI, AFA, taxes, exemptions and rate
versions independently per point, with explicit “TNB-based estimate — not an
official TNB bill” labeling. Production tariff tables must be verified officially.

## IMPLEMENTATION PROPOSALS

### Time, energy and policy selection

Derive `periodKey = YYYY-MM` in Asia/Kuala_Lumpur; persist exact UTC start/end
bounds for a half-open interval `[start, end)`. For example October 2026 starts
`2026-09-30T16:00:00Z` and ends `2026-10-31T16:00:00Z`. Server time defines the
billing period; device measurement/reception timestamps remain separate evidence.

At a boundary, use accepted energy checkpoints and an explicit allocation rule
for readings spanning the boundary. Do not silently assign a delayed reading to
the reception month or invent precise midnight consumption by interpolation.
Interpolation/late-arrival close policy is unresolved (OI-04).

Validate device identity, active binding, epoch/sequence, measurement time,
non-decreasing cumulative kWh, physically plausible deltas and data quality.
Quarantine resets, conflicting replay, out-of-order or implausible readings
before billing. Keep `raw counter` and `normalized point lifetime counter`
separate across replacement. Missing/offline data is unknown consumption, not
zero; retain last valid assessment and show staleness pending reconciliation.

Snapshot the selected pricing policy, tariff/rate versions and calculation
algorithm version. Mode-switch requests schedule the next Malaysian month and
never rewrite an active period. Intra-month custom rate effective dates require
a reviewed allocation/segmentation rule (OI-03); do not silently delay all custom
rate changes or apply a new rate retrospectively to all usage.

### Cumulative differential algorithm

Let `U_r` be validated cumulative period usage for assessment revision `r` and
`C_r` its cumulative cost in RM under the versioned tariff, including verified
applicable adjustments. Define a single approved quantization function `Q`:

```text
A_r = Q(C_r * Decimal(100))        # cumulative integer-sen assessment
delta_r = A_r - A_previous        # previous assessed amount, not amount collected
```

Propose a Decimal context of at least 28 significant digits, numeric range
validation and `ROUND_HALF_UP` only at the cumulative sen boundary. Exact tariff
rules may require component-specific rounding; those verified rules take
precedence after review. These choices are proposals (OI-02), not tariff facts.
Never round each minute's kWh cost then sum it, or recompute from binary floats.

For each due point, one retry-safe Firestore transaction reads point/prepaid
configuration, period, validated checkpoint, rate snapshots, prior assessment and
Home financial version. It then:

1. Derives a deterministic key from point, period, input checkpoint revision and
   pricing/adjustment revision. Existing identical result returns without charging.
2. Calculates `A_r` and `delta_r` from immutable inputs. A repeated checkpoint with
   no changed calculation input cannot produce a new financial effect.
3. For positive delta, consumes `min(availableSen, delta_r)` and records the rest
   as outstanding. Advances the assessed watermark even when all cost is unpaid.
4. For negative delta, records a correction. Proposed reconciliation first cancels
   the uncollected part of the corrected obligation, then refunds any previously
   collected excess to Home Wallet without resetting its reference cycle. This
   debt/correction allocation needs review (OI-06).
5. Appends the assessment, balanced journal, balance/arrears change, operation
   result and durable trigger/outbox records atomically.
6. Starts eligible Auto Transfer evaluation after commit, followed by zero-credit
   reconciliation against the latest committed financial state. Never dispatch
   cutoff directly from a retried billing transaction callback.

Assessment and collection are distinct. An RM3 charge with RM1 available is a
300-sen assessed obligation, 100 sen collected, 200 sen outstanding, and zero
available; the next evaluator must not assess the same 300 sen again.

### Illustrative acceptance vectors

These use a synthetic Custom rate `RM0.50/kWh`, not a TNB tariff.

| Situation | Expected result |
| --- | --- |
| 2.000 kWh assessed at RM0.50/kWh | Cumulative 100 sen |
| Next checkpoint 2.400 kWh, previous assessment 100 sen | 120 sen cumulative; only 20 sen delta |
| Same checkpoint and revision retried | No new deduction or journal |
| 300-sen new cost, 100 sen available | Available 0; outstanding 200; assessed watermark +300 |
| 500-sen contribution with 200-sen outstanding | 200 sen settled first; only 300 sen added to available credit |
| Prior 120 sen all collected, correction to 110 | 10 sen returned to Home; same reference cycle |
| Monitoring-only point at 2.400 kWh | 120-sen estimate; no financial deduction and no credit-zero lock |

Insufficient credit never discards measured cost or makes available balance
negative. Proposed canonical state uses nonnegative available and outstanding
fields instead of one overloaded signed number. Exact journal account mapping
and allocation of cross-period debt/corrections remain review items.

### Tariff engine boundary

Custom fixed-rate calculation is `sum(validated segment kWh × effective RM/kWh)`
after effective-date rules are agreed. TNB calculations require an immutable
version package containing official source URL/publication, applicability dates,
components/tiers if applicable, EEI eligibility/application, AFA period and sign,
taxes, exemptions, rounding and worked source examples. Do not embed guessed
values, outdated prototype bands or assume every official account rule maps
directly to a submeter. Flag incomplete/unverified packages; never silently use
Custom pricing when the selected mode is TNB.

Each point is an independent estimate scope, not an official TNB account. Tariff
eligibility assumptions for independent points must be disclosed. Prediction cost
must use the same versioned pricing service, with explicit future-rate uncertainty.

### Month close, corrections and scheduler reliability

Proposed close workflow records a final or provisional assessment depending on
data completeness, retains checkpoint/rate evidence and opens the next period
without resetting point lifetime kWh. Late validated readings or tariff fixes
produce referenced adjustment revisions against the original period, never
delete its close record. Close grace period and maximum correction window remain
open. Corrections must not double charge energy across periods.

Use a durable authenticated one-minute scheduling adapter with per-point progress
and idempotency rather than relying on one Cloud Run in-process timer. Retry
transient failures with bounded backoff and observable backlog. Missed minutes
are caught up using cumulative checkpoints without invented minute readings;
the one-minute evaluation requirement remains a scheduling target, not proof
that an offline device supplied a fresh reading every minute.

### Error handling and authorization

Only scoped Owner can configure pricing. Tenants may read authorized estimates
and shared billing history, never submit authoritative cost or balance values.
Internal evaluator uses a protected service identity. Invalid energy, incomplete
tariffs or a stale binding blocks a new unreliable assessment and raises a
visible domain/operational error; it does not rewrite prior valid evidence.
Firestore conflict retries re-read all financial state. Notifications/RTDB failures
do not undo committed billing and are retried through the outbox.

## UNVERIFIED TECHNICAL ASSUMPTIONS

No official tariff table, numeric TNB fixture or eligibility interpretation has
been verified in Stage 0. Decimal context/rounding, month-boundary allocation,
late data, custom-rate segmentation, debt correction priority and scheduler
infrastructure require decisions in [open issues](OPEN_ISSUES.md).

## FUTURE DEPLOYMENT VALIDATION

Prove golden tariff vectors against current official sources; verify leap years,
UTC/month boundaries, replay/concurrency, insufficient-credit debt settlement,
refunds, device resets and monitoring-only exemption. Measure one-minute scheduler
lag and complete ledger reconciliation before any deployment with charging.
