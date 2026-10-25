# EaZy FYP2 contributor instructions

## Scope and authority

This is a new FYP2 project. The authoritative initial product baseline is the
Stage 0 user brief, recorded in [requirements](docs/PRODUCT_REQUIREMENTS.md) and
the [decision register](docs/DECISION_LOG.md). Historical FYP1 material never
overrides it. Preserve `Thngyh/eazy-local` and its branches; do not import its Git
history, backend, security defects or financial behavior.

Stage 0 is approved. The user explicitly authorized **Stage 1 Project Foundation**
on 25 October 2026: local monorepo/bootstrap, FastAPI health and identity boundary,
emulator configuration/default-deny rules, Flutter theme/shell/auth boundary,
tests and development documentation. Work only on `feat/stage-1-foundation`.
Do not merge without review. Stop after Stage 1; Stage 2 requires fresh approval.
Do not implement wallet funding, ledger postings, Auto Transfers, tariffs, device
ingestion/control, AI or cloud deployment in this stage.

The Stage 1 review is conditionally accepted. Follow-up explicitly authorizes
genuine SDK/emulator validation in a suitable environment, Windows PowerShell
bootstrap, verified-theme parity and bounded validation-only PR Actions. This
does not authorize merge, deployment, auto-merge or Stage 2. Record actual failed,
blocked and skipped checks alongside passes; never substitute configuration for
runtime evidence or fabricate native files/lockfiles.

## Mandatory boundaries

- Repository `Thngyh/EaZy` must remain PRIVATE. Never change visibility, enable
  public deployment or commit credentials. An inaccessible repository is not proof
  of absence; inspect an existing repository before any write.
- Keep `main` stable. After Stage 1 approval, use an isolated feature branch such
  as `feat/stage-1-foundation` and review changes before merging.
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
