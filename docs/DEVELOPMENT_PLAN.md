# Approval-gated development plan

## Current gate — 28 October 2026

Stage 4 and Stage 5A are merged; Stage 5A PR #8 is included in `main` at
`15037f05be3bf746e841bfebe6fafb9a3f7cad0f`. Stage 5A remains non-posting pricing
and observed-usage preview. The user authorized continuing with Stage 5B
**specification/readiness documentation only**, on `docs/stage-5b-specification`.
Review the [Stage 5B specification](STAGE_5B_SPECIFICATION.md) and
[readiness/acceptance matrix](STAGE_5B_READINESS.md); P01–P11 are unapproved proposals.

The proposed first Stage 5B slice uses explicitly isolated synthetic emulator
evidence to verify Custom assessment, collection, outstanding, debt-first funding
and corrections. Ordinary Stage 3 PARTIAL aggregates do not become billable.
Choosing live telemetry instead requires an approved reconciliation/qualification
design first. Documentation approval, implementation approval and merge approval
are separate gates. No implementation, Stage 5C tariff work, Auto Transfer,
hardware/control or deployment is authorized by this continuation. The broader
Stage 5 row below remains a product roadmap, not permission to implement it all.

> Stage 4 S4.1–S4.5 was explicitly authorized on 27 October 2026 (Asia/Kuala_Lumpur). See [current implementation and validation](STAGE_4_REPORT.md). Earlier approval gates below remain historical planning context; merge and deployment are still separately gated.

## APPROVED REQUIREMENTS

Stage 0 ends after repository creation, documentation, validation and initial
documentation commit. User approval is required before Stage 1. Use stable `main`
and isolated future feature branches. Preserve the approved stack, FYP1 and
repository privacy; configure no automatic public deployment.

## IMPLEMENTATION PROPOSALS

### Stage 0 — Foundation (completed and approved)

Check authenticated GitHub identity, repository existence/contents and Private
visibility. Establish independent local repository/remote. Record all requirements,
module boundaries, financial/control invariants, design provenance, contracts,
tests and open issues. Validate Markdown links, 24-group coverage, secret
safeguards and absence of application implementation. Commit/publish through an
authenticated mechanism and verify actual remote state. Record limitations
honestly; the user created the repository through GitHub when CLI creation was
blocked. See [verification](STAGE_0_VERIFICATION.md).

### Stage 1 — Development skeleton and identity boundary (approved and merged)

The user explicitly approved this slice on 25 October 2026, based on
`253dafd847d948024a9d169af6db7769354cd920`. Actual implementation and tool blockers
are recorded in [the Stage 1 report](STAGE_1_REPORT.md). The planned sequence is:

1. Create `feat/stage-1-foundation` from verified `main`; keep FYP1 read-only.
2. Confirm supported Python/Flutter/Firebase tooling versions and lock dependency
   versions. Propose a new layout: `apps/flutter/`, `backend/`, `firebase/`,
   `docs/` and tooling scripts. Tests live beside the Python and Flutter projects
   to use their native tooling. Do not import old history/source architecture.
3. Add the minimal FastAPI `/api/v1` application skeleton, settings, health endpoint,
   error envelope, Service/Repository interfaces and emulator-only adapters.
   No billing, wallet posting or device switching business behavior in this slice.
4. Configure Emulator Suite with a `demo-` project, default-deny security posture,
   explicit environment checks and no automatic cloud fallback. Define IAM/rules
   design before adding any direct client data access.
5. Establish Firebase token verification and single-role/current-scope authorization
   interfaces with controlled test identities. Resolve role provisioning, verifier
   separation and immediate live-stream revocation design before enabling them.
6. Initialize Flutter shared theme/application shell using the verified yellow/
   white tokens and truthful development labels. Owner Web and Tenant Android
   are the initial validation targets; Owner Android stays planned. Confirm font
   availability/licensing and proposed routing/state packages before selection.
7. Add meaningful smoke/negative-auth/environment-isolation checks, formatting/
   static checks and a private-repository CI proposal with no deployment job.
   Document reproducible emulator commands and evidence. CI is proposed as
   lint/type/unit checks plus SDK/emulator checks after runner provisioning;
   the conditionally accepted review follow-up explicitly authorizes a PR-only
   validation workflow, with no deployment or automated merge.
8. Review the slice and unresolved decisions before Stage 2. Approval of a skeleton
   does not authorize real top-ups, production tariff claims or physical control.

Exit criteria: reproducible emulator-only startup; same Python logic through
local adapters; no cross-environment fallback; invalid/unauthorized identities
denied; shared theme/shell renders; no committed secrets; no cloud deployment.
Financial and hardware behavior remains unimplemented until its specification
blockers are resolved and its stage is approved.

### Stage 2 — Property, tenancy and monitoring management (approved and merged)

Baseline: merged Stage 1 PR #1 at `2a24c787071e4e01cc7033a82177d5ac61b35651`.
Historical Stage 2 approval authorized its feature branch and Draft PR. PR #2
is now merged at `16780d19539ddf06d35a5fdc826ed7042ff5cadd`. Implement local persistent Firestore services/repository,
strict API contracts, current scoped authorization and real Flutter forms.

Dependency order: identity/current role → property ownership → units/points →
hashed invitation and pending request → atomic explicit-scope approval → live
membership checks and termination → logical device assignment/history → responsive
UI and negative/concurrent integration tests. No direct client database grants.

Exit criteria: real Auth+Firestore+RTDB integration, no cross-owner reads/writes,
no access pending/rejected/ended, concurrent decisions/assignments safe, stale
updates rejected, Stage 1 tests retained, genuine Flutter analysis/tests/builds,
updated contracts/evidence and a reviewable draft. Local operator device fixtures
are the implemented provisioning boundary; production enrollment remains open.
See [implementation and actual checks](STAGE_2_REPORT.md).

### Stage 3 — Telemetry, simulator and observed usage (explicitly authorized)

The user authorizes `feat/stage-3-telemetry` from merged Stage 2 main, local
operator simulator ingestion, validation, accepted evidence/checkpoints, recoverable
RTDB projection, Malaysian per-point aggregates, scoped APIs/UI and real emulator/
Flutter validation. Finish with a Draft PR to main; do not merge or begin Stage 4.
Unresolved production authentication, reset, boundary allocation and overlap policies
are handled through the conservative [Stage 3 subset](STAGE_3_TELEMETRY.md).
Preserve historical reports. See [actual results and limits](STAGE_3_REPORT.md).

### Subsequent proposed dependency sequence

| Stage | Deliverable | Prerequisite / gate |
| --- | --- | --- |
| 2 | Property/unit/tenancy, join approval, monitoring point and device identity | Scope model, revocation strategy and negative authorization tests |
| 3 | Validated telemetry simulator/ingestion, device epochs, usage aggregates | Counter validation and overlap/boundary policies; no physical switching |
| 4 | Ledger, Personal/Home wallet and protected FYP test verification | Reviewed account mapping, amount limits, verifier policy, conservation/replay tests |
| 5 | Versioned Custom/TNB pricing, one-minute billing, month close/corrections | Official tariff package plus rounding/effective-date/late-data decisions |
| 6 | Manual/Auto Transfers, cycles/thresholds and notifications | Arrears semantics, trigger re-arm/order and warning policy resolved; concurrency tests |
| 7 | Lock/control state machine and device simulator | Transfer-before-cutoff integration, retry/expiry and physical evidence protocol |
| 8 | Reports and evaluated Python/scikit-learn AI | Quality history, disjoint coverage, validated datasets/models/metrics; no control authority |
| 9 | Staging integration and appropriate controlled-load hardware validation | Security, backup/replay, tariff evidence and validated physical design |
| 10 | Production readiness / real-installation review | Separate authorization, operational/safety evidence and environment configuration |

The sequence is a proposal rather than permission to execute all stages. UI
features accompany their verified backend capabilities; no mock financial or
physical success should be presented as real. Deployment is separately reviewed
and never changes repository visibility.

### Review and change management

For each slice, update specifications and decision provenance, implement only
approved scope, run relevant checks, inspect diffs/secrets and create a reviewable
change. Avoid speculative abstractions or importing FYP1 behavior to fill gaps.
Record proposed policy changes for approval before they alter charging, access or
control semantics. Merge to stable `main` only after the slice meets its gate.

## UNVERIFIED TECHNICAL ASSUMPTIONS

Tooling versions, package choices, CI availability, Firebase projects/IAM, scheduler
runtime, command transport and production budget are not established. Exact Stage
1 contents may be adjusted by user approval without treating later stages as
automatically authorized.

## FUTURE DEPLOYMENT VALIDATION

No Stage 0 deploy commands, workflows, project provisioning or credentials are
created. Staging/Production deployment requires validated configuration and an
explicitly authorized deployment step after implementation and checks.
