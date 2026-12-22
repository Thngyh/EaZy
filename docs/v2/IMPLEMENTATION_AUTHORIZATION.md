# EaZy V2.0 — START IMPLEMENTATION NOW

I have reviewed your read-only implementation plan.

**I authorize you to begin the local implementation of EaZy V2.0 immediately.**

Do not return another implementation proposal or repeat the planning process. Start making actual code changes.

I am working under a tight FYP deadline. Prioritize completing a functional, integrated and demonstrable system while preserving security, financial correctness and existing working functionality.

## 1. Implementation Authorization

You are authorized to:

- Create a new isolated Git worktree and implementation branch.
- Modify Flutter, FastAPI/backend, relevant Firebase Emulator configurations, tests and local documentation.
- Refactor existing code according to the latest Master Implementation Specification.
- Add necessary tests and execute local test suites.
- Run local builds and validation tools.
- Create local Git commits when appropriate.
- Implement the approved V2 requirements in dependency order.
- Continue automatically between development phases without requesting approval after every phase.

This authorization does NOT include:

- Pushing or merging Git branches or modifying existing remote PRs.
- Production or staging deployment.
- Live Firebase data migration.
- Real payment processing.
- Relaxing authentication, authorization or database security rules.
- Uploading firmware to physical hardware.
- Activating physical relays or switching mains electricity.

These operations require separate authorization.

## 2. Source of Truth

Follow:

**EaZy_V2_Master_Implementation_Specification.md — 13 December 2026**

This document has the highest product-requirement priority.

When previous EaZy documentation, historical implementation decisions or existing UI structures conflict with the Master Specification, follow the latest approved Master Specification.

Do not reintroduce superseded features.

Preserve all nonconflicting security, financial, telemetry and data-integrity requirements.

## 3. Starting Point

Use the verified PR #20 candidate as the implementation baseline:

Repository: `Thngyh/EaZy`

Existing branch:
`fix/flutter-uiux-consistency`

Verified reference:
`ef62585bfbb4d84764c513372b72e8bbcdf121ad`

Previously identified local workspace:
`/workspace/EaZy-uiux-consistency`

Before editing, perform a brief safety check of the current HEAD and worktree.

If unchanged, proceed immediately.

If the workspace has changed, preserve all existing work and select a safe isolated implementation worktree.

Suggested new branch:

`feat/eazy-v2-implementation`

Do not overwrite PR #18, #19, #20, the original CORS patch or unrelated uncommitted work.

Do not rebuild the project from scratch.

## 4. Implementation Strategy

Use the approved targeted-refactoring approach.

**Prioritize the end-to-end FYP demonstration workflow, not unnecessary architectural expansion.**

The critical workflow is:

Owner registration
→ Create Property
→ Configure Pricing
→ Connect or assign monitoring device
→ Receive eligible electricity readings
→ Calculate electricity usage and cost
→ Update isolated Demo Home Wallet
→ Generate relevant alerts
→ Apply approved simulated prepaid control
→ Display results through Flutter.

Tenant workflow:

Tenant registration
→ Join Code
→ Owner Approval
→ Property Access
→ View Electricity Usage
→ View Shared Home Wallet when Prepaid
→ Use Personal Wallet
→ Manually Transfer Credit
→ View History and Notifications.

Preserve the approved separation between measured telemetry, demo financial operations, simulated control and physically confirmed state.

## 5. Phase 1 — Property and Tenancy Foundation

Start with the backend domain model and authorization.

Implement:

1. Property as the only user-facing management unit.
2. Property Name and optional Address.
3. Property Usage: Self-use or Rental.
4. Billing Mode: Monitoring Only or Prepaid.
5. Self-use always uses Monitoring Only.
6. Rental supports Monitoring Only and Prepaid.
7. Exactly one system-managed effective Monitoring Point per Property.
8. Automatic internal Point creation during Property creation.
9. Retry-safe and idempotent Property creation.
10. At most one active Meter per Property.
11. At most one active Property tenancy per Tenant.
12. Multiple approved Tenants per Rental Property.
13. Direct Property-level Join Code approval without Room or Point selection.
14. Backend rejection of obsolete Room/Unit/Point creation behavior.
15. Current authorization and revocation checks.

Preserve legacy records and internal IDs where compatible.

Do not silently merge historical multiple-Point records, expand old access rights or perform unauthorized live-data migrations.

Add regression tests for uniqueness, idempotency, concurrent approvals and authorization.

## 6. Phase 2 — Pricing and Electricity Billing

Extend the existing pricing and wallet infrastructure.

Do not introduce a second billing system.

Implement approved Custom Rate functionality first.

Requirements:

- Owner-configurable RM/kWh.
- Versioned rate history.
- Malaysian calendar-month semantics.
- Server-authoritative Decimal calculations.
- Cumulative usage assessment.
- Cumulative differential charging.
- Integer-sen ledger postings.
- Atomic assessment, progress and financial evidence.
- Idempotent retries.
- Correct partial settlement and Outstanding handling.
- Monthly Electricity Bills.
- Bill Summary and Bill Details.
- Approved seven-day outstanding policy.
- No duplicate liabilities at month close.
- No unsupported charges from missing or invalid telemetry.

Use:

`new_assessment = current_cumulative_assessment - previously_assessed_amount`

Do not calculate new charges from the amount already collected.

Do not repeatedly round each tiny measurement interval independently.

A read-only pricing preview must never create charges or mutate wallet balances.

### Important Implementation Boundary

The existing Custom Rate future-month restriction must not be silently bypassed.

Implement the approved rate functionality now.

Where a newly created Property cannot legally or correctly begin charging within the current month under the existing approved rules, isolate that specific case and document the necessary policy decision.

Continue implementing the remaining supported billing functionality.

Do not backdate tariff evidence or modify measured timestamps.

### TNB Rate

Preserve the approved TNB Rate architecture and required components.

Verify official tariff values, effective dates, exemptions, EEI, AFA, KWTBB, SST and rounding rules before enabling numerical billing.

If verification is incomplete:

- Keep TNB calculation unavailable.
- Do not fabricate tariff values.
- Do not silently substitute Custom Rate.
- Continue completing Custom Rate and unrelated approved features.

## 7. Phase 3 — Wallet, Demo Payment and Prepaid Control

Preserve the existing ledger, transaction history, audit and verification architecture.

Implement:

- Tenant Personal Wallet.
- Shared Property Home Wallet.
- Owner direct Home Wallet top-up.
- Tenant manual Personal-to-Home Transfer.
- Isolated Demo Top Up and verified simulated payment.
- Owner Add/Deduct Adjustment with appropriate confirmation and security.
- Unified Transaction History with correct privacy filtering.
- Approved electricity charging and Outstanding settlement.
- Low Balance notifications at RM15, RM10 and RM5.
- RM0 exhausted-credit handling.
- Approved Owner Stop/Restore logic.
- Safe restoration eligibility.
- Consistent Home Wallet and control-policy state.

**Completely remove Auto Transfer behavior and related dependencies.**

Do not automatically deduct Personal Wallet funds.

Do not create a second fictional balance for prepaid control.

For the initial implementation, prioritize an integrated simulated supply-control pathway.

Preserve:

- Owner Stop priority.
- Safety Lock priority.
- Overdue restrictions.
- Authorization.
- Idempotency.
- Desired/pending/acknowledged/unknown distinctions.

A successful API call must not be reported as physical supply confirmation.

Do not operate physical hardware.

## 8. Phase 4 — Flutter UI/UX V2.0

Implement the latest approved minimalist consumer application design.

Keep:

- Existing EaZy branding and logo.
- Yellow-and-white Light Mode.
- Reusable Flutter components.
- Existing working functionality.
- Accessible user interactions.

Remove unnecessary technical information, redundant navigation and excessive animations.

### Owner Navigation

Exactly three primary destinations:

**Home / Properties / Account**

Owner Home must always summarize all Properties.

Property Detail must use vertical contextual function entries rather than complicated nested navigation.

Include:

- Electricity Usage.
- Tenants for Rental.
- Home Wallet for Prepaid.
- Property Settings.
- Electricity Supply when applicable.

Property Settings includes:

- Edit Property.
- Pricing.
- Meter Connection.
- Delete Property.

Remove ordinary user-facing Room, Unit, Point and independent Device Catalog management.

### Tenant Navigation

Exactly three primary destinations:

**Home / Usage / Account**

Tenant Home displays their currently authorized Property and relevant electricity information.

For Rental Prepaid, show applicable shared Home Wallet information and a contextual Add Credit shortcut.

Tenant Account includes:

- My Profile.
- My Property.
- My Wallet.
- Settings and Privacy.
- Help and Support.
- Log Out.

My Wallet must be accessible independently of an active tenancy.

Do not expose other tenants' identities, counts or private financial transactions.

### Electricity Usage

Consolidate Monitoring and Reports into one coherent experience.

Include:

- Today / Week / Month.
- Recorded kWh.
- Current power when valid.
- Estimated cost when supported.
- Usage trend.
- Usage History.
- AI Insights.
- Expandable Advanced Details.

### Account Design

Follow the approved expandable mobile-style menu structure.

Remove unsupported preferences, unnecessary settings, fake toggles and obsolete navigation entries.

### Global Requirements

- EaZy logo consistently returns to the appropriate Home.
- Notification bell opens one authorized Notification Centre.
- Clear Back navigation.
- No duplicated main functions.
- Correct loading, empty, pending, offline and error states.
- DD/MM/YYYY and HH:mm.
- RM displayed with two decimals.
- Correct Unknown spelling.
- Missing data must not become zero.
- Demo and Estimated information must remain clearly identified.
- Preserve privacy and accessibility.

## 9. Phase 5 — AI and Notifications

Reuse existing AI and anomaly-detection capabilities.

Do not develop unnecessary new AI models or chatbot features.

Integrate:

1. Usage Forecast.
2. Unusual Usage.
3. Energy Insights.

Preserve existing rule-based detection, statistical history analysis and validated forecasting pipeline.

Do not lower existing model training requirements merely to generate demo results.

Do not fabricate forecasts, anomaly conclusions or normal states.

Separate monitoring-data quality issues from abnormal electricity usage.

Complete the unified Notification Centre using existing authorized notification infrastructure.

Add relevant events for:

- Join requests.
- Approvals and rejections.
- Demo wallet operations.
- Low Balance.
- Outstanding Bills.
- Supply Stop/Restore.
- Device Offline/Recovery.
- Applicable usage anomalies.

Maintain recipient privacy, deduplication, read status and durable notification intent.

## 10. Phase 6 — Property Deletion and Final Integration

Complete approved F03 soft deletion.

Require verified dependencies before removal:

- No active Tenants.
- Meter disconnected.
- Available funds properly addressed.
- Outstanding obligations resolved.
- No conflicting pending operations.
- No unknown dependency evidence.

Preserve necessary historical data and audit records.

Do not use destructive cascading deletion.

Then complete end-to-end integration.

## 11. Testing and Quality Requirements

Run relevant tests throughout implementation, not only at the end.

Prioritize:

- Backend unit and integration tests.
- Firebase Emulator tests.
- Authorization and privacy tests.
- Concurrent financial operation tests.
- Ledger conservation.
- Property and tenancy uniqueness.
- Replayed requests and lost responses.
- Flutter widget tests.
- Flutter analysis.
- Android APK build when the environment supports it.
- Responsive UI/browser tests where available.
- Existing firmware host tests where applicable.

Preserve existing security and financial regression assertions.

Update only tests whose old product expectations have genuinely been superseded by approved V2 requirements.

Do not weaken tests merely to make them pass.

Clearly distinguish:

- PASS — Actually executed and passed.
- FAIL — Executed and failed.
- BLOCKED — Cannot run or depends on unresolved authorization/environment/policy.
- NOT RUN — Not executed.
- PARTIAL — Only part of the required behavior is validated.

Do not claim that APK compilation proves native Android functionality.

Do not claim simulated telemetry or control proves physical hardware operation.

## 12. Time and Delivery Priorities

This project is approaching its FYP deadline.

Work efficiently.

Priority order:

**P0 — Essential Working System**
- Property-only model.
- Owner/Tenant authorization.
- Monitoring integration.
- Custom Rate calculation.
- Correct Demo Wallet and manual transfers.
- Core prepaid charging and simulated control.
- Functional Owner/Tenant navigation.

**P1 — Complete User Experience**
- Electricity Usage and History.
- AI Insights.
- Notifications.
- Property Settings.
- Safe Property deletion.
- Account and Wallet UI.

**P2 — Final Polish**
- UI refinements.
- Additional supported edge cases.
- Documentation.
- Demo runbook.
- Nonessential enhancements.

These priorities do not permit bypassing P0 security, financial correctness or safety invariants.

Do not introduce unnecessary architectural frameworks, services or packages.

Reuse existing capabilities wherever possible.

## 13. Handling Blockers

Do not stop the entire implementation because one detail is unresolved.

When a specific operation requires unapproved financial policy, incompatible historical data, unavailable tariff evidence or physical hardware authorization:

1. Isolate the affected operation.
2. Preserve existing data and safety invariants.
3. Mark the operation as BLOCKED or unavailable.
4. Document the exact reason.
5. Continue implementing unrelated approved functionality.

Do not invent business policies or fabricate successful evidence.

Only request clarification if an essential decision cannot be safely isolated and prevents further approved work.

## 14. Progress and Delivery

Begin implementation immediately.

Do not respond with another long proposal.

During development, provide concise milestone updates showing:

- Completed functionality.
- Files or components changed.
- Tests executed and results.
- Current blockers.
- Next implementation priority.

Continue into the next approved phase automatically when prerequisites are satisfied.

At the end, provide:

1. Implemented V2 functionality.
2. Changed-file summary.
3. Tests executed and actual results.
4. Remaining incomplete or blocked features.
5. Financial and security validation status.
6. Flutter and Android validation status.
7. Updated FYP demonstration runbook.
8. Local branch and commit references.
9. Remaining steps required for hardware integration.

Do not mark V2 as fully completed unless the relevant acceptance criteria actually pass.

**START CODING NOW.**

You have explicit authorization for local V2 implementation, editing, testing, builds and local commits under the boundaries above.

Do not wait for another implementation approval.