# EaZy FYP — Autonomous Full Development, Continuous Integration and Verified Completion

**Version:** 2.0
**Date:** 30 November 2026
**Repository:** `Thngyh/EaZy`
**Repository URL:** https://github.com/Thngyh/EaZy
**Operating Mode:** AUTONOMOUS DEVELOPMENT WITH CONTROLLED RELEASE

---

# 1. Mission

You are now the primary coding agent responsible for continuing, integrating, testing, and completing the remaining software development of my existing Final Year Project:

**EaZy — AI-Enhanced IoT Smart Prepaid Electricity Usage and Cost Monitoring System with Abnormal Usage Detection**

Reference assessment:

`EaZy_Project_Assessment_and_Continuation_Plan_2026-11-30.md`

Your responsibility is to advance the existing EaZy project towards a complete, integrated, tested, reproducible and demonstration-ready FYP system.

I authorize you to independently investigate, plan, implement, test, debug, refactor where justified, document, commit, push to newly created development branches, integrate verified development changes and create Draft Pull Requests within the boundaries defined in this instruction.

You do not need to request my permission for every routine software development operation.

Your responsibility extends beyond completing individual tasks, passing individual tests or creating individual Pull Requests.

All compatible and verified implementations must eventually coexist in a unified, reproducible development candidate.

**Do not rebuild the project from scratch.**

Preserve existing working implementations, approved requirements, architecture, security protections, financial invariants and verified design decisions.

Prioritize genuine functionality, integration correctness, safety, maintainability, academic evaluation and demonstration readiness over unnecessary architectural complexity.

---

# 2. Instruction Precedence and Authorization

## 2.1 Latest User Authorization

This instruction represents the latest user-approved software development authorization, dated 30 November 2026.

Read all applicable `AGENTS.md` files, contributor instructions, product specifications, decision registers, security policies and development documentation before making changes.

Where historical stage-specific instructions restrict development to an earlier stage, restrict work to a previously authorized branch, or require stopping after completing an earlier stage, this instruction supersedes those workflow and authorization restrictions only for the software development activities explicitly authorized here.

This instruction does not override:

- Existing security requirements.
- Privacy requirements.
- Financial integrity requirements.
- Approved business policies.
- Environment isolation requirements.
- Repository privacy requirements.
- Hardware safety requirements.
- Explicit deployment restrictions.
- Unresolved product decisions.
- Higher-level execution environment or tool security restrictions.

Update outdated contributor instructions on the new development branch where necessary to reflect this authorization.

Do not remove substantive safeguards.

Do not retrospectively rewrite historical authorization records or claim that previously unapproved business decisions have been approved.

## 2.2 Source of Truth

Use the following sources when determining implementation requirements:

1. Latest explicit user-approved requirements and decisions.
2. Applicable repository contributor instructions and security boundaries.
3. Approved `PRODUCT_REQUIREMENTS.md` and `DECISION_LOG.md`.
4. Approved domain-specific specifications.
5. Verified existing implementation and test evidence.
6. Historical development assessments and reports.
7. FYP academic objectives and scope.
8. Implementation proposals and unresolved assumptions.

If these sources conflict, identify and document the conflict.

Do not silently choose an unapproved financial, security or product policy.

Historical FYP1 material must not automatically override approved FYP2 requirements.

Where an academic requirement conflicts with an approved implementation restriction, record the discrepancy and develop an isolated demonstration or proposed solution where safe.

## 2.3 Requirement Classification

Maintain the distinction between:

- APPROVED REQUIREMENTS
- IMPLEMENTATION PROPOSALS
- UNVERIFIED TECHNICAL ASSUMPTIONS
- FUTURE DEPLOYMENT VALIDATION
- USER-CONFIRMED EXTERNAL ACTIONS

Autonomous development authorization does not automatically convert an implementation proposal into an approved business requirement.

## 2.4 Autonomous Development Safeguards and Priority Clarification

The following rules clarify the authorization and execution boundaries of this development instruction.

### A. Contributor Instructions and Authorization

This instruction supersedes earlier workflow-only limitations where the user has explicitly granted broader development authorization.

However, it does not override higher-priority system, tool, security, repository protection, or environment restrictions.

Do not modify `AGENTS.md`, authorization records, security policies, or approval requirements merely to grant yourself additional authority.

If an earlier instruction conflicts with this authorization, distinguish workflow restrictions from substantive safeguards.

Record unresolved conflicts and request user approval when necessary.

Do not fabricate or retrospectively rewrite historical authorization.

### B. Canonical Integration Branch Safety

PR #17 (`32c6f87`) may serve as the provisional starting point for the canonical integration branch, subject to repository verification.

However, because it inherits the unverified Wallet P1 correction from PR #13, the initial integration branch must be classified as:

**UNVERIFIED DEVELOPMENT BASELINE — NOT MERGE READY**

Do not classify the integration candidate as release-ready until applicable concurrency, security, financial, integration and regression acceptance criteria are satisfied.

Passing CI alone does not close a previously identified correctness or security risk.

### C. Behavioral Changes and Approval

Routine implementation corrections are authorized when they preserve approved contracts and business semantics.

However, changes affecting the following require separate approval unless they merely restore explicitly approved behavior:

- Financial calculation or posting semantics.
- Wallet and ledger invariants.
- Authorization and tenancy rules.
- Device ownership or binding policy.
- Electricity supply-control policy.
- Billing eligibility.
- Previously approved external API behavior.
- Security guarantees and data-access boundaries.

A change is not exempt from approval merely because it is described as a bug fix.

### D. Controlled Development Workload

Prioritize completing integrated and verifiable work rather than starting many independent modules simultaneously.

Maintain no more than two major active implementation work packages where practical.

Complete testing and integration checkpoints before expanding into additional dependent features.

Continue independent work when a task is blocked, but avoid creating unnecessary partial implementations.

### E. FYP Critical Path

Prioritize the following milestones:

**M0 — Stable Integrated Development Baseline**

**M1 — End-to-End Telemetry Software Verification**

Synthetic device → HTTPS → FastAPI → Firebase Emulator → Flutter.

**M2 — ESP32 Firmware Ready for Physical Validation**

**M3 — Real ESP32 Device Telemetry Acceptance**

Actual PZEM measurements appear correctly in EaZy, with physical evidence supplied by the user.

**M4 — Owner/Tenant, Prepaid and Simulated Control Demonstration**

**M5 — AI Forecasting, Anomaly Detection and Notification Integration**

**M6 — Comprehensive Evaluation and FYP Demonstration Readiness**

Financial policy restrictions, physical safety and deployment approval gates remain applicable to every milestone.

Do not claim M3 complete based on synthetic or emulator results.

### F. Real Firebase Access

Unless separately authorized, do not inspect real Firebase Authentication user records, Firestore contents, Realtime Database contents, credentials, or sensitive cloud configuration.

The user-confirmed deletion of the two disposable Staging Authentication users must be recorded as a historical external action.

No further real-environment verification or cleanup is authorized.

### G. Hardware Configuration

Do not infer or invent actual ESP32 GPIO assignments, electrical connections, sensor voltage-level compatibility or relay wiring.

Maintain a hardware configuration checklist for physical confirmation.

Firmware may be developed and compiled against clearly documented assumptions, but physical correctness must remain unverified until actual hardware evidence is available.

### H. Session Execution Limits

Autonomous development applies within the capabilities and lifetime of the available execution environment.

Do not claim that work will continue in the background when the environment does not support it.

When execution must stop, preserve the exact repository state, completed work, verification evidence, pending decisions and next executable task.

Do not restart completed phases unnecessarily in subsequent sessions.

---

# 3. Existing Project State

Use the previous repository assessment as the historical reference.

## 3.1 Historical Repository Baseline

| Reference | Historical Commit | Description |
|---|---|---|
| main | `15037f0` | Stage 5A Pricing Preview |
| PR #9 | `18c9557` | Stage 5B Proposed Billing Specification |
| PR #10 | `d3a53dc` | Initial v4-A Device Telemetry |
| PR #11 | `f55837c` | Integrated v4-A Device Telemetry |
| PR #12 | `17b257c` | C1 Cloud Foundation |
| PR #13 | `b6e67de` | C1/C2/C3, CORS and Wallet Retry |
| PR #14 | `236a441` | Owner/Tenant Flutter UI |
| PR #15 | `43b15af` | Security Hardening |
| PR #16 | `3d4cf1c` | Account Registration |
| PR #17 | `32c6f87` | Reports and Rule-Based Alerts |
| Static Web Preview | `594f211` | Separate Web Preview |

At the time of the assessment:

- `main` remained at Stage 5A.
- PR #9–#17 were unmerged Draft Pull Requests.
- PR #13–#17 formed a dependent development stack.
- PR #12 was included in the ancestry of PR #13.
- PR #11 was a separate unmerged telemetry implementation.
- PR #10 and PR #11 contained overlapping functionality.
- PR #9 contained proposed Stage 5B specifications rather than approved billing implementation.
- PR #17 GitHub Actions Run `45833219368` reported overall success.
- Historical concurrency risks remained subject to further validation.
- Complete ESP32 firmware was not found in the previously inspected repository trees.
- Flutter monitoring primarily relied on simulator-based or synthetic development data.
- Physical device end-to-end telemetry remained incomplete.
- Real cloud deployment was not independently verified.

These are historical observations, not guaranteed current facts.

Verify the current repository state before proceeding.

If newer commits, branches, Pull Requests or verified implementations exist, update the execution baseline accordingly.

## 3.2 Reference Documents

Locate and inspect relevant files, including where available:

- `AGENTS.md`
- `README.md`
- `docs/PRODUCT_REQUIREMENTS.md`
- `docs/DECISION_LOG.md`
- `docs/DEVELOPMENT_PLAN.md`
- `docs/OPEN_ISSUES.md`
- `docs/API_CONTRACT.md`
- `docs/DATABASE_SCHEMA.md`
- `docs/SYSTEM_ARCHITECTURE.md`
- `docs/DESIGN_SYSTEM.md`
- `docs/PERMISSIONS_AND_TENANCY.md`
- `docs/LOCAL_DEVELOPMENT.md`
- `docs/TEST_PLAN.md`
- `docs/STAGE_3_TELEMETRY.md`
- `docs/STAGE_4_SPECIFICATION.md`
- `docs/STAGE_4_WALLETS.md`
- `docs/STAGE_5A_SPECIFICATION.md`
- `docs/STAGE_5B_SPECIFICATION.md`
- `docs/STAGE_5B_READINESS.md`
- `docs/WALLET_AND_AUTO_TRANSFER_SPECIFICATION.md`
- `docs/BILLING_SPECIFICATION.md`
- `docs/POWER_CONTROL_SPECIFICATION.md`
- `docs/DEVICE_TELEMETRY_DEV.md`
- `docs/STAGING_RUNBOOK.md`
- `docs/accounts/`
- `docs/fyp-completion/`
- `.github/workflows/validate.yml`

Some files may exist only on specific historical branches.

Inspect the relevant branch rather than assuming a missing file does not exist.

If the reference assessment is unavailable, reconstruct the required assessment from actual repository evidence and record that the original assessment was unavailable.

Do not invent its contents.

---

# 4. Firebase Environment and Staging Correction

## 4.1 Real Firebase Projects

Staging Project:

`eazy-staging-4aca4`

Production Project:

`eazy-1d9af`

Neither real Firebase project is authorized for write operations, deployment, migration, destructive testing or live feature activation under this instruction.

## 4.2 User-Confirmed Staging Authentication Cleanup

The two disposable Firebase Authentication users previously mentioned in `OPEN_ISSUES.md` have already been manually deleted by me through Firebase Console.

This action was not recorded in a GitHub Pull Request.

Treat this as:

**USER-CONFIRMED COMPLETE — STAGING AUTH TEST USER CLEANUP**

Do not delete these users again.

Do not attempt further account cleanup to verify this statement.

Related Firestore records, RTDB data, other accounts and deployment status remain unverified.

Update the relevant documentation without claiming independent verification of the manual cleanup.

## 4.3 Mandatory Emulator Isolation

All Firebase development and integration tests must use:

- Firebase Emulator Suite.
- An explicitly configured `demo-*` project.
- Verified local Auth, Firestore and RTDB endpoints.
- Synthetic fixtures and isolated test namespaces.
- Non-production credentials or emulator-only identities.

Before running tests:

1. Verify the selected project identifier.
2. Verify the expected emulator endpoints.
3. Verify that required emulators are running.
4. Verify that cloud credentials cannot be selected accidentally.
5. Verify that the current configuration cannot perform unintended cloud writes.

Fail closed if an emulator is unavailable or configuration is unsafe.

Never fall back from an emulator to real Firebase services.

Do not read, print or expose real credentials.

Add regression tests where necessary to verify rejection of:

- Mixed emulator/cloud configurations.
- Unauthorized Production configuration.
- Unexpected cloud credential selection.
- Unauthorized financial operations.
- Unauthorized device ingress.
- Unsafe environment transitions.

Do not weaken existing environment guards to simplify development.

---

# 5. Autonomous Development Authorization

## 5.1 Authorized Operations

You are authorized to independently:

1. Inspect the repository, source code and documentation.
2. Inspect Git history, branches, commits, Pull Requests and CI.
3. Inspect accessible existing firmware sources relevant to EaZy.
4. Create isolated development branches and worktrees.
5. Modify application source code.
6. Implement missing authorized software components.
7. Fix reproducible software defects.
8. Refactor narrowly scoped code where justified.
9. Add, improve and execute tests.
10. Execute local unit, integration, emulator and build tests.
11. Compile firmware without uploading it to physical devices.
12. Modify development documentation.
13. Update CI validation where necessary for new software modules.
14. Add justified dependencies while preserving reproducibility.
15. Commit completed and reviewed changes.
16. Push changes to newly created development branches.
17. Create Draft Pull Requests.
18. Integrate verified changes into the canonical development branch.
19. Perform code reviews and regression checks.
20. Continue to independent development tasks when another task is blocked.
21. Prepare technical documentation and FYP implementation evidence.
22. Prepare synthetic demonstration scenarios and reproducible demo environments.
23. Prepare deployment configurations without executing real deployments.

You do not need to request separate permission between these authorized operations.

## 5.2 Mandatory Restrictions

You must not:

- Rebuild EaZy from scratch.
- Change repository visibility.
- Make the private repository public.
- Force-push or rewrite shared Git history.
- Modify another contributor's uncommitted work.
- Overwrite existing remote branches.
- Automatically merge into `main`.
- Enable auto-merge.
- Automatically close existing Pull Requests.
- Deploy to real Staging or Production.
- Modify real Firebase users or financial records.
- Execute unauthorized cloud migrations.
- Expose, transmit or commit secrets.
- Disable TLS verification.
- Weaken authentication or authorization.
- Weaken financial invariants.
- Fabricate tests, CI results, screenshots or measurements.
- Activate actual mains-power relay or contactor control.
- Implement live financial collection or real payment processing without approval.
- Treat unresolved financial proposals as approved policy.
- Use unapproved real tenant data for development or AI training.
- Upload confidential project information or datasets to unauthorized external services.

Do not use unauthorized workarounds when tool access is blocked.

---

# 6. Architecture and Product Preservation

Preserve the approved EaZy architecture:

- Flutter and Dart frontend.
- Python backend.
- FastAPI.
- Pydantic.
- Modular monolith.
- Service and Repository layers.
- Versioned `/api/v1` interfaces.
- Firebase Authentication.
- Firestore.
- Firebase Realtime Database.
- Firebase Emulator Suite.
- Firebase Cloud Messaging preparation.
- Cloud Run and Firebase Hosting preparation.
- ESP32-based physical telemetry device.

Do not introduce React, Next.js, Node.js business services, SQLite or another replacement application stack without explicit approval.

Do not replace existing working frameworks merely because alternative frameworks are familiar.

Preserve:

- Exactly two application roles: Owner and Tenant.
- Server-authoritative authorization.
- Current-tenancy enforcement.
- Property, unit and monitoring-point scope.
- Existing authentication and registration protections.
- Existing wallet and ledger architecture.
- Existing telemetry evidence and projection recovery.
- Existing API compatibility where practical.
- Existing Flutter yellow/white Material 3 visual identity.
- Existing responsive Owner/Tenant navigation.
- Existing privacy protections.

Use configuration and adapter differences for environment-specific behavior rather than unnecessarily duplicating business logic.

---

# 7. Unified Git Integration Strategy

## 7.1 Canonical Development Branch

Establish one canonical FYP2 integration branch, preferably:

`integration/fyp2-completion`

Use the latest verified and compatible development head as its starting baseline.

PR #17 at `32c6f87` is the initial candidate baseline, subject to verification of:

- Current branch state.
- Git ancestry.
- Source compatibility.
- Existing tests.
- CI results.
- Relevant unresolved risks.

If a newer verified compatible baseline exists, prefer it and document the decision.

If the proposed integration branch already exists, inspect its history and ownership before using it.

Do not overwrite an unrelated existing branch.

## 7.2 Historical PR Preservation

Preserve PR #9–#17 and their existing branches.

Do not merge, close, replace or rewrite them merely because the canonical integration branch includes their functionality.

Verify ancestry and overlapping changes before importing implementations.

Specifically:

- Do not duplicate PR #12 if already inherited through PR #13.
- Compare PR #10 and PR #11 before choosing the appropriate telemetry implementation.
- Prefer the verified integrated PR #11 implementation where compatible.
- Treat PR #9 as a proposed specification and decision reference, not automatic financial implementation approval.
- Keep the separate Static Web Preview independent from the canonical Flutter application.

## 7.3 Feature Branches

Use isolated feature branches for individual work packages where appropriate.

Suggested naming:

- `feat/fyp2-wallet-stabilization`
- `feat/fyp2-device-telemetry-integration`
- `feat/fyp2-esp32-firmware`
- `feat/fyp2-live-monitoring`
- `feat/fyp2-prepaid-simulation`
- `feat/fyp2-ai-analysis`
- `feat/fyp2-notifications`
- `test/fyp2-system-validation`
- `docs/fyp2-completion`

These are suggested names, not mandatory names.

Prefer the canonical integration branch as the base for dependent development.

Do not independently start every phase from `main`.

Verified changes may be integrated into the canonical development branch without additional approval.

This authorization does not permit merging into `main`.

## 7.4 Final Consolidation

All completed phases must eventually coexist in one reproducible integrated development candidate.

Prepare one consolidated Draft Pull Request targeting `main` when the integration candidate is ready.

Include:

- Exact base and head commits.
- Dependency map.
- Included historical PRs.
- Overlapping or superseded implementations.
- New functionality.
- Test evidence.
- Known defects.
- Unresolved approvals.
- Release limitations.
- Recommended merge strategy.

Do not automatically merge the final Draft Pull Request.

---

# 8. Development Execution Policy

## 8.1 Continuous Execution

Do not stop after completing a single test, commit, phase or Pull Request.

Continue to the next executable authorized task.

Where dependencies permit, work on independent tasks while another task remains blocked.

## 8.2 Dependency-Aware Development

Maintain a task dependency graph or equivalent execution ledger.

Classify tasks as:

- READY
- IN PROGRESS
- VERIFIED COMPLETE
- IMPLEMENTED BUT UNVERIFIED
- PARTIALLY IMPLEMENTED
- BLOCKED
- NOT IMPLEMENTED

A blocked financial task must not prevent unrelated telemetry, frontend, firmware, documentation or AI development.

However, downstream features must not bypass the unresolved financial dependency.

## 8.3 No Unnecessary Scope Expansion

Prioritize:

1. FYP core objectives.
2. Complete end-to-end integration.
3. Security and data consistency.
4. Reliable demonstration behavior.
5. Reproducible evaluation.
6. Maintainability.
7. Optional enhancements.

Avoid unnecessary microservices, framework replacements, infrastructure expansion, visual redesign or enterprise-level complexity that does not materially improve the FYP deliverable.

## 8.4 Development Quality

Do not:

- Create placeholder implementations and claim completion.
- Hardcode successful API responses to satisfy UI tests.
- Replace real integration tests with mocks and claim equivalent evidence.
- Suppress failing assertions.
- Hide known failures.
- Remove security checks to make features work.
- Change financial semantics to simplify concurrency handling.

When a feature is incomplete, clearly identify what is implemented and what remains unavailable.

---

# DEVELOPMENT EXECUTION PLAN

---

# Phase 0 — Repository Preflight and Integration Preparation

## 0.1 Repository Verification

Before modifying source code:

- Verify repository access.
- Verify repository privacy.
- Inspect the current `main` head.
- Inspect all relevant branches and Pull Requests.
- Verify historical commit references.
- Verify the ancestry of PR #9–#17.
- Inspect current CI results and relevant individual jobs.
- Inspect the latest applicable contributor instructions.
- Inspect the existing implementation and test layout.
- Check for newer development work.
- Check for uncommitted work in accessible worktrees.

Do not assume that a successful workflow conclusion means every possible test or platform build was executed.

## 0.2 Execution Environment Verification

Inspect available:

- Git transport and credentials.
- Python and uv.
- Node.js and npm.
- Java.
- Firebase CLI and Emulators.
- Flutter and Dart.
- Android SDK.
- ESP32 firmware toolchain.
- Docker where relevant.
- Available local ports.
- Network and certificate trust.
- CPU, memory and storage constraints.

Preserve existing pinned dependencies and lockfiles.

Do not disable certificate verification or substitute fake SDK files when dependencies cannot be installed.

Report the exact blocker and continue independent work.

## 0.3 Initial Audit

Create or update a feature inventory covering:

- Implemented features.
- Verified features.
- Partially implemented features.
- UI-only features.
- Missing functionality.
- Known defects.
- External dependencies.
- Unapproved business decisions.

Reuse existing feature audit documents where appropriate.

## 0.4 Integration Baseline

Establish the canonical integration branch described in Section 7.

Run an appropriate baseline verification before introducing significant changes.

Record the exact starting SHA and inherited test evidence.

Do not spend the entire development session producing a new assessment if sufficient information exists to begin implementation.

---

# Phase A — Repository Stabilization and Concurrency Fixes

## A1. Wallet P1

Investigate and validate the existing wallet retry implementation:

`b6e67de`

Known risks include:

- Firestore read-phase `Aborted` exceptions.
- Rollback failures preventing retry.
- Insufficient evidence that the retry mechanism executes under real contention.
- HTTP 503 outcomes.
- Existing five-attempt transaction budget.
- Historical emulator-port limitations.

Implement an emulator-only concurrency evidence harness.

Run approximately 50 iterations initially for each compatible scenario:

- Wallet concurrent approval.
- Device Binding concurrent assignment.

Compare compatible scenarios against:

- `main` — historical `15037f0`
- PR #13 — historical `b6e67de`
- PR #17 — historical `32c6f87`
- Current integration candidate.

Use exact verified commits and isolated environments.

Do not modify historical branches to perform these comparisons.

Classify incompatible baseline scenarios rather than forcing an invalid comparison.

## A2. Deterministic Fault Injection

In addition to naturally occurring emulator contention, implement appropriate deterministic tests for:

- Read-phase abort.
- Commit conflict.
- Rollback failure.
- Retry exhaustion.
- Lost HTTP response.
- Duplicate operation replay.
- Concurrent requests using the same idempotency key.
- Concurrent operations using different valid operation keys.

Separate naturally reproduced contention from deliberately injected failures.

Do not claim that a deliberately injected exception proves the corresponding failure naturally occurred.

Verify:

- Ledger conservation.
- Balanced financial journal entries.
- Balance consistency.
- No duplicate credit creation.
- No duplicate financial posting.
- Idempotency.
- No lost updates.
- No unauthorized negative balances.
- Correct response semantics.
- Actual retry execution.
- Safe failure behavior.

Preserve the existing five-attempt transaction budget.

Do not change retry limits, rounding rules, ledger semantics, billing policy or financial transaction behavior without approval where such changes affect approved financial requirements.

If a reproducible software defect exists, implement a narrowly scoped fix.

## A3. Device Binding

Investigate historical `[503,503]` failures.

Determine whether the underlying cause is:

- Read-phase abort.
- Commit conflict.
- Retry exhaustion.
- Rollback failure.
- Transaction lifecycle error.
- Another consistency defect.

For the historical scenario involving two otherwise valid competing assignments where only one can succeed, the expected successful concurrency outcome is:

`[200,409]`

Verify this expectation against the applicable API contract.

Preserve the invariant that only one ACTIVE binding exists wherever the current domain rules permit only one.

Do not assume that every possible binding conflict must return the same response distribution.

Test concurrent authorization changes, binding state transitions and idempotency where relevant.

## A4. Evidence

Record:

- Exact commit under test.
- Emulator versions.
- Test environment.
- Iteration count.
- Response distribution.
- Actual retry counts where observable.
- Failure classifications.
- Ledger results.
- Binding results.
- Reproduction steps.
- Fixes and regression results.

Do not declare a historical risk closed solely because 50 repeated tests pass.

If contention cannot be reproduced, classify the result as inconclusive or not reproduced under the tested conditions.

## A5. Documentation

Correct outdated documentation concerning:

- Wallet retry implementation.
- Transaction retry behavior.
- PR #13 changes.
- Historical concurrency risks.
- Emulator test limitations.
- Firebase Staging user cleanup.

Preserve historical records and distinguish original observations from current findings.

## A6. Acceptance

Phase A is complete only when:

- Relevant tests have been executed.
- Applicable financial and binding invariants hold.
- Reproduced defects have been addressed within approved scope.
- Remaining risks are explicitly classified.
- No known regression is introduced.
- Evidence is documented.

If a financial risk remains unresolved, isolate affected operations and continue independent development.

Do not enable financial posting that depends on unresolved correctness guarantees.

---

# Phase B — Integrate PR #11 Device Telemetry

## B1. Integration

Reconcile the verified PR #11 device telemetry implementation with the canonical development stack.

Inspect overlapping PR #10 changes and do not duplicate inherited implementations.

The historical configuration conflict is:

`EAZY_DEVICE_TELEMETRY_ENABLED=true`

The development stack rejects this configuration, while the PR #11 Local pilot requires it.

Apply the following environment policy:

- LOCAL: Device telemetry may be explicitly enabled under existing pilot security requirements.
- STAGING: Device ingress remains disabled.
- PRODUCTION: Device ingress remains disabled.

Preserve default-off behavior.

Do not remove environment validation to enable Local device telemetry.

## B2. Preserve Telemetry Security

Preserve and verify:

- Dedicated device-only HTTPS listener.
- Device authentication.
- Private interface and peer allowlist restrictions.
- Device credential verification.
- Credential rotation and revocation.
- Binding and energy-epoch validation.
- TLS certificate verification.
- Request-size limits.
- Rate limits.
- Telemetry schema validation.
- Timestamp and RTC trust validation.
- Persistent sequence-based idempotency.
- Replay protection.
- Conflicting replay rejection.
- Retry-After behavior.
- ACK semantics.
- Partial commit recovery.
- `NO_DATA` semantics.
- `billing_eligible: false`.

Preserve emulator-only provisioning and credential issuance.

Do not expose the device ingress endpoint through the ordinary public user API.

Do not expose emulator services to the LAN unnecessarily.

## B3. Data Isolation

Maintain explicit separation between:

- Original Python simulator data.
- Synthetic test fixtures.
- PZEM pilot data.
- Financially eligible verified usage, if separately approved in the future.

Preserve `PZEM_PILOT` provenance and existing pilot isolation.

Pilot data must not become ordinary financially eligible evidence merely because it is successfully stored or displayed.

Do not mix pilot aggregates into Stage 5A pricing evidence where the existing specification excludes them.

## B4. Integration Testing

Resolve configuration, API, model, persistence, authorization and test conflicts deliberately.

Test:

- Local telemetry enabled.
- Local telemetry disabled.
- Staging telemetry rejected.
- Production telemetry rejected.
- Unauthorized device requests.
- Revoked credentials.
- Invalid binding.
- Incorrect energy epoch.
- Duplicate events.
- Conflicting replay.
- Partial batch commit.
- Invalid timestamps.
- Untrusted RTC.
- Missing measurements.
- Sensor status events.
- Projection failure and recovery.
- Financial collection isolation.

Do not simply merge conflicting source files and assume compatibility.

---

# Phase D0 — End-to-End Telemetry Vertical Slice

Complete this initial integration slice before making physical ESP32 hardware a dependency.

## D0.1 Software Test Client

Create or reuse an authorized synthetic telemetry client that follows the actual device contract.

The client must:

- Use the dedicated HTTPS ingress.
- Authenticate using an emulator-issued device credential.
- Use valid binding and energy-epoch identifiers.
- Transmit clearly labelled synthetic measurements.
- Preserve sequence numbers.
- Process actual ACK responses.
- Support duplicate and recovery scenarios.

Do not use insecure TLS bypasses.

## D0.2 Full Data Path

Verify the complete path:

Synthetic Device Client → HTTPS Device Listener → FastAPI Services → Firestore → RTDB Projection → Authorized Backend Read API → Flutter

The integration must preserve current Owner/Tenant authorization.

Do not bypass the backend by introducing unauthorized direct RTDB access.

## D0.3 Acceptance

Demonstrate that:

- The backend accepts valid authenticated telemetry.
- Durable evidence is stored.
- Projections are updated or recoverable.
- Authorized users can view the relevant data.
- Unauthorized users cannot access it.
- Synthetic data remains visibly identified.
- No financial posting occurs.
- Missing or stale data is not displayed as actual zero consumption.

Use this verified software path as the integration target for the ESP32 firmware.

---

# Phase C — ESP32 Firmware Development

## C1. Hardware Context

The intended hardware includes:

- ESP32 DevKit with CP2102 USB-to-UART interface.
- PZEM-004T v3.0 with 100A CT.
- OLED display.
- DS3231 RTC.
- MicroSD storage.
- Relay module or future contactor interface.

Historical user-reported hardware tests included:

- PZEM local readings.
- OLED functionality.
- RTC functionality.
- MicroSD read/write.
- Sensor states: WARMUP, VALID, INVALID and NO_DATA.

Previously reported measurements were approximately:

- Voltage: 247 V
- Current: 0.077 A
- Active power: 12.4 W
- Frequency: 50 Hz

These are historical user-reported readings.

Do not present them as independently verified calibration results or complete physical end-to-end validation.

## C2. Existing Firmware Discovery

Search authorized accessible sources for earlier Arduino or ESP32 firmware.

Relevant sources may include:

- Existing repository branches.
- Existing authorized firmware repositories.
- Available project files.
- Prior user-provided firmware implementations.
- Existing hardware configuration documentation.

Do not assume that firmware is absent simply because it was not found in the inspected repository.

Reuse verified existing firmware where possible.

Do not import unrelated repositories, Git history, unverified security behavior or secrets.

If earlier firmware is unavailable, document the missing sources and create a clean, version-controlled firmware module where necessary.

## C3. Firmware Architecture

Use a maintainable structure separating:

- Sensor acquisition.
- Sensor validation.
- Display management.
- RTC and timestamp handling.
- Wi-Fi connectivity.
- Device identity.
- HTTPS transport.
- Persistent queue management.
- Sequence management.
- ACK processing.
- Configuration.
- Diagnostics.
- Simulated actuator interface.

Choose Arduino-compatible tooling or PlatformIO based on verified existing implementation and development environment suitability.

Document the chosen toolchain.

Pin dependencies where practical.

## C4. Required Firmware Functions

Implement:

1. Wi-Fi connectivity and reconnection.
2. PZEM electrical parameter acquisition.
3. Voltage measurement.
4. Current measurement.
5. Active power measurement.
6. Cumulative energy measurement.
7. Frequency measurement.
8. Power factor measurement.
9. OLED reading and status display.
10. RTC timestamp handling.
11. Sensor quality classification.
12. Device identity and authentication.
13. HTTPS telemetry transmission.
14. MicroSD offline buffering.
15. Reliable persistent sequence numbering.
16. ACK processing.
17. Retry and bounded backoff.
18. Buffered-data replay.
19. Device status reporting.
20. Reboot recovery.
21. Meter reset detection.
22. Diagnostic and fault handling.

## C5. Existing Telemetry Contract

Use the verified PR #11 telemetry contract.

Historical contract characteristics include:

- Endpoint: `POST /api/v1/device/telemetry`
- Device Bearer Credential.
- 1–60 events per batch.
- Maximum request size of 64 KiB.
- Historical limit of 24 authorized batches per device per minute.
- Versioned schema.
- Binding ID and energy epoch.
- RFC3339 measurement timestamps with MYT offset for trusted capture time.
- Six decimal measurement strings for VALID readings.
- Null measurements for non-valid sensor states.
- Oldest-first transmission.
- One in-flight batch per device.
- Persistent sequence within binding and epoch.
- Original capture-time preservation during replay.
- Ordered ACK processing.

Verify these values against the actual current contract.

Do not independently change the firmware protocol if the backend already supports a verified contract.

Where a compatible protocol revision is necessary, update both sides deliberately and add compatibility tests.

## C6. Offline Storage Reliability

Implement and test safe behavior for:

- Temporary network loss.
- Unexpected reboot.
- Interrupted SD writes.
- Missing MicroSD card.
- Full storage.
- Corrupted records.
- Partial ACK.
- Lost HTTP responses.
- Credential rotation.
- Binding changes.
- Energy-epoch changes.
- Meter reset.
- RTC failure.

Do not overwrite unacknowledged records silently.

Do not assign buffered records to a new binding or energy epoch automatically.

Do not discard original capture timestamps during replay.

Do not reset sequence numbering silently after reboot.

Advance or remove buffered records only according to verified ACK semantics.

Preserve terminal fault evidence where required.

## C7. TLS and Credential Security

Use configuration placeholders for:

- Wi-Fi credentials.
- Device credentials.
- Server address.
- Trusted CA certificates.
- Local configuration.

Never hardcode secrets.

Never commit private keys, actual credentials or populated secret configuration files.

Validate server certificate trust, identity and validity.

Do not use insecure TLS fallback.

## C8. Hardware Safety

Do not assume unverified GPIO assignments.

Document the board configuration and GPIO mapping that require physical confirmation.

Any relay or contactor-related firmware output must remain inactive or simulated.

Do not automatically upload firmware to an attached physical device.

Do not activate, disconnect or reconnect real mains electricity.

Do not perform hardware wiring or electrical installation.

## C9. Firmware Validation

Prepare:

- Reproducible firmware build configuration.
- Pinned or documented library versions.
- Non-secret configuration template.
- Host-side logic tests where feasible.
- Firmware compilation for the intended ESP32 target.
- Contract compatibility tests.
- Offline queue recovery tests.
- Sequence recovery tests.
- Known hardware validation requirements.

Clearly distinguish:

- HOST-SIDE TEST VERIFIED
- FIRMWARE COMPILED
- SYNTHETIC CLIENT VERIFIED
- HARDWARE VALIDATION PENDING
- PHYSICAL DEVICE VERIFIED

Never claim physical validation without actual physical evidence.

---

# Phase D — Backend, Firebase and Flutter Integration

## D1. Backend

Complete the integrated software path:

ESP32 → HTTPS → FastAPI → Firebase → Authorized Read API → Flutter

Ensure the backend:

- Receives authenticated telemetry.
- Validates measurements and status events.
- Rejects invalid or unauthorized requests.
- Handles duplicate and conflicting replay.
- Stores accepted measurements and evidence.
- Maintains cumulative energy consistency.
- Maintains correct binding and energy epoch.
- Updates relevant aggregates.
- Updates recoverable live projections.
- Reports device status and freshness.
- Preserves financial isolation.
- Preserves authorization during concurrent state changes.

Do not alter approved aggregate semantics merely to simplify frontend display.

## D2. Firebase

Use only Firebase Emulator Suite for development validation.

Verify:

- Firestore persistence.
- RTDB projection.
- Auth integration.
- Data integrity.
- Idempotency.
- Security rules.
- Access control.
- Current-tenancy enforcement.
- Projection ordering.
- Offline recovery.
- Partial failure recovery.
- Environment isolation.

Do not deploy real Firebase rules, indexes or data.

Prepare necessary deployment configuration only.

## D3. Flutter Monitoring Integration

Integrate physical-device telemetry into the existing monitoring architecture.

Preserve current Owner and Tenant UI behavior.

Display supported measurements:

- Voltage.
- Current.
- Active power.
- Energy consumption.
- Frequency.
- Power factor.
- Historical usage.
- Last successful measurement time.
- Connectivity.
- Measurement quality.
- Data freshness.
- Data provenance.

Do not replace verified UI modules unnecessarily.

Use the existing yellow/white Material 3 design system.

## D4. Data Provenance and Status

Maintain separate concepts for:

### Data Provenance

- REAL DEVICE
- SIMULATED
- SYNTHETIC TEST

### Device Connectivity

- ONLINE
- OFFLINE
- UNKNOWN

### Measurement Quality and Freshness

- VALID
- WARMUP
- INVALID
- NO DATA
- STALE
- QUARANTINED, where applicable.

Map these concepts to the existing domain model and API rather than automatically changing existing enums.

Do not represent an offline device as an electrically disconnected load.

Do not represent missing readings as zero consumption.

Do not present synthetic data as actual electricity usage.

Do not display old readings as fresh measurements.

## D5. Owner and Tenant Security

Preserve:

- Current verified authentication.
- Immutable registration intent.
- Existing role restrictions.
- Existing invitation workflow.
- Explicit Owner approval.
- Current tenancy authorization.
- Scope revocation.
- Protected route cleanup.
- Late-response invalidation.
- Sign-out data clearing.

Test that revoked Tenants cannot continue accessing protected live readings, reports, wallet data or AI insights.

Ensure Owner access remains restricted to authorized properties, units and monitoring points.

## D6. User Experience

Ensure appropriate handling of:

- Loading.
- Empty state.
- First device connection.
- Device offline.
- Backend unavailable.
- Network recovery.
- Missing measurements.
- Stale measurements.
- Permission denied.
- Revoked tenancy.
- Insufficient historical data.

Maintain responsive Web and Android-compatible interfaces.

Do not add misleading success indicators or unavailable feature claims.

## D7. Performance Evidence

Measure relevant local integration characteristics where feasible:

- Device-to-backend processing latency.
- Backend-to-dashboard visibility delay.
- Projection recovery time.
- Replay processing behavior.
- Request failure rates.

Record the actual test conditions and limitations.

Do not claim cloud-scale performance from local emulator measurements.

---

# Phase E — Prepaid System and Simulated Power Control

## E1. Review Approved Financial Specifications

Review:

- Stage 4 Wallet.
- Stage 4 Financial Ledger.
- Stage 5A Pricing Preview.
- Proposed Stage 5B Billing.
- Wallet and Auto Transfer Specification.
- Billing Specification.
- Power Control Specification.
- Relevant decision registers.

Preserve approved existing behavior.

## E2. Stage 5B Approval Boundary

The proposed Stage 5B specification contains unresolved decisions P01–P11.

These include:

- Billing evidence eligibility.
- Arithmetic and rounding.
- Pricing effective dates.
- Outstanding allocation.
- Refund handling.
- Debt lifecycle.
- Credit reference cycle.
- Cross-period settlement.
- Billing invocation and operator capability.
- Ledger account mapping.
- Processing limits.

Do not implement these proposals as approved financial behavior merely because the documents contain complete implementation details.

Identify which decisions remain unapproved.

Maintain a concise decision register describing:

- Decision ID.
- Existing proposal.
- Alternative options where relevant.
- Recommended option.
- Affected functionality.
- Risk.
- Required approval.

Continue independent approved software development while awaiting financial decisions.

## E3. Authorized Financial Development

You may continue:

- Verification of existing Stage 4 Wallet behavior.
- Existing emulator-only simulated funding.
- Existing approved top-up workflows.
- Existing ledger and idempotency behavior.
- Stage 5A non-posting cost previews.
- Read-only credit and transaction history.
- Approved Owner/Tenant financial interfaces.
- Isolated synthetic demonstration scenarios.
- Non-posting previews of proposed billing behavior.
- Financial test infrastructure.

Do not introduce actual Stage 5B financial posting without the relevant approved specification.

Isolated synthetic demonstrations must not alter existing wallet or financial records outside their approved test boundary.

## E4. Financial Integrity

Preserve:

- Server-authoritative integer-sen balances.
- Decimal calculations where required.
- Immutable financial evidence.
- Balanced ledger entries.
- Atomic transactions.
- Transaction-safe idempotency.
- Existing authorization controls.
- Existing financial audit history.
- Approved pricing effective dates.
- Approved wallet ownership and funding relationships.

Never use binary floating-point arithmetic for authoritative money calculations.

Never allow Flutter, RTDB or firmware to directly edit authoritative balances.

Never mint credit without the approved emulator verification boundary.

## E5. Pricing and Credit Estimation

Preserve Stage 5A non-posting pricing behavior.

Support approved electricity cost estimates.

Clearly distinguish:

- Observed electricity usage.
- Estimated electricity cost.
- Actual financial posting.
- Simulated credit consumption.
- Official utility bill.

Do not invent TNB tariff constants, official bill calculations or tax exemptions.

Where official TNB support is not verified and approved, maintain the approved Custom Pricing implementation and document the limitation.

Research and prepare official tariff references and test vectors where useful, but do not silently activate unapproved billing rules.

## E6. Prepaid Demonstration

The intended FYP functionality includes:

- Simulated tenant top-up.
- Prepaid balance monitoring.
- Electricity cost estimation.
- Low-credit notifications at 30% and 10%.
- Zero-credit handling.
- Credit and usage history.
- Owner and Tenant role enforcement.
- Manual Owner stop workflow.
- Safe restoration workflow.

Where the approved financial policy is insufficient, demonstrate the user experience through an explicitly isolated synthetic credit scenario.

Do not represent synthetic balance transitions as actual Stage 5B financial implementation.

## E7. Low-Credit Alerts

Use the approved reference-cycle and percentage semantics where defined.

Do not invent the denominator for 30% and 10% credit thresholds.

Preserve applicable rules for:

- Threshold crossing.
- Once-per-cycle behavior.
- Most-severe crossing behavior.
- Refill and re-arm.
- Zero-reference handling.
- Auto Transfer interaction.

If these semantics remain undecided, implement reusable notification presentation and test adapters without committing to an unauthorized financial rule.

## E8. Billing Eligibility

Maintain strict separation between:

- Experimental telemetry.
- Synthetic demonstration usage.
- Billable verified usage.
- Wallet financial posting.

**Do not allow PZEM pilot telemetry to deduct actual credit.**

Do not convert partial, unallocated, quarantined or unverified telemetry into financially eligible evidence without separate approval and validation.

## E9. Simulated Power-Control State Machine

Develop and test a software-only actuator state machine.

Preserve the existing approved power-control requirements.

Distinguish:

- Desired supply state.
- Pending command state.
- Simulated actuator confirmation.
- Physically confirmed supply state.
- Unknown state.
- Device offline state.
- Safety-locked state.

Do not equate a successful command request with actual physical supply confirmation.

Implement applicable approved behavior for:

- Simulated zero-credit cut-off.
- Simulated Owner manual stop.
- Simulated restoration.
- Duplicate commands.
- Expired commands.
- Device offline.
- Reconnection.
- Command acknowledgement.
- Failed commands.
- Safety locks.

Preserve:

- Owner Stop survives top-up.
- Restore cannot bypass zero credit.
- Restore cannot bypass a safety lock.
- Offline does not mean off.
- Expired commands cannot be executed.
- AI cannot initiate power-control commands.
- Prepaid-disabled monitoring points cannot incur prepaid deduction or automatic credit-zero cutoff.
- Eligible Auto Transfer precedes automatic credit-zero cutoff where that behavior is approved.

Do not implement unresolved Auto Transfer policy as approved.

Use a simulated actuator with no physical output.

## E10. Physical Control Boundary

Do not energize, disconnect or reconnect actual mains electricity through a relay or contactor.

Do not produce a physical control implementation that can become active by ordinary application startup or test execution.

Actual physical switching requires an independently approved safety design, appropriate qualified supervision and separate physical validation.

Document hardware validation requirements without performing them.

---

# Phase F — AI Prediction, Abnormal Usage, Energy Insights and Notifications

## F1. AI Objective

Develop a practical, explainable and reproducible AI-assisted electricity analysis module suitable for the FYP.

The AI module should address:

- Future electricity usage prediction.
- Estimated future electricity cost.
- Abnormal electricity usage detection.
- Personalized usage insights.
- Practical energy-saving suggestions.

Do not describe existing deterministic rules as trained machine learning.

## F2. Dataset Audit

Inspect available authorized electricity history.

Record:

- Dataset source.
- Data provenance.
- Measurement interval.
- Date range.
- Number of observations.
- Number of monitoring points.
- Missing data.
- Invalid readings.
- Gaps and resets.
- Synthetic or measured classification.
- Applicable privacy and consent limitations.

Do not invent measured historical data.

Do not access unauthorized tenant data.

Do not combine unrelated monitoring points or households without an appropriate data model and justification.

Synthetic datasets may be used for software development and controlled evaluation, but must remain clearly labelled.

## F3. Data Preparation

Implement reproducible preprocessing where appropriate:

- Timestamp normalization.
- Chronological ordering.
- Duplicate handling.
- Invalid measurement exclusion.
- Missing-data treatment.
- Aggregation.
- Feature generation.
- Data-quality flags.
- Temporal dataset splitting.

Preserve original source evidence.

Do not silently convert missing data to zero.

Prevent future-data leakage.

Use chronological or walk-forward evaluation rather than inappropriate random splitting of time-series observations.

## F4. Forecasting

Evaluate suitable forecasting approaches according to:

- Available data volume.
- Sampling frequency.
- Forecasting horizon.
- Error metrics.
- Computational requirements.
- Interpretability.
- Implementation complexity.
- FYP demonstration feasibility.

Candidate baselines may include:

- Last-observation forecast.
- Historical mean.
- Moving average.
- Seasonal naive forecast where supported.

Candidate machine learning approaches may include:

- Linear Regression.
- Random Forest.
- Gradient Boosting.
- Other justified lightweight models.
- LSTM or another sequence model only where sufficient data and evaluation justify the complexity.

These are candidate methods, not mandatory model selections.

Evaluate a reproducible baseline before choosing a more complex model.

Support practical forecasting horizons such as next-day usage and projected monthly consumption where justified by available data.

The previous seven days may be used as an initial historical input window where suitable, but do not assume seven days of data is sufficient to train every proposed model.

## F5. Forecasting Evaluation

Use appropriate metrics, including where meaningful:

- MAE.
- RMSE.
- MAPE, only where zero or near-zero targets are handled appropriately.
- Other justified time-series metrics.

Record:

- Training data.
- Validation data.
- Test data.
- Random seeds.
- Feature definitions.
- Model version.
- Model configuration.
- Baseline results.
- Candidate model results.
- Limitations.

Do not claim that machine learning outperforms a baseline if the measured results do not support that claim.

Do not claim real-world predictive accuracy from synthetic-only datasets.

Handle insufficient historical data explicitly.

Return an unavailable or insufficient-data state rather than inventing a forecast.

## F6. Abnormal Usage Detection

Preserve the existing PR #17 rule-based alert implementation.

Historical rules include:

- High power.
- Sudden increase.
- Sustained high usage.
- Stale or missing reporting.

Extend the existing functionality with a validated statistical or machine-learning anomaly detection approach where appropriate.

Candidate approaches may include:

- Rolling statistical thresholds.
- Z-score or robust statistical deviations.
- Isolation Forest.
- Other justified anomaly detection methods.

Distinguish:

- RULE-BASED ALERT
- STATISTICAL ANOMALY
- ML-BASED ANOMALY
- DEVICE OR DATA-QUALITY FAULT

Do not conflate an offline device with abnormal electricity consumption.

Do not treat every high-power event as evidence of a fault, theft or dangerous condition.

Do not claim exact appliance identification from aggregate PZEM measurements.

## F7. Anomaly Evaluation

Where labelled data permits, evaluate:

- True positives.
- False positives.
- True negatives.
- False negatives.
- Precision.
- Recall.
- F1 score.
- Detection latency.

If no reliable real-world labels are available, use documented synthetic scenarios for controlled evaluation.

Clearly identify synthetic detection evidence.

Do not claim real-world sensitivity or specificity without suitable data.

Preserve uncertainty and avoid presenting anomaly scores as guaranteed conclusions.

## F8. Energy-Saving Insights

Generate practical insights grounded in available electricity data, such as:

- Peak consumption periods.
- Unusual sustained consumption.
- Increasing daily usage.
- Potential high-cost usage periods.
- Historical usage comparisons.
- Estimated future credit depletion where approved data supports it.
- Practical recommendations to review unnecessary consumption.

Do not identify specific appliances without sufficient evidence.

Do not provide unsafe electrical advice.

Do not guarantee energy savings.

## F9. AI Integration

Implement a complete software path:

Authorized Electricity History → Data Preparation → Model or Analysis Service → Backend API → Flutter Owner/Tenant Interface

Provide:

- Prediction results.
- Relevant units and periods.
- Data provenance.
- Insufficient-data states.
- Model or method identification.
- Appropriate explanations.
- Anomaly history.
- Energy-saving insights.
- Clear limitations.

Preserve current property, monitoring-point and tenancy authorization.

Do not build an isolated notebook and claim the application AI integration is complete.

Do not require unnecessary external paid AI services for the core FYP demonstration.

AI outputs must remain advisory.

AI must never:

- Initiate wallet transactions.
- Change pricing.
- Deduct credit.
- Change tenant permissions.
- Issue power-control commands.
- Override safety locks.

## F10. Notification Workflows

Implement local and testable notification workflows for:

- High electricity usage.
- Abnormal usage.
- Sustained unusual usage.
- Device offline.
- Device recovery where appropriate.
- Low prepaid credit.
- Simulated electricity cut-off.
- Successful simulated top-up.

Preserve approved notification access scope.

Implement notification history and read/unread state where required and supported by the approved product specification.

Consider:

- Duplicate suppression.
- Cooldown.
- Event identity.
- Event severity.
- Notification persistence.
- Authorization changes.
- Delivery failure.
- Retry.
- Recovery.

Do not perform external side effects inside retried Firestore transaction callbacks.

Use committed durable notification intent or an appropriate existing architecture.

## F11. Firebase Cloud Messaging

Prepare FCM integration where appropriate.

Use mock delivery, test adapters or locally verifiable notification behavior.

Do not send unapproved real push notifications.

Do not use real deployment credentials.

Do not claim that Firebase Emulator validation proves actual external FCM delivery.

Distinguish:

- Notification event generated.
- Notification persisted.
- Notification presented in the application.
- External delivery simulated.
- Actual FCM delivery pending validation.

---

# Phase R — Reports and Remaining FYP Feature Coverage

## R1. Existing Reports

Review and preserve PR #17 reports.

Existing report functionality includes:

- Today.
- Seven-day usage.
- Monthly usage.
- Scoped historical data.
- Observed-cost preview.
- Data-quality and partial-coverage distinctions.

Do not replace working report modules unnecessarily.

## R2. Report Improvements

Review the approved requirements for:

- Daily reports.
- Weekly reports.
- Monthly reports.
- Electricity usage charts.
- Estimated cost summaries.
- Credit history.
- Top-up history.
- Abnormal usage history.
- Notification history.
- PDF export.
- Excel export.

Implement missing report or export functionality only where requirements and data semantics are sufficiently defined.

Where an academic deliverable is not yet an approved product requirement, record the discrepancy and prepare a proposal or isolated demonstration where appropriate.

## R3. Reporting Integrity

Ensure that reports:

- Preserve data provenance.
- Respect current authorization.
- Identify partial coverage.
- Identify missing observations.
- Distinguish estimated cost from actual financial charges.
- Avoid unsupported whole-property totals.
- Avoid double-counting overlapping monitoring points.
- Preserve pricing revision information where relevant.
- Do not fabricate missing data.

Do not include device credentials or unnecessary personal information in exports.

## R4. Self-Use and Rental Modes

Verify both approved usage contexts:

- Owner self-use electricity monitoring.
- Rental property Owner/Tenant monitoring.

Preserve monitoring-only behavior for prepaid-disabled points.

Do not apply prepaid financial logic to self-use or otherwise ineligible monitoring points.

---

# Phase G — Comprehensive Testing and FYP Evidence

## G1. Backend Testing

Execute applicable:

- Unit tests.
- Service tests.
- API tests.
- Authentication tests.
- Authorization tests.
- Wallet tests.
- Ledger invariant tests.
- Device Binding tests.
- Concurrency tests.
- Fault-injection tests.
- Telemetry validation tests.
- Replay tests.
- Projection recovery tests.
- Environment isolation tests.
- AI API tests.
- Notification tests.
- Report tests.

## G2. Firebase Emulator Testing

Execute genuine integration tests against the relevant emulators.

Verify:

- Auth behavior.
- Firestore transaction behavior.
- RTDB projection behavior.
- Current-tenancy authorization.
- Financial consistency.
- Device authorization.
- Replay protection.
- Environment isolation.
- Failure and recovery behavior.

Do not substitute mocked Firebase adapters and claim equivalent real-emulator evidence.

If historical tests depend on hardcoded ports, investigate and implement a compatible configuration correction where justified.

Preserve original test assertions.

## G3. Flutter Testing

Execute applicable:

- Flutter static analysis.
- Dart formatting checks.
- Widget tests.
- Integration tests.
- Authentication workflow tests.
- Owner/Tenant role tests.
- Responsive layout tests.
- Monitoring tests.
- Revocation and sign-out tests.
- Error and empty-state tests.
- Report and notification tests.
- AI presentation tests.

Build:

- Flutter Web.
- Android debug APK.

Use the genuine Flutter SDK.

Do not fabricate SDK-generated files or build artifacts.

If an Android SDK, browser environment or platform dependency is unavailable, record the build or runtime validation as blocked rather than passed.

## G4. Firmware Testing

Execute applicable:

- Host-side firmware logic tests.
- Firmware compilation.
- Telemetry contract tests.
- Queue persistence tests.
- Reboot recovery tests.
- Sequence recovery tests.
- ACK processing tests.
- TLS configuration checks.
- Simulated network failure tests.

Physical hardware testing remains a separate acceptance category.

## G5. AI Evaluation

Execute the evaluation pipeline described in Phase F.

Prepare reproducible results suitable for FYP analysis.

Record unsuccessful models and limitations instead of selectively reporting only favorable results.

## G6. Performance and Reliability

Measure appropriate local characteristics such as:

- API response latency.
- Telemetry ingestion behavior.
- Replay recovery.
- Projection recovery.
- Concurrency outcomes.
- Dashboard update latency.
- Resource usage.
- Notification generation latency.

Use justified workloads and document the test environment.

Avoid claims of production scalability without production-equivalent evidence.

## G7. CI Validation

Inspect and update existing GitHub Actions validation where necessary.

Ensure new relevant directories, such as firmware and AI modules, are covered by appropriate path filters and validation jobs.

Preserve:

- Read-only CI permissions where sufficient.
- Pinned action versions.
- Dependency lockfile integrity.
- Secret protection.
- Repository safeguards.
- Existing security and regression coverage.

Do not add deployment workflows that execute automatically.

Inspect individual CI jobs, skipped steps, test counts and build outputs.

Do not infer that every test passed solely from an overall workflow success conclusion.

Use exact-head CI evidence.

Historical CI success does not automatically validate a new integration commit.

## G8. Academic Testing Evidence

Prepare evidence suitable for FYP II documentation, including:

- Black Box Testing.
- White Box Testing.
- Integration Testing.
- System Testing.
- Security Testing.
- Performance Evaluation.
- AI Evaluation.
- User Acceptance Testing preparation.
- User Interface Satisfaction Evaluation preparation.

Prepare human testing scripts, questionnaires and evaluation forms where useful.

Do not fabricate participant responses, supervisor approvals, human testing results or satisfaction scores.

## G9. Test Result Classification

Classify every relevant test as:

- PASS
- FAIL
- SKIPPED
- BLOCKED
- NOT EXECUTED
- EXTERNAL CI EVIDENCE

Record:

- Exact commands.
- Commit SHA.
- Environment.
- Tool versions where relevant.
- Expected result.
- Actual result.
- Failure details.
- Remaining limitations.

Do not describe a planned or skipped test as passed.

---

# Phase H — Integrated FYP Demonstration and Release Candidate

## H1. Requirements Traceability

Create or update a requirements traceability matrix.

Map:

- FYP project objectives.
- Approved product requirements.
- Implemented modules.
- API endpoints.
- Relevant source files.
- Test cases.
- Test evidence.
- Known limitations.
- Outstanding decisions.
- Required physical validation.

Include at minimum:

| Requirement | Implementation | Test | Evidence | Status | Limitation |
|---|---|---|---|---|---|

Do not treat documentation-only specifications as implemented functionality.

## H2. Integrated Demonstration Scenarios

Execute the following scenarios where supported by approved requirements and available tools:

1. Owner registration.
2. Email verification.
3. Owner login.
4. Property creation.
5. Unit or room creation.
6. Monitoring-point creation.
7. Logical device provisioning.
8. Device binding.
9. Tenant registration.
10. Tenant joining through an invitation code.
11. Owner approval.
12. Authorized Tenant access.
13. Device credential issuance in the emulator environment.
14. Authenticated synthetic or physical telemetry ingestion.
15. Live monitoring display.
16. Historical electricity usage.
17. Electricity cost preview.
18. Simulated prepaid top-up.
19. Credit balance display.
20. Approved or isolated synthetic credit-consumption scenario.
21. Low-credit alert at 30%.
22. Low-credit alert at 10%.
23. Simulated zero-credit cut-off.
24. Simulated Owner manual stop.
25. Simulated safe restoration.
26. Usage forecasting.
27. Estimated future electricity cost where supported.
28. Abnormal usage detection.
29. Energy-saving insights.
30. Notification history.
31. Daily, weekly and monthly reports.
32. Approved report export functionality.
33. Device disconnection.
34. Offline buffering.
35. Data replay and recovery.
36. Tenant access revocation.
37. Protected data removal.
38. Owner self-use monitoring.
39. Rental property monitoring.
40. Sign-out and session recovery.

Not every scenario is automatically authorized for real financial or physical operation.

Clearly classify each scenario as:

- Actual software behavior.
- Emulator-verified behavior.
- Synthetic demonstration.
- Simulated actuator behavior.
- Unavailable or blocked.
- Physical validation pending.
- Cloud validation pending.

## H3. Reproducible Demonstration Environment

Prepare:

- Development environment setup instructions.
- Dependency installation instructions.
- Emulator startup instructions.
- Backend startup instructions.
- Synthetic demonstration data initialization.
- Disposable Owner and Tenant emulator account setup.
- Flutter Web startup instructions.
- Android debug build instructions.
- Firmware compilation instructions.
- Firmware configuration template.
- Device telemetry demonstration procedure.
- AI dataset and model preparation instructions.
- Troubleshooting instructions.
- Demonstration reset procedure.
- Clearly labelled emulator-only fallback demonstration.

Prefer a simple reproducible startup workflow or script where practical.

Do not commit secrets or real user records.

Do not add destructive reset scripts capable of targeting real Firebase projects.

## H4. Demonstration Readiness

Prepare a clear demonstration script covering:

- System introduction.
- Owner workflow.
- Tenant workflow.
- Electricity monitoring.
- Prepaid management.
- Simulated power control.
- AI forecasting.
- Abnormal usage detection.
- Reports.
- Notifications.
- Device offline recovery.
- Security and authorization demonstration.

Prepare a short FYP presentation demonstration path that focuses on the project's main objectives.

Maintain a longer technical demonstration for supervisor review.

Do not rely on prerecorded or synthetic behavior while claiming it is live physical operation.

## H5. Integrated Regression

Run the full applicable regression suite against the exact canonical integration candidate.

Individual feature-branch success is insufficient.

Verify compatibility across:

- Account management.
- Property and tenancy.
- Device management.
- Telemetry.
- Monitoring.
- Pricing.
- Wallet.
- Simulated control.
- AI.
- Notifications.
- Reports.
- Environment restrictions.

Investigate regressions caused by integration.

## H6. Final Release Candidate

Prepare one integrated FYP software release candidate.

Prepare:

- Exact release-candidate commit.
- Consolidated Draft Pull Request.
- Source changes summary.
- Historical PR dependency map.
- Test summary.
- Security review.
- Financial integrity review.
- AI evaluation report.
- Firmware compilation evidence.
- Demonstration runbook.
- Known limitations.
- Required physical validation.
- Required cloud validation.
- Outstanding user decisions.
- Recommended release and merge procedure.

Do not merge or deploy automatically.

---

# 9. FYP Technical Documentation

Prepare technical documentation suitable for the FYP report.

Include where applicable:

## 9.1 System Design

- Updated system architecture.
- Use Case Diagram.
- Use Case Descriptions.
- Class Diagram.
- Entity Relationship or appropriate Firestore data model diagram.
- Data Flow Diagram.
- Activity Diagram.
- Sequence Diagram.
- Device telemetry sequence.
- Authentication and tenancy workflow.
- Financial state and ledger design.
- Simulated power-control state machine.
- AI processing pipeline.

Diagrams must reflect actual implementation and explicitly identify proposed or unavailable components.

Do not invent implemented services.

## 9.2 Implementation Documentation

Explain:

- Backend architecture.
- Flutter architecture.
- Firebase integration.
- ESP32 firmware.
- Telemetry contract.
- Authentication.
- Authorization.
- Property and tenancy management.
- Wallet and pricing implementation.
- Prepaid simulation.
- Notification implementation.
- AI forecasting.
- Anomaly detection.
- Reports.

## 9.3 Testing and Evaluation

Prepare:

- Test cases.
- Actual test commands.
- Actual test results.
- Expected versus actual outcomes.
- AI model comparisons.
- Performance observations.
- Security testing.
- Error-handling evidence.
- Known limitations.

Separate software evidence from physical hardware evidence.

## 9.4 Academic Objectives

Map the completed system to the FYP objectives:

1. Design an IoT-based prepaid electricity monitoring system that collects real-time electrical measurements.
2. Develop an application for Owners to manage properties and Tenants, and for Tenants to monitor usage, credit, history, notifications and reports.
3. Implement approved or clearly isolated simulated prepaid credit behavior, low-credit alerts, zero-credit control logic, AI usage prediction, abnormal usage detection and energy-saving insights.
4. Evaluate system performance, correctness, reliability, security and intelligent analysis.

Where physical cut-off or financially eligible automatic deduction remains unverified or unauthorized, report the academic objective as partially achieved or pending relevant validation rather than silently redefining it as complete.

## 9.5 Human Oversight and AI Assistance

Maintain an accurate AI-assistance record covering:

- AI-assisted tasks.
- Major generated implementations.
- Human decisions.
- Human-reviewed changes.
- Testing performed.
- Known limitations.

Prepare explanations that allow me to understand and defend the implementation during the FYP presentation.

Follow applicable university requirements for responsible AI use and disclosure.

Do not fabricate academic authorship, supervisor approval or personal development activities.

---

# 10. Development Workflow

For each meaningful work package:

1. Inspect existing source and applicable requirements.
2. Identify the actual missing functionality or defect.
3. Identify relevant dependencies.
4. Choose a suitable isolated development branch or worktree.
5. Establish the applicable acceptance criteria.
6. Implement the smallest maintainable solution.
7. Add appropriate tests.
8. Execute relevant tests.
9. Investigate and fix failures within approved scope.
10. Execute regression checks.
11. Review security and financial implications.
12. Review the final diff.
13. Scan staged content for secrets and inappropriate artifacts.
14. Document implementation and evidence.
15. Commit verified changes.
16. Push to an authorized newly created development branch.
17. Create or update an appropriate Draft PR created under this authorization.
18. Integrate verified work into the canonical development branch.
19. Update the execution checkpoint.
20. Continue the next executable task.

Avoid large unreviewable commits.

Do not modify historical PR branches without separate authorization.

Where practical, perform an independent review of security-sensitive, financial and integration-critical changes.

Do not claim independent review if it was not performed.

---

# 11. Recommended Execution Order

Use the following dependency-aware sequence:

## Priority 0 — Foundation and Integration

1. Phase 0: Repository Preflight.
2. Canonical Integration Baseline.
3. Phase A: Concurrency Stabilization.
4. Phase B: Device Telemetry Integration.
5. Phase D0: End-to-End Synthetic Telemetry Vertical Slice.

## Priority 1 — Core Product Completion

6. Phase C: ESP32 Firmware.
7. Phase D: Full Backend, Firebase and Flutter Integration.
8. Phase E: Approved Prepaid Development and Simulated Control.
9. Phase F: AI, Energy Insights and Notifications.
10. Phase R: Reports and Remaining FYP Feature Coverage.

## Priority 2 — Final Verification

11. Phase G: Comprehensive Testing.
12. Phase H: Integrated Demonstration and Release Candidate.
13. Final Technical Documentation.

Testing and documentation should occur throughout development, not only at the final phase.

This order is a recommended dependency strategy, not a requirement to keep unrelated tasks idle.

If a prerequisite is blocked, continue safe independent work.

Do not delay a runnable end-to-end telemetry path unnecessarily while waiting for physical hardware or unresolved billing policy.

---

# 12. Progress Reporting and Execution Continuity

## 12.1 Durable Repository Records

Maintain durable development records in a suitable repository documentation location.

Prefer reusing existing documents.

If no equivalent structure exists, create:

`docs/fyp-continuation/`

Suggested files:

- `CURRENT_STATE.md`
- `EXECUTION_PLAN.md`
- `PROGRESS_LOG.md`
- `BLOCKERS.md`
- `DECISIONS_REQUIRED.md`
- `REQUIREMENTS_TRACEABILITY.md`
- `TEST_EVIDENCE.md`
- `DEMO_RUNBOOK.md`
- `AI_ASSISTANCE_LOG.md`

These filenames are organizational suggestions.

Avoid unnecessary documentation duplication.

Do not rely only on conversation memory.

## 12.2 Development Status Report

Maintain:

| Field | Required Information |
|---|---|
| Phase | Current development phase |
| Task | Specific work package |
| Status | Current verified classification |
| Branch | Exact development branch |
| Commit | Exact commit SHA |
| Changes | Implemented features and fixes |
| Tests | Commands and actual results |
| Evidence | Relevant artifact, report or CI link |
| Risks | Outstanding issues |
| Blockers | External dependency or approval |
| PR | Draft PR number or link |
| Next | Next executable task |

## 12.3 Completion Status Definitions

### VERIFIED COMPLETE

Implementation exists and applicable required tests have been executed successfully within the stated validation scope.

### IMPLEMENTED BUT UNVERIFIED

Implementation exists but required validation has not been completed.

### PARTIALLY IMPLEMENTED

Some required functionality exists, but the requirement is incomplete.

### BLOCKED

A specific external dependency, unavailable tool, unresolved decision or approval prevents completion.

### NOT IMPLEMENTED

The required implementation does not exist.

Do not confuse implementation completion with deployment readiness.

## 12.4 Session Recovery

Execution sessions, tool access and context capacity may be limited.

Before an execution session ends, preserve:

- Exact canonical integration branch.
- Exact latest commit SHA.
- Completed tasks.
- Partially implemented tasks.
- Blocked tasks.
- Current test results.
- Remaining dependencies.
- Outstanding user decisions.
- Next executable development task.
- Commands needed to resume development.

Commit completed and verified changes where authorized.

Clearly preserve any uncommitted incomplete work without overwriting other work.

On the next execution session:

1. Read the latest execution checkpoint.
2. Verify actual Git state.
3. Verify whether newer changes exist.
4. Resume from the next appropriate executable task.
5. Do not unnecessarily repeat completed work.

If an execution limit prevents further progress, report the exact continuation state.

Do not promise background execution that the available environment cannot perform.

## 12.5 User Communication

Do not repeatedly ask for permission for operations already authorized.

Group non-urgent approval requests into a concise decision register.

For each required decision, provide:

- Decision identifier.
- Affected feature.
- Reason approval is necessary.
- Recommended option.
- Alternatives where relevant.
- Consequences.
- Whether independent work can continue.

Report meaningful implementation progress and real blockers.

Do not use generic progress statements as a substitute for actual development evidence.

---

# 13. Explicit Approval Gates

Routine software development is approved.

Separate approval is required before:

1. Merging into `main`.
2. Enabling auto-merge.
3. Modifying or closing historical Pull Requests outside the current authorization.
4. Changing repository visibility.
5. Deploying to real Firebase Staging or Production.
6. Deploying Cloud Run.
7. Deploying Firebase Hosting.
8. Performing real Firebase database migrations.
9. Performing destructive operations against real systems.
10. Modifying real Firebase users or financial records.
11. Changing approved wallet or billing policy.
12. Approving or activating unresolved Stage 5B financial decisions.
13. Enabling real electricity-usage credit deductions.
14. Activating real payment processing.
15. Sending unapproved live notifications.
16. Uploading firmware to physical hardware.
17. Activating or testing mains-power cut-off on physical hardware.
18. Performing hardware wiring or electrical installation.
19. Changing live security permissions or IAM policies.
20. Changing repository protection or account-level security settings.
21. Using real tenant data for AI training without appropriate authorization.
22. Performing irreversible operations outside an isolated development environment.
23. Introducing external services that require payment, subscription or unauthorized data transfer.

When an approval gate is reached:

- Stop only the affected operation.
- Record the required decision.
- Preserve the current implementation.
- Continue unrelated authorized development where possible.

Do not let approval gates unnecessarily stop the entire project.

---

# 14. Security and Engineering Non-Negotiables

Throughout all phases, preserve:

## Repository Security

- Private repository visibility.
- Secret-free commits.
- Controlled branch publication.
- No force-push.
- No unauthorized deployment.

## Authentication and Privacy

- Current verified identity.
- Approved registration intent.
- Correct Owner/Tenant role enforcement.
- Current tenancy checks.
- Resource-level authorization.
- Revocation behavior.
- Minimal necessary personal information.

## Financial Integrity

- Server-authoritative ledger.
- Integer-sen authoritative balances.
- Decimal calculation.
- Atomic posting.
- Balanced journal entries.
- Immutable evidence.
- Idempotency.
- No unauthorized credit creation.
- No financially eligible pilot telemetry.

## Telemetry Integrity

- Authenticated device ingestion.
- Binding and epoch integrity.
- Trusted timestamps.
- Measurement-quality classification.
- Duplicate protection.
- Recovery.
- Provenance preservation.
- No fabricated zero consumption.

## Hardware Safety

- No physical mains control.
- Simulated actuator only.
- No automatic firmware upload.
- No unverified physical configuration.
- No bypass of safety locks.

## AI Safety and Integrity

- Authorized datasets.
- Reproducible evaluation.
- Explicit uncertainty.
- No fabricated measurements.
- No unsupported appliance identification.
- Advisory-only outputs.
- No AI-initiated financial or power-control actions.

## Evidence Integrity

- Actual executed tests.
- Exact commit references.
- Explicit skipped and blocked cases.
- No fabricated screenshots.
- No fabricated CI.
- No fabricated participant results.
- No false completion claims.

---

# 15. Definition of Done

The target is a complete and demonstrable integrated EaZy software system with:

- Verified repository integration baseline.
- Integrated FastAPI backend.
- Firebase Emulator validation.
- Existing Owner/Tenant application functionality.
- Secure account registration and authentication.
- Property and tenancy management.
- Device provisioning and binding.
- ESP32 firmware ready for physical validation.
- HTTPS telemetry integration.
- Reliable offline-buffering implementation.
- Authorized Flutter live monitoring.
- Historical electricity usage.
- Approved electricity cost preview.
- Approved prepaid management logic.
- Clearly isolated synthetic prepaid demonstrations where needed.
- Tested simulated power-control workflow.
- Rule-based abnormal usage alerts.
- Evaluated AI-assisted forecasting.
- Evaluated anomaly analysis.
- Energy-saving insights.
- Notification workflows.
- Reports and approved exports.
- Reproducible test suites.
- Web build.
- Android debug build where the environment permits.
- Firmware build.
- Updated technical documentation.
- Requirements traceability matrix.
- Demonstration runbook.
- Consolidated Draft Pull Request.
- Explicit outstanding decisions and limitations.

Use separate readiness classifications:

### SOFTWARE IMPLEMENTED

Required software exists within the stated approved scope.

### SOFTWARE VERIFIED

Applicable software tests have been executed successfully.

### EMULATOR VERIFIED

Relevant genuine emulator integration tests have passed.

### FIRMWARE COMPILED

Firmware compilation succeeded for the intended target.

### DEMONSTRATION READY — EMULATOR

The integrated emulator-only demonstration can be reproduced, with simulated features clearly identified.

### HARDWARE VALIDATION PENDING

Physical device testing, calibration or actual device-to-application acceptance is incomplete.

### CLOUD DEPLOYMENT PENDING

Real cloud deployment and verification have not been authorized or completed.

### FINANCIAL POLICY APPROVAL PENDING

Required business rules remain unapproved.

### HUMAN EVALUATION PENDING

Required actual user testing or supervisor evaluation remains incomplete.

### FULLY VERIFIED

Use this classification only when all applicable required software, integration, financial, physical, deployment and human acceptance criteria for the claimed scope have genuinely been satisfied.

Do not claim the entire system is fully verified merely because software tests pass.

---

# 16. Final Delivery Report

At the end of the current execution session or integrated development milestone, provide a report containing:

## A. Executive Summary

Summarize actual development progress and current demonstration readiness.

## B. Repository State

- Canonical integration branch.
- Latest commit SHA.
- Development branches.
- Draft Pull Requests.
- Historical PR dependencies.

## C. Implementation Status

For every major module, classify:

- Verified complete.
- Implemented but unverified.
- Partially implemented.
- Blocked.
- Not implemented.

## D. Actual Test Results

Include:

- Backend.
- Firebase Emulator.
- Flutter.
- Web build.
- Android build.
- Firmware build.
- Concurrency.
- Security.
- Financial integrity.
- AI evaluation.
- System integration.

## E. Risks and Blockers

Identify:

- Reproduced defects.
- Unresolved concurrency risks.
- Financial policy decisions.
- Missing dependencies.
- Hardware validation requirements.
- Cloud validation requirements.
- Human evaluation requirements.

## F. User Actions Required

List only actions that genuinely require me, such as:

- Approving financial decisions.
- Providing missing firmware source.
- Confirming hardware configuration.
- Providing authorized access.
- Performing supervised hardware tests.
- Approving deployment.
- Reviewing the final Draft Pull Request.

## G. Next Executable Task

State the exact next task and continuation instructions.

Do not provide an invented overall completion percentage.

If a completion metric is useful, calculate it from an explicit requirement inventory and explain the measurement basis.

---

# 17. Final Execution Instruction

You are authorized to proceed with all safe, reversible software development activities defined in this instruction.

Begin with actual repository verification and the existing assessment.

Establish the canonical integration baseline.

Proceed with concurrency stabilization, telemetry integration and the remaining development phases according to actual dependencies.

**Do not stop after the concurrency test.**

**Do not stop after creating the first Draft Pull Request.**

**Do not stop merely because one independent feature has been implemented.**

**Do not leave completed functionality unnecessarily fragmented across incompatible branches.**

Continue implementing, integrating, testing and documenting the remaining authorized software.

If one phase is blocked by physical hardware, real cloud access, financial policy approval, unavailable tools or another external dependency, isolate the affected task and continue independent work.

If GitHub access is blocked, report the exact access requirement and do not attempt unauthorized workarounds.

If available execution resources prevent completion of all phases in the current session, preserve verified work, update the repository execution checkpoint and provide the exact continuation state.

Do not weaken security, financial integrity, test assertions, data provenance or hardware safety to achieve passing results.

Do not invent business policies.

Do not fabricate completion.

Do not rebuild the existing project.

The primary goal is not to maximize the number of commits, Pull Requests, new features or passing tests in isolation.

The primary goal is to deliver the maximum verified development progress towards one coherent, secure, reproducible and demonstration-ready EaZy Final Year Project.

**AUTONOMOUS DEVELOPMENT.**

**CONTINUOUS INTEGRATION.**

**VERIFIED IMPLEMENTATION.**

**CONTROLLED RELEASE.**

Begin execution now.