# EaZy FYP2 contributor instructions

## Current authorized slice — Stage 5B documentation only

Stage 4 and Stage 5A are merged. Stage 5A PR #8 merged on 28 October 2026 at
`15037f05be3bf746e841bfebe6fafb9a3f7cad0f`. The user then authorized continuing
with Stage 5B specification/readiness documentation, following a pre-implementation
review. Work on `docs/stage-5b-specification` from that verified `main` and deliver
a Draft PR with documentation only. See [scope](docs/STAGE_5B_SPECIFICATION.md) and
[readiness](docs/STAGE_5B_READINESS.md). Financial design decisions P01–P11 remain
proposals; no Stage 5B implementation approval has been issued. Do not change
application code, tests, dependency files, workflows or Firebase rules in this slice.
No merge, auto-merge, deployment, Stage 5C, actual deductions or hardware work.
Earlier stage-specific branch/authorization text below is historical scope; these
current instructions govern this documentation slice.

## Scope and authority

### Current local V2 authorization — 13 December 2026

[Master Specification](docs/v2/MASTER_SPECIFICATION.md) and
[explicit implementation authorization](docs/v2/IMPLEMENTATION_AUTHORIZATION.md)
supersede conflicting historical product and branch instructions. Implement locally
on `feat/eazy-v2-implementation` from `ef62585bfbb4d84764c513372b72e8bbcdf121ad`.
Local source changes, tests, builds and commits are authorized. No push, PR mutation,
merge, cloud writes, live migration, real payment, firmware upload or physical control.
Preserve original worktrees, Wallet P1 five-attempt retries, CORS, Auth/claims, rules,
security hardening and ledger conservation. Gate only unsupported operations; never
claim synthetic acceptance is real hardware, cloud or native platform acceptance.

### Current user authorization — 30 November 2026

The user supplied [autonomous development authorization v2.0](docs/fyp-continuation/AUTHORIZATION_2026-11-30.md).
It supersedes historical workflow-only branch/stage stopping rules below for the
software activities it explicitly authorizes. Work on the new canonical
`integration/fyp2-completion` branch and suitable new isolated work packages;
preserve historical PR #9–#17, their branches, all original worktrees and the
separate Static Preview. The historical text is retained as the record of its date.

This records user-granted authority; it grants no new financial, security or
physical authority. All substantive safeguards below remain. Preserve the five
transaction attempts, wallet/ledger invariants, current-tenancy scope and pilot
financial isolation. Unresolved Stage 5B P01–P11 remain proposals. Routine fixes
may restore explicitly approved behavior, but policy/contract changes require
separate approval. No main merge, auto-merge, real Firebase data access, cloud
write/deployment, real notification/payment or physical firmware upload/switching.
Use genuine demo-project emulators and synthetic identities; never cloud fallback.
Classify the inherited PR #17 baseline as **UNVERIFIED DEVELOPMENT BASELINE —
NOT MERGE READY** until applicable evidence is satisfied. Passing CI alone does
not close Wallet or Device Binding risks. Maintain a durable execution checkpoint;
continue safe independent work at a gated dependency and never promise unsupported
background execution. Keep at most two major implementation packages active.


This is a new FYP2 project. The authoritative initial product baseline is the
Stage 0 user brief, recorded in [requirements](docs/PRODUCT_REQUIREMENTS.md) and
the [decision register](docs/DECISION_LOG.md). Historical FYP1 material never
overrides it. Preserve `Thngyh/eazy-local` and its branches; do not import its Git
history, backend, security defects or financial behavior.

Stages 0–2 are approved and merged. Stage 2 PR #2 merged at
`16780d19539ddf06d35a5fdc826ed7042ff5cadd`. The user explicitly authorized
**Stage 3 Electricity Telemetry, Device Simulator and Usage Aggregation** on
25 October 2026 (Asia/Kuala_Lumpur). That stage is complete.

On 27 October 2026 (Asia/Kuala_Lumpur), the user explicitly authorized
**Stage 4 S4.1–S4.5: Wallet & Financial Ledger**, under EAZY-S4-SPEC-001 v1.0
and the readiness review. Work only on `feat/stage-4-wallet-ledger`, from
verified latest main, and create a Draft PR targeting `main`. Stop for explicit
user review and merge authorization. Do not merge, enable auto-merge or deploy.
Stage 4 permits emulator-only simulated funding, Personal/Home Wallets, an
immutable balanced ledger, idempotent atomic transfers, scoped Owner adjustments
with recent Firebase re-authentication, and authenticated Flutter wallet UI.
Preserve Stage 0–3 behavior. No real payments, billing deductions, automatic
transfers, AI detection or physical electricity cutoff are authorized.

Stage 3 adds an emulator operator-only Python simulator/ingestion boundary,
validated cumulative evidence/checkpoints, RTDB projection recovery, per-point
hour/day/month observed usage and scoped Flutter monitoring. Production device
credentials, calibration, reset reconciliation and time-boundary allocation remain
open. Preserve historical Stage 0–2 evidence and all later financial requirements.
Stage 3 introduced no wallet/ledger postings, tariffs, Auto Transfer, credit percentages, firmware,
power switching, AI or cloud deployment in this stage.

Record actual failed, blocked and skipped checks alongside passes. Use genuine
SDK/emulator execution locally or through bounded validation-only GitHub Actions;
never fabricate native files, lockfiles or results. No deployment or auto-merge.

## Mandatory boundaries

- Repository `Thngyh/EaZy` must remain PRIVATE. Never change visibility, enable
  public deployment or commit credentials. An inaccessible repository is not proof
  of absence; inspect an existing repository before any write.
- Keep `main` stable. Use the branch authorized for the current slice above and
  await explicit user approval before merging. The earlier Stage 4 branch was
  `feat/stage-4-wallet-ledger`.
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
