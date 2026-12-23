# V2.0.0 release notes

EaZy V2.0.0 is the integrated FYP software source release for smart electricity
monitoring and prepaid management. It consolidates the V2 product workflows,
Spark staging, stability fixes, finance regressions and Web presentation gateway.

## Changes

- Owner and Tenant responsive navigation, property/tenant management, cross-Owner
  membership, safe archive and retained history.
- Current-month activation, TNB Domestic General and Custom pricing, energy
  quality/period attribution, Home Wallet deductions, monthly bill close and
  manual all-or-nothing payment of selected outstanding bills.
- Personal Wallet and named Home Wallet transfer, simulated top-up, transaction
  history, PDF receipt, payment privacy and replay/concurrency protection.
- Simulated cutoff/restoration with positive-credit, outstanding, Owner and
  safety conditions; scoped notifications and advisory electricity insights.
- Dedicated real Firebase Spark Staging, email verification, Android push
  integration, TLS local backend and independent claims/payment workers.
- Temporary same-origin HTTPS Web presentation gateway with two authorized
  roles and scoped access. Existing private API and backend authorization remain
  authoritative.
- Updated README, business-rule references, technical status, presentation
  runbook and verification guidance.

## Scope and validation

Financial transactions and meter/control demonstrations use an explicitly
isolated simulated-money and synthetic-meter profile. Native Android and
temporary public Web presentation have received focused checks; the full
production hardware, real-payment, signing and cloud deployment qualification
remains outstanding. Source archives are provided by GitHub for the release
tag; no production-signed APK, credentials or configured public service are
bundled.

See [current status](CURRENT_STATUS.md), [CI](https://github.com/Thngyh/EaZy/actions)
and [presentation runbook](SPARK_PRESENTATION_RUNBOOK.md).
