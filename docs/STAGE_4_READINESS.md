# EaZy Stage 4 readiness review

Reviewed 27 October 2026 (Asia/Kuala_Lumpur). This is a read-only repository assessment and an implementation proposal; it does not record implementation approval.

## Verified baseline

- Target repository: [Thngyh/EaZy](https://github.com/Thngyh/EaZy), verified private, default branch `main`.
- Inspected `main` commit [`4c279dd12e96d37fe67db9cadd2c6673c0a21e9f`](https://github.com/Thngyh/EaZy/commit/4c279dd12e96d37fe67db9cadd2c6673c0a21e9f), which adds locked Windows timezone support. All source inspection in this review was pinned to that commit.
- The attached workspace contains `eazy-local` and an initial-commit `eazy-prototype`; neither is the FYP2 target. Neither working tree was modified. FYP2 was inspected through the connected GitHub tools.
- [Contributor instructions](https://github.com/Thngyh/EaZy/blob/4c279dd12e96d37fe67db9cadd2c6673c0a21e9f/AGENTS.md) explicitly say “Do not merge or begin Stage 4.” The supplied Stage 4 specification also says “Implementation Authorization: Not yet issued.” Implementation requires a new user instruction overriding the earlier stage restriction.

## Repository reconciliation

| Area | Observed implementation | Smallest compatible Stage 4 change |
| --- | --- | --- |
| Business records | `properties`, `units`, `monitoringPoints`, `tenancies`, `tenancyAccess`, `users`, management and telemetry collections already exist. JSON uses snake_case. | Preserve all identities and relationships; use existing field conventions for new financial records. |
| Prepaid scope | `monitoringPoints.prepaid_enabled`, `property_id`, `owner_uid` and optional `unit_id` already exist. | Bind each Home Wallet to the existing Monitoring Point; enforce point/property consistency and eligibility inside financial transactions. |
| Tenant grants | `tenancyAccess/{sha256(property:uid)}` points to an ACTIVE tenancy. Monitoring Point access requires explicit inclusion in `monitoring_point_ids`; unit membership alone does not grant it. | Reuse `ManagementService.authorized(tx, principal, "monitoring_point", id)` in the same transaction as posting. Revalidate the original requester on direct Home top-up approval. |
| Transactions | `ManagementRepository.run` retries a Firestore transaction up to five times; `UnitOfWork` buffers writes until callback completion. | Reuse the transaction boundary. Add a create-only persistence primitive for immutable financial evidence, with equivalent test adapters. Preserve reads-before-writes and allocate stable IDs/timestamps outside retries. |
| Identity | Firebase verification checks revocation and reads the current server-controlled Owner/Tenant role. The verifier returns only a UID; `Principal` contains UID and role. | Preserve verified `auth_time` through the identity boundary for recent-auth checks. Do not accept authentication age from request bodies. Keep external Firebase calls outside retryable Firestore callbacks. |
| Errors and routes | `/api/v1`, `current_principal`, Pydantic extra-field rejection, `AppError`, and structured error envelopes already exist. | Add wallet/admin/receipt routers using those conventions and bounded pagination. Preserve scope-hiding 404 behavior for unauthorized resource lookups. |
| Client data access | Firestore rules deny all direct client reads and writes. Backend filters data. | Retain deny-all rules and serve wallet/history/receipt views through the backend. Add emulator checks for every new financial collection. |
| Simulation guard | Settings allow development/test, `demo-*` projects and loopback emulators only; adapters reject changed emulator host configuration. | Retain these protections and add explicit financial-simulation enablement, limits and a trusted verifier UID allowlist. Owner role alone grants no approval power. |
| Flutter | Responsive Material 3 shell, verified identity boundary, management/monitoring views, shared theme and loading/error components. Auth gateway currently supports password sign-in, sign-out and token retrieval only. | Add wallet views inside authenticated navigation, reuse existing components, add provider-appropriate re-authentication and forced token refresh. Keep verifier navigation isolated and backend-authorized. |
| Fixtures | Local Auth seeding creates Owner, Tenant and unassigned accounts, with generated credentials saved to an ignored restricted file. Emulator tests use genuine Auth tokens and Firestore transactions. | Extend fixtures explicitly for verification testing without making all Owners administrators or logging credentials. |
| CI and safeguards | Pinned Actions; read-only workflow permissions; same-repository PR checks; Ubuntu lint/type/unit/emulator/Flutter/Web/Android checks; Windows locked runtime/timezone/unit checks; repository link and secret-pattern checks. Branch response reports `protected: false`. | Preserve safeguards and existing lockfiles. Use a dedicated Stage 4 branch and Draft PR, and await explicit merge approval. Do not assume branch protection enforces review. |

## Proposed decisions for implementation review

1. Use `wallets`, `walletOperations`, `ledgerTransactions` and `financialAuditEvents`, with snake_case fields and domain-separated deterministic hashes for wallet and idempotency identities. Earlier `personalWallets`, `homeWallets` and `ledgerJournals` names are unimplemented proposals, so no financial data migration is indicated by inspected source.
2. The new specification permits a Personal Wallet for an eligible authenticated Owner or Tenant; the older wallet document describes Tenant-only wallets. Record the newer Stage 4 scope explicitly without adding another application role.
3. Store balanced signed ledger entries with each immutable posted transaction. Transfers debit Personal and credit Home; simulated external credit and Owner adjustments use explicit accounting counteraccounts. Create operations, wallet changes, ledger evidence and success audits atomically. Derive stable simulated receipts from committed records and filter their output for the requesting wallet scope.
4. Bind each idempotency key to requester, operation scope and canonical payload. Replays return the existing result; different payloads conflict. Admin decisions also require idempotency and a guarded pending-state transition. Proposed separation of duty: reject self-approval even for an allowlisted verifier.
5. Proposed recent-auth maximum: five minutes, checked using verified Firebase `auth_time` and trusted backend time. Missing, invalid, future or stale authentication timestamps fail closed. This is a proposed policy value, not an existing approved requirement.
6. The management edit path currently allows changing `prepaid_enabled` without wallet checks. Proposed funded-wallet policy: reject disabling prepaid while funds remain; never discard funds or remove ledger evidence. Add this guard to the existing edit transaction and document behavior for zero-balance wallets and pending requests.
7. Preserve future billing compatibility without creating debt, reference percentages, automatic transfers, power commands or telemetry-based deductions. Do not activate deferred Stage 0 wallet policies merely because their documentation exists.
8. Retain the existing theme. No original logo asset is present in the inspected FYP2 tree, and its design document says logo provenance has not been audited. The named “Friendly Smart Home v2” reference is not present in the supplied text or inspected tree. Resolve the authentic asset/reference through read-only sources before claiming design parity; do not invent a replacement.

## Validation plan and present evidence

Implementation validation must cover integer-sen parsing, non-finite/precision/limit rejection, deterministic wallet creation, balanced postings, immutable evidence, stable receipts, isolation, current tenancy grants, revocation and approval races, rejection without funding, direct Home funding, recent authentication, environment denial and idempotency conflicts.

The critical emulator scenario is a 10,000-sen Personal Wallet with two simultaneous 8,000-sen transfers: at most one succeeds, leaving 2,000 sen when one succeeds, with exactly one balanced posting. Also exercise concurrent duplicate approval, approval versus revocation, prepaid configuration versus posting, and injected write failure to prove rollback.

Run existing regression gates unchanged, including telemetry, actual Auth/Firestore/RTDB emulator tests, Flutter presentation/static checks, Web and Android debug builds, and native Windows locked timezone startup. Record executed, failed, blocked and skipped checks separately.

**Executed tests in this review: 0.** Source and configuration were inspected; runtime behavior and CI success have not been newly established. No implementation files, branches, commits, PRs, merges, deployments, account fixtures or cloud financial data were created or changed. The only new local output is this report.

After explicit implementation authorization, refresh `main`, create the dedicated Stage 4 branch, record the approved scope in contributor documentation, implement S4.1–S4.5 in focused commits, execute validation and create a Draft PR. Stop before merge or deployment.
