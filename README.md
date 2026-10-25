# EaZy FYP2

**IoT-Based Smart Prepaid Electricity Monitoring and Management System**

Stage 2 implements local Firestore-backed property/unit management, controlled
Tenant join approval and revocation, monitoring-point configuration and logical
device assignment history through FastAPI and the shared Flutter UI. Firebase
clients remain denied direct database access. Financial, telemetry, hardware,
AI and cloud deployment modules are not implemented.
See [Stage 2 results and limitations](docs/STAGE_2_REPORT.md) and
[local setup including Windows PowerShell](docs/LOCAL_DEVELOPMENT.md).

## Repository and project identity

Target: [Thngyh/EaZy](https://github.com/Thngyh/EaZy), PRIVATE, stable branch `main`.
A local remote URL does not establish remote existence or privacy; see the
[verification record](docs/STAGE_1_REPORT.md) for observed status.
Stage 2 work uses `feat/stage-2-property-tenancy`; `main` remains the approved
Stage 1 baseline `2a24c787071e4e01cc7033a82177d5ac61b35651`.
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

The planned Python/scikit-learn module covers usage/cost prediction, anomaly detection and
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
| [Database schema](docs/DATABASE_SCHEMA.md) | Implemented Stage 2 records and future schema/retention proposals |
| [API contract](docs/API_CONTRACT.md) | Actual management endpoints and future proposals |
| [Billing](docs/BILLING_SPECIFICATION.md) | Assessment, tariffs, Decimal arithmetic and arrears |
| [Wallets and transfers](docs/WALLET_AND_AUTO_TRANSFER_SPECIFICATION.md) | Ledger, refills, thresholds and concurrency |
| [Power control](docs/POWER_CONTROL_SPECIFICATION.md) | Locks, commands and physical confirmation |
| [Permissions and tenancy](docs/PERMISSIONS_AND_TENANCY.md) | Authorization and immediate revocation |
| [Frontend flows](docs/FRONTEND_SCREEN_FLOW.md) | Owner/Tenant navigation and truth in UI state |
| [Test plan](docs/TEST_PLAN.md) | Invariant-based acceptance and future test gates |
| [Development plan](docs/DEVELOPMENT_PLAN.md) | Approval-gated implementation sequence |
| [Open issues](docs/OPEN_ISSUES.md) | Unresolved policies and validation work |
| [Stage 0 verification](docs/STAGE_0_VERIFICATION.md) | Executed documentation/repository checks and limits |
| [Local development](docs/LOCAL_DEVELOPMENT.md) | Exact install, startup, shutdown and check commands |
| [Stage 2 report](docs/STAGE_2_REPORT.md) | Implemented management domain, evidence, limitations and manifest |
| [Stage 1 report](docs/STAGE_1_REPORT.md) | Functional/scaffold boundaries, actual results and full changed-file list |

## Reading status correctly

**APPROVED REQUIREMENTS** repeat the supplied FYP2 brief. **IMPLEMENTATION
PROPOSALS** describe a candidate solution, not completed code or new approved
policy. **UNVERIFIED TECHNICAL ASSUMPTIONS** need evidence. **FUTURE DEPLOYMENT
VALIDATION** lists checks required before a later deployment. These labels apply
throughout the specifications. No authoritative earlier FYP2 decision document
was available; the 24 register IDs normalize this brief rather than claiming to
reproduce unavailable historical numbering.

## Local configuration

Follow [local development](docs/LOCAL_DEVELOPMENT.md). Copy [.env.example](.env.example)
to ignored `.env` for backend defaults; Flutter takes local Dart defines separately.
The Firebase project is `demo-eazy-local`. Staging/Production settings and cloud
destinations fail closed. No real keys, service accounts or shared
emulator exports are needed. Local Auth fixtures generate passwords into an
ignored owner-readable file. Stage 2 is authorized; Stage 3 requires a new approval. No merge or deployment
is automatic.
