# EaZy V2

**AI-enhanced IoT electricity usage and cost monitoring for Owners and Tenants.**

EaZy FYP2 combines property management, electricity monitoring, prepaid credit,
monthly billing and advisory usage analysis in a responsive Flutter application.
V2.0 is the integrated FYP software release. It supports a complete simulated
prepaid workflow and a dedicated Firebase Spark Staging presentation.

## What V2 supports

| Area | Current functionality |
| --- | --- |
| Accounts and properties | Verified email, Owner/Tenant roles, property creation, multi-property tenant invitations and approval, retained-history archiving |
| Electricity | Voltage, current, power, cumulative energy, observed history, quality/freshness and estimated cost |
| Pricing and billing | Custom fixed rates and applicable TNB Domestic General components, monthly assessment, explicit outstanding-bill settlement |
| Wallets | Simulated Personal Wallet and Home Wallet top-up, manual transfer, immutable transaction history and downloadable PDF receipts |
| Supply | Simulated automatic credit-zero/overdue cutoff and eligible restoration, Owner Stop/Restore with safety restrictions |
| Notifications and insights | In-app notices, low-credit thresholds, scope-aware Android push integration, rule-based alerts and advisory forecasting |
| Presentation | Real Firebase Spark Auth/Firestore/RTDB, PC-hosted HTTPS API and temporary scoped Web tunnel |

See the [current V2 implementation and validation status](docs/v2/CURRENT_STATUS.md)
and [release notes](docs/v2/RELEASE_NOTES.md) for the exact acceptance boundary.
All financial funding and supply operations in the FYP release are simulated.
Missing readings remain unknown; equipment commands require separate physical
validation. EaZy bills are independently calculated and do not constitute official
TNB bills.

## Architecture

- **Flutter/Dart** — shared Owner and Tenant Web/Android UI, responsive navigation
  and consumer-facing usage, wallet and bill screens.
- **Python 3.12 / FastAPI / Pydantic** — server-authoritative API, services and
  transactional repositories; monetary amounts use integer sen and calculations
  use Decimal.
- **Firebase** — Auth identities, Firestore persistent records, RTDB live
  projection and FCM push. The Emulator Suite supports isolated development.
- **ESP32 / PZEM direction** — firmware and telemetry interfaces, with separate
  hardware qualification needed for measured electricity and physical switching.
- **Local Spark host** — private TLS API, independent onboarding/claims worker
  and bounded simulated payment/billing/meter jobs. A temporary HTTPS gateway
  exposes an explicitly scoped Web presentation.

## Start developing

Use the pinned Python, Node, Java and Flutter versions in the repository.
From the repository root:

```sh
uv sync --project backend --frozen
npm ci --ignore-scripts --no-audit --no-fund
```

Run the [local development setup](docs/LOCAL_DEVELOPMENT.md), then follow the
[V2 demonstration runbook](docs/v2/DEMO_RUNBOOK.md) to start the genuine Local
Firebase emulators, API, independent demo worker and Flutter Web app. To use the
configured real Spark project with a phone or temporary HTTPS link, follow the
[Spark Staging and presentation runbook](docs/v2/SPARK_PRESENTATION_RUNBOOK.md).

Local uses the demo project and no cloud credentials. Keep Staging configuration
outside Git. The Spark route requires the operator computer to remain online and
temporary links may change after restart.

## Validation

```sh
uv run --project backend --frozen ruff check backend simulator scripts/check_repository.py
uv run --project backend --frozen pytest -c backend/pyproject.toml backend/tests -m 'not emulator'
npm run test:emulators
cd apps/flutter
flutter analyze
flutter test
```

[GitHub Actions](https://github.com/Thngyh/EaZy/actions) additionally checks
Windows runtime/regressions, genuine Firebase emulators, Flutter Web and Android
builds, firmware host tests and ESP32 compilation. See the
[test matrix](docs/TEST_PLAN.md) and dated [implementation evidence](docs/v2/CURRENT_STATUS.md).

## Technical documentation

| Document | Purpose |
| --- | --- |
| [Master specification](docs/v2/MASTER_SPECIFICATION.md) | Approved V2 requirements and decision precedence |
| [Current implementation status](docs/v2/CURRENT_STATUS.md) | Current architecture, implementation map and acceptance boundaries |
| [Billing and wallet continuation](docs/v2/BILLING_WALLET_CONTINUATION.md) | TNB components, ledger, monthly close, manual payments and receipt behavior |
| [System architecture](docs/SYSTEM_ARCHITECTURE.md) | Historical architecture and current V2 entry point |
| [API contract](docs/API_CONTRACT.md) | Versioned endpoints and historical contracts |
| [Database schema](docs/DATABASE_SCHEMA.md) | Persistent records, transaction invariants and historical schemas |
| [Permissions and tenancy](docs/PERMISSIONS_AND_TENANCY.md) | Current access and historical authorization design |
| [Frontend flow](docs/FRONTEND_SCREEN_FLOW.md) | Current role navigation and original flows |
| [Power control](docs/POWER_CONTROL_SPECIFICATION.md) | Supply intent, acknowledgement and safety constraints |
| [Local development](docs/LOCAL_DEVELOPMENT.md) | Locked toolchain and local setup |
| [V2 demo](docs/v2/DEMO_RUNBOOK.md) | Local simulated workflow and repeat validation |
| [Spark Staging presentation](docs/v2/SPARK_PRESENTATION_RUNBOOK.md) | Real Firebase, local host, tunnel and restart procedure |
| [Open validation work](docs/OPEN_ISSUES.md) | Remaining platform, hardware and production work |
| [Contributor instructions](AGENTS.md) | Repository boundaries and safe development |

The earlier [Stage 0 product requirements](docs/PRODUCT_REQUIREMENTS.md),
[decision register](docs/DECISION_LOG.md), and stage-specific reports remain
historical design and validation records. The approved V2 amendments govern
conflicting requirements, including removal of Auto Transfer and manual
adjustment, multi-Property membership, and explicit outstanding-bill payment.

Repository: [Thngyh/EaZy](https://github.com/Thngyh/EaZy), stable branch
`main`. FYP1 remains in its separate repository.
