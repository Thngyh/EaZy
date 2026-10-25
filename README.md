# EaZy FYP2

**IoT-Based Smart Prepaid Electricity Monitoring and Management System**

Stage 0 development foundation, dated 25 October 2026 (Asia/Kuala_Lumpur).
This repository contains specifications and safe configuration examples only.
No Flutter application, backend, Firebase data model deployment, AI model or
hardware implementation exists here yet. Stage 1 requires user approval.

## Repository and project identity

Target: [Thngyh/EaZy](https://github.com/Thngyh/EaZy), PRIVATE, stable branch `main`.
A local remote URL does not establish remote existence or privacy; see the
[verification record](docs/STAGE_0_VERIFICATION.md) for observed status.
Future development should use `feat/stage-1-foundation` or another isolated branch.
No automatic public deployment is configured.

FYP1 remains separately at [Thngyh/eazy-local](https://github.com/Thngyh/eazy-local),
with `codex/property-tenant-management` used only as a read-only design reference.
Its Git history and React/Node.js/SQLite backend are not part of FYP2.

## Approved architecture

Flutter/Dart serves Owner Web, planned Owner Android and Tenant Android with a
shared responsive design system. Python FastAPI and Pydantic expose `/api/v1`
through a modular monolith with Service and Repository layers. Firebase Auth
handles identity, Firestore persistent business records, RTDB live telemetry,
FCM notifications and the Emulator Suite local integration. Firebase Hosting is
the intended Flutter Web host and Cloud Run the FastAPI runtime, with separate
Development, Staging and Production configurations and identical business logic.

Python/scikit-learn supports usage/cost prediction, anomaly detection and
energy-saving insights. ESP32 EaZy Core with PZEM measurement is the hardware
direction; physical control uses an optional Control Module and requires safe
controlled-load validation before real installation.

## Specifications

| Document | Purpose |
| --- | --- |
| [Contributor instructions](AGENTS.md) | Scope, safety and implementation boundaries |
| [Product requirements](docs/PRODUCT_REQUIREMENTS.md) | Complete authoritative initial FYP2 baseline |
| [Decision register](docs/DECISION_LOG.md) | 24 locally indexed decision groups and FYP1 reconciliation |
| [System architecture](docs/SYSTEM_ARCHITECTURE.md) | Modules, dependencies and transaction ownership |
| [Design system](docs/DESIGN_SYSTEM.md) | Verified theme and proposed reusable components |
| [Database schema](docs/DATABASE_SCHEMA.md) | Proposed logical records, constraints and retention |
| [API contract](docs/API_CONTRACT.md) | Proposed versioned endpoints, validation and errors |
| [Billing](docs/BILLING_SPECIFICATION.md) | Assessment, tariffs, Decimal arithmetic and arrears |
| [Wallets and transfers](docs/WALLET_AND_AUTO_TRANSFER_SPECIFICATION.md) | Ledger, refills, thresholds and concurrency |
| [Power control](docs/POWER_CONTROL_SPECIFICATION.md) | Locks, commands and physical confirmation |
| [Permissions and tenancy](docs/PERMISSIONS_AND_TENANCY.md) | Authorization and immediate revocation |
| [Frontend flows](docs/FRONTEND_SCREEN_FLOW.md) | Owner/Tenant navigation and truth in UI state |
| [Test plan](docs/TEST_PLAN.md) | Invariant-based acceptance and future test gates |
| [Development plan](docs/DEVELOPMENT_PLAN.md) | Approval-gated implementation sequence |
| [Open issues](docs/OPEN_ISSUES.md) | Unresolved policies and validation work |
| [Stage 0 verification](docs/STAGE_0_VERIFICATION.md) | Executed documentation/repository checks and limits |

## Reading status correctly

**APPROVED REQUIREMENTS** repeat the supplied FYP2 brief. **IMPLEMENTATION
PROPOSALS** describe a candidate solution, not completed code or new approved
policy. **UNVERIFIED TECHNICAL ASSUMPTIONS** need evidence. **FUTURE DEPLOYMENT
VALIDATION** lists checks required before a later deployment. These labels apply
throughout the specifications. No authoritative earlier FYP2 decision document
was available; the 24 register IDs normalize this brief rather than claiming to
reproduce unavailable historical numbering.

## Local configuration

[.env.example](.env.example) contains placeholders only; it is not a runnable
setup. After Stage 1 is approved, copy it to an ignored `.env` and configure
emulators with a Firebase `demo-` project ID. Do not put credentials in source,
Flutter compile-time values or shared emulator exports. Production secret
provisioning and deploy commands are intentionally not configured in Stage 0.
