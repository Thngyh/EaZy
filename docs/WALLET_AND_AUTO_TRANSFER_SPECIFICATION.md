# Wallets, ledger and credit transfers

**V2.0 policy precedence:** Auto Transfer and manual V2 balance adjustment
were removed by approved decisions. Funding a Personal or Home Wallet and
transferring Personal-to-Home add available credit; they do not settle closed
debt. The user selects bills for full atomic repayment (Tenant Personal Wallet,
Owner Home Wallet). See the [current wallet specification and implementation](v2/BILLING_WALLET_CONTINUATION.md)
and [approved amendments](v2/MASTER_SPECIFICATION.md#approved-billing-and-ui-amendments--21-december-2026).
The following original requirements are retained as historical context.

## APPROVED REQUIREMENTS

A Personal Wallet belongs to a Tenant; a Home Wallet is the Electricity Account
of one prepaid Monitoring Point. Multiple active tenants can manually contribute
to one Home Wallet and see its incoming-credit/electricity-deduction history.
Other tenants' Personal Wallet data stays private. FYP top-ups use a protected
test-administrator workflow, without a third application role or payment gateway
claim. Outstanding charges are settled before new available credit.

Each successful Home refill resets its reference cycle; new available credit is
100%. Warnings are once per threshold per cycle at 30%, 10%, 0%; a deduction that
crosses multiple thresholds sends only the most severe. Billing refunds go to
Home without reference reset. Keep exact balances but cap display at 100%.

Auto Transfer is optional per Tenant: enable/disable, destination Home Wallet,
trigger slider 0–100%, amount RM10/RM20/RM50/RM100/Other. No partial transfers when
Personal funds are insufficient. Multiple tenants may configure independently.
Processing is deterministic, transaction-safe and idempotent; try eligible
transfers before zero-credit cutoff, prevent recursive/repeated transfers from
one trigger event, and start a new reference cycle on successful refill.

Ending tenancy revokes access and disables related rules immediately. Credit
remains in Home for Owner-managed settlement, with history retained and no
automatic redistribution.

## IMPLEMENTATION PROPOSALS

### Money and ledger invariants

Use integer sen and currency `MYR`; validate positive whole-sen transfer amounts
and explicit upper limits before implementation. Backend owns all balance
updates. Immutable journal postings balance to zero per operation, including
internal test-funding and assessed-energy accounts. Personal available and Home
available/outstanding cannot be negative. Each wallet has a concurrency version;
one immutable operation key binds actor, scope and canonical request digest.

For a transfer `T` with Home debt `D` and available `B`:

```text
Personal_after = Personal_before - T   # only if Personal_before >= T
settled = min(T, D)
outstanding_after = D - settled
available_after = B + T - settled
```

Both balances, debt settlement, journal, operation result, new reference and
outbox commit atomically. The contribution remains fully visible even if some
of it settles debt rather than becomes spendable credit. Do not debit Personal
first and credit Home in a second transaction. Reject self-invented balance
adjustments or arbitrary Owner access to private Personal Wallets.

### Manual transfer workflow

Tenant selects an active authorized Home Wallet and amount, sees a confirmation
with debt/available-credit explanation, then submits an idempotency key. Server
transaction rechecks current tenancy, destination point/prepaid status, Personal
funds, wallet versions and operation key. Same payload/key returns the recorded
result; a changed payload with the same key is a conflict. A timed-out client
queries/replays the same operation instead of generating a new transfer.

Insufficient Personal funds produces a stable declined result and no journal or
partial transfer. Terminated membership fails even if the form was opened before
termination. A disabled/non-prepaid destination is ineligible. Shared history
projects only contribution, timestamp, permitted contributor display and Home
effect; source wallet balance and unrelated transactions are never returned.

### Protected FYP test top-ups

Tenant submits a test-credit request; an operationally allowlisted verifier
reviews protected evidence and authorizes it through a separately authenticated
workflow. App roles remain Owner/Tenant; an Owner login alone is not verification
authority. Check privileged identity, unique evidence/reference, pending state,
positive amount, request integrity and environment policy transactionally.
One verification posts test funding to Personal, records verifier/audit evidence
and an immutable result. Replay cannot create additional credit. Rejected requests
do not change balance. Do not imply external settlement, FPX, cards or e-wallet
integration. Exact verifier identity/separation-of-duty policy is open (OI-08).

### Reference percentage and warnings

After a successful refill, propose a new `cycleId`, `referenceSen = available_after`
and fresh threshold tracking. For a positive reference:

```text
actual_percent = Decimal(availableSen) * 100 / Decimal(referenceSen)
display_percent = min(100, max(0, actual_percent))
```

Evaluate financial thresholds from exact integer balances/Decimal ratios, not
rounded UI percentage. Example: reference 10,000 sen and available 2,900 sen is
29%; show the 30% warning once. A later drop to 900 sen yields 10%; a subsequent
drop to zero yields 0%. One drop from 40% to 0% yields only the 0% message. Mark
less-severe thresholds crossed by that deduction as suppressed for that event/
cycle so a retry or refund oscillation cannot emit them afterward. Threshold
event IDs include wallet, cycle and threshold. Delivery retries reuse the event.

A refund from 9,000 to 11,000 sen on a 10,000-sen reference preserves the exact
RM110 balance and original cycle while displaying 100%. Previously notified
thresholds do not re-arm after a refund. A refund alone never becomes a refill.

Zero-reference edge case: a contribution wholly consumed by outstanding charges
leaves zero available. “New balance is 100%” is mathematically undefined when
the reference is zero. Policy needs confirmation (OI-07); a conservative proposed
UI shows zero available/0% with no positive-credit claim, and still prevents
transfer recursion. No implementation may silently divide by zero or pretend
debt settlement restored supply.

### Deterministic Auto Transfer proposal

Proposed eligibility is `current exact percent <= configured trigger` while a
rule is enabled and its membership/destination remain active. This includes 0%
and 100%; equality, re-arm, enabling-at-threshold and rule ordering need review
(OI-09). A trigger event is a persisted root event for a specific financial
revision, not a client poll or repeated scheduler tick.

1. Persist the root event with stable ID and candidate rule versions. Proposed
   ordering is creation timestamp followed by opaque rule ID; do not give an
   unspecified tenant accidental priority. Limit fan-out with a resumable cursor.
2. In that order, transactionally claim one `(rootEventId, ruleId)` attempt and
   re-read current membership, enabled rule/version, current balance and exact
   threshold. A stale candidate or insufficient funds records a non-transfer
   outcome; insufficient funds never allows a partial amount.
3. For a qualifying rule, perform the same all-or-nothing ledger transfer and
   arrears-first settlement as manual transfer, establishing the new reference
   cycle. Persist the attempt result in the same transaction.
4. Re-evaluate subsequent candidates using the fresh balance/reference. A prior
   tenant's refill can make another rule ineligible. Whether eligibility should
   be snapshotted for all contributors is a product policy question, not an
   implicit implementation decision (OI-09).
5. A refill caused by this event carries its root ID. It cannot create another
   automatic-transfer root or repeat the same rule for this event, including at
   a 100% trigger. Retries resume completed attempts rather than re-debit them.
6. Complete the root event and reconcile credit-zero only after eligible work
   has been attempted or explicitly failed. Final cutoff decision rechecks
   current financial/configuration versions in a transaction; concurrent credit
   invalidates an older decision.

Concurrent manual transfers, automatic transfers and billing deductions serialize
through current wallet versions. Conflicts cause retries, not duplicate journals.
Top-ups to Personal may permit a future eligible event, but when/how to re-arm
after prior insufficient funds must be defined rather than retried forever from
the same root. Bounded transient retries differ from an insufficient-funds result.

### Examples and failure semantics

| Case | Required effect |
| --- | --- |
| Personal RM15, configured Auto Transfer RM20 | No transfer, no debit, no partial RM15 |
| Personal RM100, Home debt RM12, transfer RM20 | Personal RM80; debt cleared; only RM8 new available |
| Two workers process one event/rule | Exactly one successful transfer/result |
| Tenant ends while transfer is pending | Membership read serializes outcome; no post-revocation authorization |
| Auto Transfer restores credit but Owner Stop is active | Credit updated; supply remains blocked by Owner Stop |
| Refund exceeds reference | Exact Home balance retained; display capped; same cycle |
| Notification provider times out | Committed wallet unchanged; outbox retries same event |

At an exact transaction race, a transfer serialized before tenancy end remains
valid historical activity; a transfer after it is denied. Notification order
when a zero deduction is immediately rescued by Auto Transfer remains open
(OI-10); financial evidence is retained regardless of presentation order.

## UNVERIFIED TECHNICAL ASSUMPTIONS

Firestore contention, trigger fairness, transaction batch size, amount limits,
zero-reference display, re-arm semantics, debt corrections and privileged test
verification policy require review. No wallets or transfers are implemented.

## FUTURE DEPLOYMENT VALIDATION

Prove conservation, all-or-nothing debit/credit, repeated requests, simultaneous
tenants, termination races, threshold suppression, refund oscillation and
transfer-before-cutoff under Emulator concurrency. Verify notification delivery
is idempotent at the domain event level; FCM cannot guarantee exactly-once display.
