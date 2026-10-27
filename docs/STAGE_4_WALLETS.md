# Stage 4 wallet and financial ledger implementation

## APPROVED REQUIREMENTS

The user authorized S4.1–S4.5 on 27 October 2026 (Asia/Kuala_Lumpur), overriding
the earlier Stage 3-only restriction. See [source specification](STAGE_4_SPECIFICATION.md),
[pre-implementation readiness review](STAGE_4_READINESS.md) and [AGENTS](../AGENTS.md).
Work is confined to `feat/stage-4-wallet-ledger`; review occurs through a Draft PR.
There is no merge, auto-merge, deployment, real payment, billing, automatic transfer,
AI or physical control change.

## IMPLEMENTATION PROPOSALS, implemented for review

### Identity and database reconciliation

The existing Owner/Tenant roles, Property, Monitoring Point, tenancy and
`tenancyAccess` identities are preserved. A Personal Wallet is available to either
provisioned role under the new Stage 4 scope, superseding the older Tenant-only
wording. Only explicitly granted `monitoring_point_ids` confer Tenant point access;
unit membership does not imply point access. Owner access follows the existing
property ownership checks.

Wallet identities are SHA-256 of domain-separated `personal:<uid>` or
`home:<point_id>`. Authorized wallet discovery creates missing zero-balance wallets
transactionally. A wallet remains attached to its Monitoring Point after tenancy
termination. Non-prepaid points do not acquire wallets during discovery. Switching
prepaid off is rejected while a wallet is funded; a zero-balance wallet and its
history are preserved and become inaccessible through prepaid wallet endpoints.
Pending funding cannot bypass a subsequent prepaid change: approval checks again.
There is no deletion or settlement endpoint.

All fields use existing snake_case conventions. New Firestore collections:

| Collection | Authority and key |
| --- | --- |
| `wallets/{hash}` | MYR, integer `available_sen`, active/frozen/closed state, version, existing UID or point/property references |
| `walletOperations/{hash}` | Requester + operation type/destination + idempotency key; canonical payload digest; pending/posted/rejected/failed result |
| `ledgerTransactions/{operation_id}` | Create-only balanced signed account entries, committed amount/type/time, initiator and posting actor, stable receipt identity, simulation flag |
| `walletTransactions/{hash(wallet:transaction)}` | Create-only per-wallet display projection; private other-wallet IDs and contributor UIDs omitted |
| `financialDecisions/{hash}` | Create-only verifier decision idempotency binding |
| `financialAuditEvents/{hash or random}` | Create-only requests, verifier decisions, posting, failed authorization and applicable denials; no tokens or passwords |

No existing financial records require migration: older `homeWallets`,
`personalWallets` and `ledgerJournals` names were proposals only. Direct client rules
remain deny-all. No RTDB financial records are introduced.

### Atomic posting and immutable evidence

Existing `ManagementRepository.run` and its buffered UnitOfWork are reused. Current
ownership, tenancy guards, explicit point grants, prepaid configuration, wallet
state, funds and operation idempotency are read in the posting transaction. Its
commit includes both balance changes, operation result, balanced ledger and history
projections, receipt reference and success audit. Create-only writes use Firestore
`transaction.create` preconditions. Generic `put` rejects immutable financial
collections; there is no delete primitive or API. Admin SDK credentials could bypass
application safeguards, so production IAM/retention protection remains future work.

Every ledger's signed sen entries sum to zero. Transfers debit Personal and credit
Home. External simulated funding credits its wallet against `mock_clearing`;
Owner credits/debits balance against `mock_adjustment`. These are accounting
counteraccounts, not application roles or user wallets. There are no cash payouts.

Retry callbacks make no Auth or notification calls, generate no fresh operation
IDs, and emit no process-global side effects. Required reads precede the buffered
write flush. Stable IDs/timestamps are allocated outside callbacks. Database
failures roll back posting; denied financial requests can create a separately
committed sanitized audit event without modifying balances.

Same key and canonical payload returns the operation outcome; a different payload
conflicts. Scope includes type and destination, and the requester is part of the
identity. Replays recheck current wallet access. Concurrent approvals and transfers
serialize through operation and wallet reads. Insufficient funds commits a stable failed operation and audit with no posting
or balance changes; retries with the same key remain declined even if funds later
arrive. A new intentional operation needs a new key.

Receipts are authenticated projections of a committed immutable ledger. Pending,
rejected and failed operations cannot produce a receipt. Shared Home history and
receipts omit other users' private wallet IDs, balances, credentials and UID. A
contributor who loses Home access cannot read its receipt through the Home scope;
their own Personal side of a prior transfer remains private historical evidence.
Their own top-up request list retains minimal request/decision evidence, which is
not authority to read the target wallet.

### Simulation and verification policy

All wallet functionality requires `EAZY_FINANCIAL_SIMULATION=true`, development/test,
a `demo-*` project and validated loopback emulators. Settings and adapter host-change
guards retain the existing fail-closed cloud behavior. Merely selecting another
Firebase project cannot activate a payment system. The example configuration defaults
the feature off.

The local operator sets `EAZY_TEST_VERIFIER_UIDS` to a comma-separated list of
Firebase UIDs. This configuration is not accepted from requests. There is no third
application role; Owner status alone gives no verifier privilege. Self-approval
and self-rejection are forbidden even for allowlisted verifiers. Approval rechecks
the original requester's current Firebase role outside the Firestore retry callback,
then current wallet and tenancy access inside posting. Revocation fails the request
closed with `failed / ACCESS_REVOKED`; Auth service outages leave it unposted.

The existing Auth fixture script now also creates `local-verifier` with Owner role.
It gains verification capability only when the operator explicitly allowlists its
UID; it cannot automatically approve its own funding. Generated passwords still go
only to the ignored owner-readable fixture file. No fixture credentials are committed.

Public amounts are strict decimal strings with at most two decimal places, converted
with Decimal to integer sen. Floats, scientific notation, NaN/infinity, zero,
negative and excessive amounts are rejected. Currency must be MYR. Default maximum
per operation is 100,000 sen (RM1,000), configurable up to 100,000,000 sen. Wallet
balances are capped at 1,000,000,000 sen for bounded simulation. These are documented
simulation limits rather than approved real-payment limits.

Owner adjustments require a nonblank reason, Home scope, nonnegative resulting
balance and verified Firebase `auth_time` no older than 300 seconds. The configurable
maximum cannot exceed 300 seconds; future/missing timestamps fail closed. Refreshing
a token alone does not reset authentication age. Flutter uses Firebase credential
re-authentication for password accounts and supported provider popup/native flows
for Google, GitHub, Apple and Microsoft; unsupported providers fail closed. The
password is never sent to EaZy, stored or logged, and is cleared after the attempt.

### API

All routes below are under `/api/v1` and require a Firebase Bearer token.

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/wallets/personal` | My deterministic Personal Wallet |
| GET | `/wallets/home` | Authorized prepaid Home Wallets |
| GET | `/wallets/{id}` | Current scoped wallet detail |
| GET | `/wallets/{id}/transactions` | Paginated immutable history projections |
| POST | `/wallets/transfers` | Personal to authorized Home transfer |
| POST | `/wallets/topup-requests` | Pending Personal or direct Home simulated funding |
| GET | `/wallets/topup-requests` | My request outcomes |
| POST | `/wallets/{id}/adjustments` | Scoped, recently authenticated Owner adjustment |
| GET | `/financial/receipts/{id}` | Committed simulated receipt |
| GET | `/admin/topup-requests` | Allowlisted verifier's pending queue |
| POST | `/admin/topup-requests/{id}/approve` | Revalidated exactly-once posting |
| POST | `/admin/topup-requests/{id}/reject` | Rejection without wallet effects |

Funding and transfer bodies contain `destination_wallet_id`, `amount` (e.g.
`"10.25"`), optional `currency: "MYR"`, and `idempotency_key` (16–128 ASCII
letters/digits/underscore/hyphen). Adjustments replace destination with the route
wallet and include `direction: credit|debit` and a 1–120-character reason. Decisions
require an idempotency key and accept an optional bounded reason. Client UID, role,
balance, timestamp and verification status fields are forbidden.

Pages retain `items`, `next_cursor`, limit 1–50 and opaque document-ID cursors.
Financial transaction history is ordered by trusted `posted_at` descending, then
immutable projection document ID (`__name__`) descending to break timestamp ties.
The cursor remains the last returned projection ID. After authorizing the wallet,
the backend resolves that record's stored timestamp in the same transaction and
uses the full `(posted_at, document ID)` boundary for `start_after`. Missing or
foreign-wallet anchors receive the same `INVALID_CURSOR` 422 response; revoked
wallet access is denied before cursor resolution. No timestamps are accepted from
the caller, and no ledger or history record is rewritten. The required composite
index is declared in [Firestore indexes](../firebase/firestore.indexes.json).

This is live keyset pagination, not a cross-request database snapshot: newly
posted entries above the current boundary appear on refresh. Existing older
entries and timestamp ties are traversed without duplicates or gaps. Other
wallet-discovery/request pages keep their existing document-ID ordering.
Tenant Home discovery pages at most two tenancies (100 granted points), keeping
wallet initialization within Firestore write bounds; continue using `next_cursor`.
The current UI fetches authorized wallet/request pages up to the existing client
pagination bound; transaction history explicitly loads one page at a time.

Errors reuse `AppError` and the existing sanitized envelope. Codes include
`AUTH_REQUIRED`, `FORBIDDEN`, scope-hiding `NOT_FOUND`, `INVALID_REQUEST`,
`INVALID_AMOUNT`, `INVALID_CURRENCY`, `INVALID_CURSOR`, `INSUFFICIENT_FUNDS`, `IDEMPOTENCY_CONFLICT`,
`INELIGIBLE_WALLET`, `INACTIVE_WALLET`, `BALANCE_LIMIT`, `RECENT_AUTH_REQUIRED`,
`SIMULATION_DISABLED`, `SELF_APPROVAL_FORBIDDEN`, `OPERATION_FINAL`, `FUNDED_WALLET`
and retryable `DATABASE_UNAVAILABLE`. Pending revocation failure is represented by
an operation response with `status: failed, failure_code: ACCESS_REVOKED`.

### Flutter and original asset provenance

Owner and Tenant workspaces expose Wallets after verified sign-in. Screens provide
Personal overview, authorized Home detail, transfers, simulated funding, request
outcomes, paginated history, committed receipts and Owner-only adjustments. Loading,
empty, pending, success, rejected, insufficient-funds, revoked, failure and network
states are driven by backend results. Submission locks semantic inputs and retains
the operation key on retry, including an uncertain network outcome. Confirmed
`failed`/`rejected` outcomes and definitive `INSUFFICIENT_FUNDS`, `BALANCE_LIMIT`
or `INVALID_AMOUNT` declines offer **Start New Transaction**. That explicit action
clears the form, enables amount/destination edits and generates a fresh operation
key without sending a request. Successful and pending operations do not offer it.
Network failures, 5xx responses, identity errors and idempotency conflicts retain
the same key and locked details for retry; those responses do not establish that
an earlier uncertain attempt failed. Submissions are guarded while in flight, and
confirmed terminal failures cannot be resubmitted through the old form.

The verifier page is isolated at the explicit Flutter `/test-admin` route
(default Web hash routing: `/#/test-admin`) with no ordinary navigation link.
Authentication and server-side allowlisting still enforce access.

The verified Yellow/Charcoal/Warm White Material 3 theme and responsive existing
shell are retained. The original FYP1 icon is copied byte-for-byte from read-only
`Thngyh/eazy-local`, branch `codex/property-tenant-management`, path
`mobile/assets/eazy_power_icon.png`, Git blob
`78e696064bd2a6bb90a03a4b61e21eaea13f1773`. FYP1 is not modified. No new logo is
invented. The separate full Friendly Smart Home v2 design reference was not supplied;
this implementation follows the verified existing theme, not an unverified claim
of pixel parity with an unavailable screen reference.

## UNVERIFIED TECHNICAL ASSUMPTIONS / FUTURE DEPLOYMENT VALIDATION

No production payment, external settlement, account closure, money withdrawal,
reversal/settlement workflow, debt, credit reference, threshold notifications,
automatic transfer, billing deduction or power-control behavior is introduced.
Future billing must settle Outstanding before increasing spendable Home funds;
Stage 4 creates no debt and does not infer a reference from telemetry counters.
Production IAM, retention, backup/restore, rate limiting, load sizing, indexes and
trusted time infrastructure need a separate approved design. Authentication role
changes are not an approved workflow; current roles are rechecked on HTTP requests
and verifier approval, while Firestore tenancy/configuration changes serialize
with posting. Provider re-authentication requires native/provider setup before
non-password accounts can be validated end to end.

See [implementation and validation report](STAGE_4_REPORT.md) for actual results,
blocked attempts, changed files and remaining limitations.
