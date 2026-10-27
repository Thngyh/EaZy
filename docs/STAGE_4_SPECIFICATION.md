> Source specification supplied before implementation approval. Explicit Stage 4
> authorization was issued on 27 October 2026 (Asia/Kuala_Lumpur); see
> [current contributor instructions](../AGENTS.md). The original approval-status
> footer below is retained as historical source text.

# EaZy FYP2 — Stage 4 Development Specification

**Document ID:** EAZY-S4-SPEC-001  
**Version:** 1.0 — Initial Implementation Specification  
**Status:** Architecture Approved / Implementation Pending  
**Repository:** `Thngyh/EaZy`  
**Base Branch:** `main`  
**Target:** Wallet & Financial Ledger  
**Development Environment:** Firebase Emulator / Local Development

---

## 1. Purpose

Implement a secure, auditable and extensible financial foundation for EaZy.

Stage 4 introduces Personal Wallet, Home Wallet, controlled simulated funding, wallet transfers, immutable financial records and wallet-related Flutter interfaces.

The implementation must preserve all completed Stage 1–3 functionality.

Stage 4 must not introduce real-money payment processing, electricity billing deductions, automated hardware cutoff or AI-driven financial decisions.

## 2. Architectural Baseline

Use the existing EaZy architecture:

- **Frontend:** Flutter (Web and Android)
- **Backend:** Python FastAPI modular monolith
- **Authentication:** Firebase Authentication
- **Authoritative financial database:** Cloud Firestore
- **Development environment:** Firebase Auth / Firestore / RTDB Emulators
- **Financial computation:** Backend only

Before writing implementation code, inspect the latest `main` and verify current models, routing, authorization, error conventions, emulator fixtures and repository safeguards.

Reuse existing abstractions whenever possible. Do not introduce a parallel identity, Property, Tenancy or Monitoring Point data model.

### 2.1 Core Invariants

1. The frontend must never write authoritative balances or financial ledger entries.
2. Every committed financial operation must have a traceable Ledger Transaction.
3. Every transaction must use integer sen rather than floating-point RM.
4. A Personal Wallet cannot become negative.
5. A Home Wallet cannot become negative through an ordinary transfer.
6. A failed financial operation must not leave partial writes.
7. Repeating an identical request must not post the same transaction twice.
8. Ledger transactions and entries cannot be updated or deleted after posting.
9. Authorization must be revalidated server-side when committing funds.
10. Financial operations must be unavailable outside the explicitly permitted simulation environment until a separate production-payment design is approved.

## 3. Wallet Model

### 3.1 Personal Wallet

A Personal Wallet belongs to a specific Firebase UID.

Properties:

- One active Personal Wallet per eligible user.
- Private balance and transaction history.
- Supports verified simulated top-up.
- Supports authorized transfer to eligible Home Wallets.
- Cannot be read or modified by another ordinary user.
- Cannot transfer more than its available balance.

The account's Owner/Tenant application role does not grant access to other users' Personal Wallets.

### 3.2 Home Wallet

Each prepaid-enabled Monitoring Point is associated with one independent Home Wallet.

Properties:

- Linked to its corresponding Monitoring Point.
- Associated with the existing Property hierarchy.
- Accessible only to authorized Owner and relevant Active Tenants.
- Supports Personal Wallet transfers and Direct Home Top-ups.
- Maintains its own available balance and transaction history.
- Remains associated with the Monitoring Point after a tenancy ends.
- Is not automatically deleted when a Tenant leaves.
- Cannot be freely withdrawn by Tenants.
- Cannot automatically transfer funds back to an individual's Personal Wallet.

A non-prepaid Monitoring Point must not silently receive an active prepaid wallet.

Switching or removing prepaid configuration when a wallet contains funds requires an explicit policy; balances must never be discarded.

### 3.3 Home Wallet Authorization

For every Home Wallet access request, resolve authorization using the authoritative Stage 2–3 Property, Tenancy and Monitoring Point relationships.

Owner authorization must be limited to properties they control.

Tenant authorization must require an active, relevant tenancy and explicit Monitoring Point access where that is required by the current data model.

Revoked tenants must lose access to the protected wallet data immediately on subsequent authorized requests.

## 4. Supported Financial Operations

### S4-F01 — Personal Simulated Top-up

1. Authenticated user initiates a Personal Wallet top-up request.
2. Backend validates amount, user and environment.
3. A pending operation is created.
4. A designated test administrator reviews the request.
5. Upon approval, the amount is credited exactly once.
6. A Ledger Transaction and receipt are created.
7. Rejection must not change wallet balances.

The request initiator cannot approve their own request merely because they are an Owner.

### S4-F02 — Personal to Home Transfer

1. Authenticated user specifies a Home Wallet and amount.
2. Backend verifies sender identity and ownership of the Personal Wallet.
3. Backend verifies access to the target Home Wallet.
4. Backend checks available funds.
5. Backend atomically debits Personal Wallet and credits Home Wallet.
6. Ledger entries and operation status are committed with the balance changes.
7. An authenticated result and transaction reference are returned.

**No partial transfer is allowed.**

### S4-F03 — Direct Home Simulated Top-up

1. Authenticated authorized user selects an eligible Home Wallet.
2. User submits a top-up amount.
3. Backend creates a pending verification request.
4. Test administrator validates the request.
5. Backend rechecks the target wallet and applicable authorization before approval.
6. Funds are posted directly to the Home Wallet.
7. Personal Wallet balance remains unchanged.

If the requester loses access before approval, the request must fail closed or be routed to an explicitly documented administrative resolution. It must not silently post to an inaccessible wallet.

### S4-F04 — Owner Manual Balance Adjustment

An authorized Owner may request an audited positive or negative adjustment to the corresponding Home Wallet.

Required fields:

- Target Home Wallet
- Adjustment direction
- Amount
- Reason / notes
- Requester UID
- Trusted operation timestamp
- Recent Firebase re-authentication

For password-based accounts, use the appropriate Firebase re-authentication flow. For federated accounts, use a supported provider re-authentication mechanism rather than storing the user's password in EaZy.

The Backend must verify recent authentication and the Owner's specific scope of authority.

An adjustment cannot create an unauthorized negative available balance.

Every successful adjustment must create a compensating financial entry and audit event.

Owner Adjustment must not provide arbitrary access to Personal Wallet balances.

### S4-F05 — Financial Transaction History

The system must provide paginated, authorized transaction history.

Each displayed record should include:

- Transaction ID / Reference
- Type
- Amount in MYR
- Status
- Timestamp
- Source and destination type where applicable
- Description or reason
- Receipt reference

Home Wallet history must not expose another contributor's private Personal Wallet balance, credentials or unrelated identity data.

### S4-F06 — Receipt / Confirmation

Every posted financial operation must have a stable receipt reference.

A receipt must be derived from committed transaction data, never generated independently as proof of a transaction that has not been posted.

Receipts must identify all values as simulated where applicable.

## 5. Data Model

The following is a conceptual model. Final collection locations and names must be reconciled with the existing repository before implementation.

### 5.1 Wallet

`wallets/{walletId}`

Suggested fields:

- `walletType`: `personal | home`
- `userUid`: Personal Wallet only
- `propertyId`: Home Wallet only
- `monitoringPointId`: Home Wallet only
- `currency`: `MYR`
- `availableSen`: integer
- `status`: `active | frozen | closed`
- `version`: integer
- `createdAt`
- `updatedAt`

For Home Wallets, the Monitoring Point is the authoritative business identity.

Enforce logical uniqueness:

- Personal Wallet: one per UID
- Home Wallet: one per prepaid Monitoring Point

Use deterministic identifiers or another concurrency-safe uniqueness mechanism.

### 5.2 Wallet Operation

`walletOperations/{operationId}`

Suggested fields:

- `operationType`
- `requesterUid`
- `sourceWalletId`
- `destinationWalletId`
- `amountSen`
- `status`
- `requestPayloadHash`
- `idempotencyKey`
- `verificationActorUid`
- `createdAt`
- `verifiedAt`
- `completedAt`
- `failureCode`

Operation requests may transition through controlled states, such as `pending`, `approved`, `rejected` or `failed`.

They are not the same as immutable posted Ledger Transactions.

### 5.3 Ledger Transaction

`ledgerTransactions/{transactionId}`

Required concepts:

- Immutable transaction identity
- Transaction type
- Initiator UID or system actor
- Business reference
- Idempotency reference
- Trusted posting time
- Balanced financial entries
- Currency
- Simulation designation

An internal Personal-to-Home transfer must record the complete movement between both wallets.

External simulated funding must record the corresponding Mock Clearing Account movement.

The overall posting must balance according to the financial account model.

Do not implement a collection of unrelated balance increments and call it an immutable Ledger.

### 5.4 Financial Audit Event

`financialAuditEvents/{eventId}`

Capture security-relevant and administrative events:

- Request creation
- Verification or rejection
- Owner adjustment
- Access denial where appropriate
- Administrative action
- Transaction failure
- Reversal request / future settlement event

Do not put passwords, Firebase tokens or unnecessary personal information in audit logs.

## 6. Transaction Semantics

### 6.1 Atomicity

Financial posting must use an atomic Firestore transaction.

The transaction must include:

- Reading the necessary current wallet state
- Validating sufficient funds
- Validating operation and idempotency state
- Writing balance changes
- Writing Ledger Transaction
- Marking the operation as posted

No partial financial commit may be visible.

Authorization relationships that can change concurrently must be validated against a consistent authoritative state.

### 6.2 Idempotency

Require an idempotency key for each state-changing financial request.

The combination of requester, operation scope and idempotency key must resolve to one logical operation.

Rules:

- Same key + same request: return existing outcome.
- Same key + different payload: reject with a conflict.
- Retry after timeout: must not duplicate posting.
- Duplicate administrator approval: must not credit funds twice.

### 6.3 Transaction Safety

Firestore transaction callbacks may be retried automatically.

Do not perform external calls, send notifications, generate unique side effects or mutate process-global state inside a retryable callback.

Read required documents before performing transactional writes.

### 6.4 Monetary Precision

Use integer sen for persisted wallet amounts.

All public input must be parsed and validated before conversion.

Reject:

- Zero or negative funding amounts
- Invalid decimal precision
- Non-finite numeric values
- Unsupported currencies
- Amounts exceeding configured simulation limits

Future tariff calculations may require higher precision internally, but their financial posting rules must convert to sen using an explicitly agreed rounding policy.

## 7. Authentication and Authorization

Use the existing Firebase Authentication and FastAPI authorization mechanisms.

Never trust client-supplied UIDs, roles, property ownership or wallet balances without server verification.

For sensitive Owner adjustments, require recent Firebase re-authentication; the implementation should enforce a documented maximum authentication age.

The test administrator role must be defined only through trusted server-side configuration or another secured administrative identity mechanism.

An Owner must not automatically become a test administrator.

### 7.1 Emulator-Only Guard

Simulated credit creation and test administrator approval must be explicitly restricted to the development / emulator environment.

If production configuration is active, the mock-funding endpoints must reject the operation.

Mock balances must not become a live payment system merely by switching Firebase projects.

### 7.2 Firestore Client Security

Ordinary Flutter clients must not write:

- Wallet balances
- Ledger Transactions
- Financial Audit Events
- Verification status
- Administrative balance adjustments

Continue the existing server-mediated approach.

Any necessary client reads must follow the established authorization policy; prefer Backend-filtered responses that avoid leaking sensitive financial data.

## 8. API Contracts

Exact names must be reconciled with existing FastAPI routing conventions.

Proposed endpoints:

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/wallets/personal` | My Personal Wallet |
| GET | `/api/v1/wallets/home` | My authorized Home Wallets |
| GET | `/api/v1/wallets/{id}` | Authorized wallet detail |
| GET | `/api/v1/wallets/{id}/transactions` | Paginated history |
| POST | `/api/v1/wallets/transfers` | Personal-to-Home transfer |
| POST | `/api/v1/wallets/topup-requests` | Simulated top-up request |
| POST | `/api/v1/admin/topup-requests/{id}/approve` | Test admin approval |
| POST | `/api/v1/admin/topup-requests/{id}/reject` | Test admin rejection |
| POST | `/api/v1/wallets/{id}/adjustments` | Authorized Owner adjustment |
| GET | `/api/v1/financial/receipts/{id}` | Transaction receipt |

Mutating requests must include a stable operation identifier or idempotency key.

Responses must use consistent error codes for:

- Missing authentication
- Insufficient permissions
- Invalid amount
- Insufficient funds
- Duplicate request / idempotency conflict
- Ineligible or inactive Home Wallet
- Missing recent authentication
- Simulation environment violation
- Concurrency conflict or retry exhaustion

Avoid returning sensitive wallet existence information to unauthorized users.

## 9. Flutter UI Scope

Use the approved EaZy Friendly Smart Home v2 design baseline.

Retain:

- FYP1 EaZy original logo
- Yellow / Charcoal / Warm White branding
- Owner / Tenant layout distinction
- Mobile-first responsive structure
- Shared reusable components

Stage 4 should introduce functional UI for:

1. Personal Wallet Overview
2. Authorized Home Wallet Details
3. Personal-to-Home Transfer
4. Simulated Top-up Request
5. Transaction History
6. Transaction Receipt
7. Owner Manual Adjustment
8. Test Admin Approval Interface, isolated from ordinary user navigation

Required feedback states:

- Empty Wallet
- Loading
- Pending Verification
- Success
- Rejected
- Insufficient Funds
- Access Revoked
- Transaction Failed
- Network Error

Amounts, statuses and transactions must be sourced from Backend responses.

Do not fabricate transaction histories or mark mock data as real money.

Avoid introducing large UI redesigns unrelated to Stage 4.

## 10. Deferred Business Rules

Stage 4 must preserve compatibility with the agreed future EaZy prepaid model.

### 10.1 Outstanding

Future Billing must apply incoming credit to Outstanding before creating additional spendable Home Wallet balance.

Stage 4 should establish a compatible design, but must not create fake electricity debt or charge users for simulated telemetry.

### 10.2 Balance Reference

Future 100% balance reference and 30% / 10% notification thresholds belong to the prepaid/billing policy.

Do not reset, invent or infer these references from historical raw cumulative kWh counters.

### 10.3 Automatic Transfer

A future automatic Personal-to-Home transfer requires:

- Explicit opt-in
- Destination scope
- Per-transfer limits
- Daily or period limits
- Revocation ability
- Insufficient-funds handling
- Auditable posting

Do not enable automatic transfers in Stage 4.

### 10.4 Electricity Cutoff

No physical electricity cutoff, restoration or Relay/Contactor action belongs to Stage 4.

Funding success must never automatically override an Owner Stop or Safety Lock.

### 10.5 Tenancy Termination

When tenancy or point access is revoked:

- Revoke protected wallet access.
- Preserve the shared Home Wallet balance.
- Preserve immutable transaction history.
- Do not automatically transfer residual funds to the Tenant.
- Leave Owner-managed manual settlement for a later approved workflow.

## 11. Acceptance Criteria

### Functional

- AC-01: Personal Wallet creation is unique and idempotent.
- AC-02: Eligible prepaid Monitoring Points have distinct Home Wallets.
- AC-03: Approved mock top-ups post exactly once.
- AC-04: Pending or rejected top-ups do not affect balances.
- AC-05: Personal-to-Home transfers update both wallets atomically.
- AC-06: Direct Home Top-up does not modify Personal Wallet.
- AC-07: Insufficient funds reject the entire transfer.
- AC-08: Owner adjustment requires scope, reason and recent re-authentication.
- AC-09: Transactions can be traced to immutable Ledger entries.
- AC-10: Receipts match committed transactions.

### Security

- AC-11: Other users cannot read Personal Wallet data.
- AC-12: Unauthorized Owners cannot access other properties' wallets.
- AC-13: Revoked Tenants cannot access or fund protected Home Wallets.
- AC-14: Clients cannot directly alter financial database records.
- AC-15: Repeated requests cannot produce duplicate credits or debits.
- AC-16: Concurrent transfers cannot overspend.
- AC-17: Test administrator privileges are not inherited from ordinary Owner status.
- AC-18: Mock funding is unavailable outside the permitted simulation environment.

### Regression

- AC-19: Stage 1–3 API and authorization behavior remain intact.
- AC-20: Existing telemetry processing and usage aggregation remain unchanged.
- AC-21: Existing Flutter tests and static analysis pass.
- AC-22: Existing Firebase Emulator tests pass.
- AC-23: Existing Web and Android debug builds pass.
- AC-24: Windows timezone initialization remains functional using locked dependencies.

## 12. Testing Strategy

Include:

- Pure financial-domain unit tests
- Decimal-to-sen input validation tests
- Firestore Emulator transaction tests
- Real Firebase Auth authorization tests
- Duplicate and concurrent transfer tests
- Owner/Tenant isolation tests
- Revocation and tenancy boundary tests
- Mock approval / rejection tests
- Immutable ledger and balance reconciliation tests
- Flutter wallet presentation tests
- Repository-wide regression CI

Critical concurrency scenario:

Initial Personal Wallet: RM100.00

Two simultaneous transfers: RM80.00 each.

Expected result: At most one successful transfer; the final Personal Wallet balance is RM20.00 if one succeeds. No negative balance or duplicate ledger posting.

Also test concurrent approval, approval retries and the same idempotency key with different payloads.

## 13. Implementation Phases

### S4.1 — Financial Foundation
- Verify existing repository conventions.
- Finalize data model and invariants.
- Implement wallet entities and authorization foundation.
- Add initial unit and emulator tests.

### S4.2 — Atomic Ledger Engine
- Implement transaction posting.
- Implement Personal-to-Home transfers.
- Add idempotency, concurrency and reconciliation tests.

### S4.3 — Simulated Funding & Adjustments
- Implement pending requests.
- Implement test administrator approval.
- Implement Direct Home funding.
- Implement Owner adjustment and receipt flows.

### S4.4 — Flutter Wallet Experience
- Implement screens using the approved UI baseline.
- Connect real authenticated API responses.
- Support loading, success, pending and error states.

### S4.5 — Final Integration & Validation
- Run all relevant CI checks.
- Confirm financial data isolation.
- Verify Emulator-based end-to-end journeys.
- Document limitations and future Billing integration points.

## 14. GitHub Workflow

1. Start from the latest `main`.
2. Do not modify FYP1 / `Thngyh/eazy-local`.
3. Create a dedicated Stage 4 development branch.
4. Make focused, reviewable commits.
5. Preserve the existing CI and security safeguards.
6. Do not modify lockfiles or dependencies unnecessarily.
7. Run relevant Windows and Ubuntu checks.
8. Create a Draft Pull Request.
9. Report exact changed files, test counts, remaining risks and limitations.
10. Stop for explicit user review and Merge approval.

Do not automatically merge or deploy.

## 15. Implementation Readiness Checks

Before writing code, the implementer must verify:

- Exact current Firestore collections and document paths
- Monitoring Point prepaid flag and its ownership mapping
- Existing Tenant access-grant semantics
- Existing Auth dependency and scope authorization helpers
- Existing Python transaction/database abstractions
- Current Flutter navigation architecture
- Existing CI workflow and branch restrictions

If repository reality conflicts with the conceptual model, document the conflict and propose the smallest compatible adjustment.

Do not silently replace completed Stage 2–3 structures.

## 16. Out of Scope

- FPX / TNG production payment gateways
- Real card payments or cash settlement
- Electricity tariff computation
- Automated per-kWh wallet deduction
- AI abnormal usage detection
- Seven-day balance forecast
- Automatic wallet transfers
- Hardware ingestion changes
- Electricity cutoff/restoration
- Production deployment
- Full UI/UX redesign

---

**Stage 4 Design Baseline:** Approved  
**Implementation Authorization:** Not yet issued  
**Release Target:** Local development and Firebase Emulator testing only

**End of Specification v1.0**