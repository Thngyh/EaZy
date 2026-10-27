# Stage 4 implementation and validation report

Stage 4 S4.1–S4.5 is implemented for Draft PR review on
`feat/stage-4-wallet-ledger`, from verified main
`4c279dd12e96d37fe67db9cadd2c6673c0a21e9f`. The user authorized this scope on
27 October 2026 (Asia/Kuala_Lumpur). No merge, auto-merge or deployment is authorized.

See [wallet architecture, API, limits and security](STAGE_4_WALLETS.md),
[source specification](STAGE_4_SPECIFICATION.md) and
[readiness review](STAGE_4_READINESS.md).

## Implemented scope

Personal Wallets for provisioned Owner/Tenant users; independent prepaid point
Home Wallets; scoped discovery; atomic integer-sen transfers; balanced immutable
ledger with clearing/adjustment counteraccounts; idempotency; pending mock funding;
separate allowlisted verification; direct Home funding; scoped Owner adjustments
with recent Firebase re-authentication; authorized history and committed receipts;
Flutter wallet/transfer/top-up/history/receipt/adjustment pages and isolated verifier
route. The original FYP1 icon is reused with recorded blob provenance.

Existing Stage 0–3 models, auth roles, Property/tenancy/point relationships,
telemetry processing and dependency lockfiles are retained. The only existing
management rule extension blocks disabling prepaid with a funded wallet.

## Validation status (in progress)

- Local Ubuntu Python regression/unit suite: 100 passed, 11 emulator tests deselected.
- Local lint and strict typing: passed before final documentation updates.
- Local emulator integration: blocked before tests by network rejection of the
  Firestore emulator JAR download from `storage.googleapis.com`.
- Local Flutter bootstrap: blocked by network rejection of the Dart SDK download
  from `storage.googleapis.com`.
- Native Windows, real emulators, Flutter static/widget checks, Web and Android:
  pending validation-only repository CI. No results are inferred from source inspection.

The initial wallet test collection encountered a missing bracket; this was fixed
before the passing unit run. Formatting/lint findings during development were also
fixed. Final CI evidence, counts and changed-file manifest will be recorded here
before handoff.

## Remaining policy and technical boundaries

Simulation defaults off, requires loopback demo emulators and explicit verifier
UID configuration, and does not represent external settlement. Limits and the
five-minute recent-auth window are documented simulation choices. No debt,
reference percentage, automatic transfer, hardware control, billing deduction,
real payment or production configuration is enabled.

Full Friendly Smart Home v2 reference screens were not supplied; the verified
existing Material 3 theme and original asset are preserved. Federated provider
reauthentication code requires provider setup and later device validation.
Production IAM/retention/backup/index/load/rate-limit policies remain out of scope.
The Home Wallet survives ended tenancy, with no automatic withdrawal or refund.
The Draft PR must remain unmerged pending explicit user review and authorization.
