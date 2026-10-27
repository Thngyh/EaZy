> Stage 4 Wallet & Financial Ledger is implemented for Draft PR review on the
> authorized Stage 4 feature branch. See [wallet/API documentation](docs/STAGE_4_WALLETS.md)
> and the [validation report](docs/STAGE_4_REPORT.md). Financial simulation defaults
> off and requires explicit emulator-only opt-in. The Stage 3 baseline below is
> retained as historical context.

# EaZy FYP2

**IoT-Based Smart Prepaid Electricity Monitoring and Management System**

Stage 3 adds a local-only Python device simulator, validated cumulative energy
readings/checkpoints, recoverable RTDB live projection, per-point Malaysian
hour/day/month observed usage and scoped Flutter monitoring. Stage 2 property,
tenancy and device management remains in place. Direct database clients stay
denied. Financial, physical hardware/switching, AI and deployment are unimplemented.
See [Stage 3 report](docs/STAGE_3_REPORT.md),
[telemetry policies and simulator](docs/STAGE_3_TELEMETRY.md) and
[local setup including Windows PowerShell](docs/LOCAL_DEVELOPMENT.md).

## Repository and project identity

Target: [Thngyh/EaZy](https://github.com/Thngyh/EaZy), PRIVATE, stable branch `main`.
A local remote URL does not establish remote existence or privacy; see the
[verification record](docs/STAGE_1_REPORT.md) for observed status.
Stage 3 work uses `feat/stage-3-telemetry`, from approved Stage 2 main
`16780d19539ddf06d35a5fdc826ed7042ff5cadd` (merged PR #2).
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
| [Stage 3 report](docs/STAGE_3_REPORT.md) | Telemetry implementation, actual results, limits and manifest |
| [Telemetry policies](docs/STAGE_3_TELEMETRY.md) | Simulator, trust boundary, counter/aggregation and API details |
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
ignored owner-readable file. Stage 4 was explicitly authorized on 27 October 2026; merge and deployment still require separate approval. No merge or deployment
is automatic.
