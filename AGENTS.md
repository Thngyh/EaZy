# EaZy FYP2 contributor instructions

## Scope and authority

This is a new FYP2 project. The authoritative initial product baseline is the
Stage 0 user brief, recorded in [requirements](docs/PRODUCT_REQUIREMENTS.md) and
the [decision register](docs/DECISION_LOG.md). Historical FYP1 material never
overrides it. Preserve `Thngyh/eazy-local` and its branches; do not import its Git
history, backend, security defects or financial behavior.

Stage 0 and Stage 1 are approved. PR #1 was merged into main at
`2a24c787071e4e01cc7033a82177d5ac61b35651`. The user authorized **Stage 2 Property,
Tenancy and Monitoring Point Management** on 25 October 2026 (Asia/Kuala_Lumpur).
Work only on `feat/stage-2-property-tenancy`; create a Draft PR targeting `main`.
Do not merge or start Stage 3 without review and explicit approval.

Stage 2 includes real local Firestore-backed properties, units, controlled join
approval, tenancies and immediate revocation, monitoring-point configuration,
logical device identities/assignment history, authenticated Flutter UI and tests.
Production signup, role assignment and hardware credential provisioning remain
unresolved: use only the documented emulator operator fixtures. Preserve all
approved financial/control requirements without implementing those later modules.
No wallet/ledger postings, tariffs, Auto Transfer, credit percentages, telemetry,
firmware, power switching, AI or cloud deployment in this stage.

Record actual failed, blocked and skipped checks alongside passes. Use genuine
SDK/emulator execution locally or through bounded validation-only GitHub Actions;
never fabricate native files, lockfiles or results. No deployment or auto-merge.

## Mandatory boundaries

- Repository `Thngyh/EaZy` must remain PRIVATE. Never change visibility, enable
  public deployment or commit credentials. An inaccessible repository is not proof
  of absence; inspect an existing repository before any write.
- Keep `main` stable. Use the authorized isolated feature branch
  `feat/stage-2-property-tenancy` and review changes before merging.
- Flutter/Dart; Python/FastAPI/Pydantic; modular monolith with Service and
  Repository layers; `/api/v1`; Firebase Auth, Firestore, RTDB, Emulators and FCM.
  Use Firebase Hosting and Cloud Run only at an authorized deployment stage.
  Do not substitute React, Node.js business services, SQLite or another stack.
- Exactly Owner and Tenant application roles. Separate logins for people needing
  both. Enforce resource access on the backend using current tenancy, including
  inside sensitive transactions. Routing and stale token claims are insufficient.
- Server-authoritative integer-sen ledger; Decimal calculations; immutable
  financial evidence; transaction-safe idempotency. Never directly edit balances
  from Flutter, RTDB or hardware. Never use binary floats for money.
- Prepaid-disabled monitoring points cannot incur wallet deductions or automatic
  credit-zero cutoff. A Home Wallet belongs to one prepaid Monitoring Point.
- Evaluate eligible transfers before credit-zero cutoff. Owner Stop survives
  top-ups. Restore cannot bypass zero credit or safety locks. AI cannot cut power.
- Desired, pending and physically confirmed supply states are distinct. Offline
  never means off. Expired commands cannot be executed. Preserve cumulative kWh.
- Preserve the verified FYP1 Flutter yellow/white Material 3 design language.
  Verify other assets and styles before reuse; no application source is copied in
  Stage 0. See [design](docs/DESIGN_SYSTEM.md).

## Working practice

Read relevant specifications before changes. Label new material as APPROVED
REQUIREMENTS, IMPLEMENTATION PROPOSALS, UNVERIFIED TECHNICAL ASSUMPTIONS or FUTURE
DEPLOYMENT VALIDATION. Do not quietly promote a proposal into an approved rule.
Record unresolved questions in [open issues](docs/OPEN_ISSUES.md). Keep local and
cloud business logic identical; configuration and adapters may differ.

Never read or log secret values. Keep `.env`, service-account JSON, keys, device
credentials, emulator exports and real tenant data out of Git. Use explicit
allowlists for commits. A `.gitignore` is a guard, not a secret scanner.

For later implementation, test actual invariants: authorization revocation,
ledger conservation, replay/concurrency, month boundaries and confirmed control
state. Use Firebase Emulator Suite for integration tests. External notification
delivery and device commands must follow committed durable intent; no side
effects inside retried Firestore transaction callbacks. Never test mains switching
through an unvalidated installation.

Before completion, validate links, requirement coverage, staged files and Git
diffs. Report actual checks and limits; do not describe planned services as
running. Do not force-push or overwrite remote content. Repository or cloud
permission failures must be reported with the exact required user action.
