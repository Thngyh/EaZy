# FYP II local completion — baseline audit

APPROVED REQUIREMENTS: user instruction dated 26 November 2026, Asia/Kuala_Lumpur.
Software application, existing Flutter Material 3 yellow/white system; no redesign.
Baseline: PR16 `3d4cf1c1ec9489032a1359088b42eec8ab4a0e6d`.
Detached isolated worktree `/workspace/EaZy-fyp-local`; no publication authorized.

| Feature | Baseline classification | Inspected source / smallest work |
| --- | --- | --- |
| Account registration, immutable intent, verification, worker onboarding, login/reset/profile | Complete locally; cloud acceptance Blocked | accounts, auth; preserve F01/F08/F09 and regressions |
| Property and room/unit create/edit | Complete | management API/service/Flutter PropertyWorkspace; reuse |
| Invitations, hashed code/expiry/attempt limits | Complete | create_invite/submit_join; reuse unchanged |
| Explicit Owner approval/rejection, tenancy termination/current scope | Complete | decide_join/end_tenancy/authorized; reuse unchanged |
| Logical LOCAL_TEST_ONLY provisioning, assignment/history | Complete with historical concurrency risk OPEN | existing operator CLI/service; no public provisioning |
| Accepted telemetry, counter epochs/checkpoints, RTDB recovery | Complete locally | telemetry services and original simulator; no new ingress |
| Normal/increasing/reduced/zero/stops/replay/reset/network scenarios | Complete | simulator.scenarios and simulator.run; reuse |
| Hour/day/month partial per-point aggregation | Complete | aggregation/usage APIs; never sum overlapping points |
| Live Monitoring quality/freshness/history | Complete locally | MonitoringPage, genuine acceptance still required for new candidate |
| Fixed future-month pricing and monthly observed cost | Complete, integration demonstrable | pricing model/service/UI; preserve future-month-only rule |
| TNB tariffs | Blocked | official rules/date/test vectors not reviewed; no numeric TNB claim |
| Wallet/ledger/idempotency/local simulated payments | Complete local module; live payment Future | preserve byte-for-byte; finance disabled in demo runtime |
| Alert rules/detections/history | UI Only / Future | implement small scoped deterministic module and local UI |
| Reports | Partially Complete | picker delegates to Monitoring; add actual Today/7-day/Month report using existing APIs |
| Owner/Tenant Home | Partially Complete | real property scope already shown; add useful report/alert navigation, no invented totals |
| Supply/Auto Transfer/physical switching | Future | deliberately remain disabled; offline ≠ off |
| AI/ML, FCM/external delivery | Future / excluded | no implementation or capability enabling |
| Real hardware calibration/credential ingress | Blocked | no hardware in this local task |
| Android/Windows platform acceptance of new candidate | Blocked unless genuinely executed | Linux environment; do not substitute historical CI |

IMPLEMENTATION PROPOSALS: bounded explicit rule evaluation (not a scheduler), immutable detection
records, per-revision cooldown, accepted current-binding measurements, separate missing-reporting
rule. Configured by current Owner, read/evaluation only for current authorized point users.
Identical Local/Staging route contracts; Staging operations fail closed in the service
dependency. Cloud acceptance requires separate review/approval.

Reports use existing aggregate and monthly non-posting preview APIs. A month preview stays labelled
separately from daily/weekly trends; no invented weekly bill, missing-bin zero fill or whole-property
coverage. Existing future-month pricing semantics remain unchanged. The operator demo may establish
a synthetic historical rate via the existing service with an explicitly recorded historical clock;
this is not a new API override or an authorization to backdate real pricing.
