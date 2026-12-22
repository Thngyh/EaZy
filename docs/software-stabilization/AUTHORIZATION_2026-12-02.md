# EaZy FYP — Software-Only Stabilization and Completion

## Mission Update

We are entering the next EaZy FYP development stage:

**SOFTWARE INTERNAL STABILIZATION, INTEGRATION AND VERIFICATION**

The physical ESP32/PZEM hardware integration will be handled in a separate future development stage.

For now, concentrate entirely on completing, stabilizing and validating the existing software system.

Repository: `Thngyh/EaZy`

Current reference:

- Draft PR #18
- Branch: `integration/fyp2-completion`
- Historical head: `17002aeffab82e2da15d7cd4b027f7d4f5b43f30`
- Previous assessment: PARTIAL

Continue under the previously approved V2.0 autonomous development authorization and its existing security, financial and release restrictions.

Do not rebuild the project from scratch.

## 1. Immediate Objective

Produce a stable, integrated and demonstrable EaZy software candidate that can be tested locally using:

- FastAPI Backend
- Firebase Emulator Suite
- Flutter Web and Android
- Synthetic telemetry client
- Existing Owner/Tenant workflows
- Approved Wallet/Pricing behavior
- Isolated simulated prepaid/control scenarios
- AI-assisted analysis
- Notifications
- Reports

All modules must use the existing application architecture.

Do not introduce a separate demonstration application to hide incomplete production integrations.

## 2. Scope Exclusions

Do not perform:

- Physical ESP32 flashing
- PZEM hardware measurements
- GPIO or wiring modifications
- Physical relay/contactor activation
- Real electricity cut-off
- Real Firebase Staging/Production deployment
- Real payment processing
- Real financial posting based on pilot telemetry
- Unapproved Stage 5B financial policy activation

The existing firmware must be preserved, but further physical integration is deferred.

## 3. Priority A — Android CI Stabilization

The failed push workflow has been investigated.

Workflow: `46690804848`

Job: `142797362654`

The failure occurred during Android NDK installation.

Observed error:

```text
NDK (Side by side) 28.2.13676358
Error on ZipFile unknown archive.
sdkmanager exited with code 1.
```

The same commit successfully built an Android APK in the PR workflow.

Required tasks:

1. Verify the complete failure evidence.
2. Confirm whether the problem is transient SDK/NDK download corruption.
3. Compare the failed push runner with the successful PR runner.
4. Perform an authorized, controlled recheck.
5. Apply only minimal CI corrections if necessary.
6. Avoid unnecessary Gradle, AGP, Kotlin or Flutter upgrades.
7. Preserve all application and security tests.
8. Record exact-head CI results.

Do not treat a successful separate run as proof that the earlier failure never occurred.

## 4. Priority B — Wallet Concurrency

Investigate the unresolved Wallet P1 risks.

Focus on:

- Read-phase Firestore Aborted exceptions.
- Rollback failure handling.
- Transaction retry exhaustion.
- Existing five-attempt retry budget.
- Concurrent Wallet operations.
- Ledger consistency.
- Idempotency.
- Correct balances.
- Duplicate financial posting prevention.

Use:

- Genuine Firebase Emulator contention tests.
- Repeated stress tests.
- Deterministic fault injection.
- Regression tests.

Preserve approved Wallet semantics.

Do not widen retry budgets or change financial business rules without authorization.

If a reproducible implementation defect can be corrected without changing approved semantics, implement a narrowly scoped fix and verify it.

If the defect cannot be conclusively resolved, retain the risk as OPEN with documented evidence.

## 5. Priority C — Device Binding

Investigate the unresolved historical Double-503 behavior.

Verify:

- Concurrent device assignments.
- Active-binding uniqueness.
- Binding lifecycle consistency.
- Firestore read conflicts.
- Commit retry exhaustion.
- Rollback failure.
- Idempotency.
- Appropriate conflict responses.
- Correct authorization.

Do not assume the Wallet fix automatically resolves Device Binding.

Implement verified corrections when they preserve the approved device-binding contract.

## 6. Priority D — Internal End-to-End Integration

Verify the complete software telemetry path:

**Synthetic Device Client → HTTPS Device Listener → FastAPI → Firestore → RTDB → Backend Read API → Flutter**

Required validation:

1. Authenticated telemetry ingestion.
2. Valid and invalid measurements.
3. Timestamp validation.
4. Duplicate and conflicting replay.
5. ACK handling.
6. Data persistence.
7. RTDB projection.
8. Recovery from projection failure.
9. Owner/Tenant scoped visibility.
10. Device offline and stale data presentation.
11. Reconnection and retry behavior.
12. Financial isolation.

All synthetic data must remain clearly identified.

Pilot telemetry must remain `billing_eligible: false`.

Do not represent synthetic data as genuine ESP32 measurements.

## 7. Priority E — Flutter Application Verification

Verify the existing application through actual local execution, not only widget tests.

Cover:

- Owner registration and login.
- Tenant registration and login.
- Property and room management.
- Device provisioning and binding.
- Tenant invitation and Owner approval.
- Electricity monitoring.
- Historical readings and reports.
- Pricing preview.
- Simulated top-up.
- Wallet history.
- Rule-based alerts.
- AI usage forecast display.
- Anomaly analysis.
- Notification history.
- Self-use and Rental modes.
- Logout and session recovery.
- Authorization revocation.
- Loading, offline, empty and error states.

Test actual local Flutter Web interaction where supported.

Perform Android emulator runtime checks where possible.

Do not claim native Android runtime verification based only on successful APK compilation.

Fix broken navigation, API integration and presentation defects while preserving the existing yellow/white EaZy design system.

## 8. Priority F — Prepaid and Simulated Power Control

Review the implemented Wallet, Pricing and fictional control scenarios.

Verify internal software consistency.

Preserve the distinction between:

- Actual Wallet balance.
- Estimated electricity cost.
- Approved financial posting.
- Synthetic demonstration balance.
- Desired supply state.
- Simulated actuator state.
- Unknown physical supply state.

Do not silently implement unapproved financial decisions P01–P11.

Continue software-only simulation and non-posting demonstrations.

Where a decision is required, record it in the decision register rather than inventing policy.

## 9. Priority G — AI and Notifications

Verify that the AI implementation is genuinely connected to the backend and Flutter application.

Check:

- Dataset provenance.
- Reproducible model evaluation.
- Forecasting versus baseline.
- Historical data requirements.
- Insufficient-data behavior.
- Statistical anomaly detection.
- Existing rule-based alerts.
- Energy-saving insights.
- Owner/Tenant data authorization.
- Notification generation.
- Notification persistence.
- Duplicate suppression.
- Read/unread behavior.
- Scoped notification access.

Preserve synthetic-data limitations and existing model evaluation evidence.

Do not claim real-world prediction accuracy without actual measured-data validation.

FCM external delivery remains outside this phase.

## 10. Priority H — Software Regression and Internal Acceptance

Run the applicable complete test suites against the final integration candidate.

Include:

- Backend unit and service tests.
- API tests.
- Real Firebase Emulator integration tests.
- Wallet concurrency tests.
- Device Binding tests.
- Telemetry replay tests.
- Security and authorization tests.
- Flutter widget and integration tests.
- Flutter Web build.
- Android debug APK build.
- Actual local Flutter runtime checks where possible.
- AI evaluation.
- Notification tests.
- Report tests.
- Local end-to-end demonstration.

Record exact test commands, environment details, commit SHA and actual results.

Distinguish:

- PASS
- FAIL
- BLOCKED
- SKIPPED
- NOT EXECUTED
- EXTERNAL CI EVIDENCE

Do not hide known failures.

## 11. Development and Git Workflow

Continue from the verified PR #18 integration candidate.

Preserve:

- `main`
- PR #9–#17
- PR #18 historical evidence
- Existing worktrees
- Static Web Preview
- Existing security and financial protections

Use a new isolated development branch where appropriate.

You may:

- Modify authorized software code.
- Add tests.
- Fix defects.
- Update documentation.
- Commit validated changes.
- Push authorized development branches.
- Create Draft PRs.

Do not:

- Force-push.
- Rewrite historical branches.
- Merge to main.
- Deploy.
- Modify real Firebase resources.
- Change approved financial policy.

Produce cohesive, reviewable improvements instead of unnecessary fragmented PRs.

## 12. Software Internal Definition of Done

The current software-only phase is considered complete when:

1. The integrated development candidate builds reproducibly.
2. All applicable Backend and Firebase Emulator tests pass.
3. Flutter Web and Android builds pass in the required validation environments.
4. The approved local demonstration workflows operate correctly.
5. Telemetry flows end-to-end using an authenticated synthetic device.
6. Wallet and Device Binding defects have been corrected where reproducible and authorized.
7. Remaining concurrency risks are explicitly classified, not hidden.
8. AI forecasts and anomaly results are reproducible and correctly labelled.
9. Notifications and reports function within their approved scope.
10. Security and financial invariants remain intact.
11. Remaining hardware, real cloud and financial-policy dependencies are documented.
12. A complete Software Internal Acceptance Report is prepared.

Do not classify the full FYP as fully verified.

Use the result:

**SOFTWARE INTERNALLY VERIFIED — HARDWARE INTEGRATION PENDING**

only if the applicable software acceptance criteria genuinely pass.

If blockers remain, use PARTIAL with exact explanations.

## 13. Required Deliverables

Provide:

### A. Updated Development Summary
Modules completed, corrected, blocked or unverified.

### B. Git and PR Summary
Exact branches, commits, changes and Draft PRs.

### C. Test Evidence
Executed commands, counts, failures and regression results.

### D. Open Risks
Wallet, Binding, financial, security, cloud and native runtime limitations.

### E. Software Demonstration Runbook
Exact steps to launch and demonstrate EaZy locally.

### F. Remaining Decisions
A concise register of decisions that genuinely require my approval.

### G. Hardware Integration Handoff
Prepare a separate checklist describing which software interfaces are ready for the future ESP32 hardware stage.

Do not begin physical hardware work.

## Final Instruction

Proceed autonomously within the approved software-only scope.

Prioritize correctness, stable integration, genuine tests and demonstration readiness over unnecessary new features.

Do not stop after resolving the Android CI issue.

Continue through the internal software tasks according to their dependencies.

If one task is blocked, continue independent authorized work.

Do not wait for hardware availability to complete software-only verification.

Preserve evidence and execution checkpoints across sessions.

Do not merge, deploy or activate real financial or physical operations without separate approval.

**Current objective: Complete and stabilize EaZy software internally before beginning physical hardware integration.**