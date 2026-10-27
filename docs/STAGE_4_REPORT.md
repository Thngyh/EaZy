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

## Validation status (final CI in progress)

- Local Ubuntu Python regression/unit suite: 103 passed, 13 emulator tests deselected (31 new wallet cases; 72 existing cases).
- Local lint, formatting, strict typing, Markdown links and secret-pattern safeguards: passed.
- Local actual Firebase Auth emulator regression: 1 passed, 115 deselected.
- Local locked runtime timezone startup: 1 passed.
- Local emulator integration: blocked before tests by network rejection of the
  Firestore emulator JAR download from `storage.googleapis.com`.
- Local Flutter bootstrap: blocked by network rejection of the Dart SDK download
  from `storage.googleapis.com`.
- Native Windows, real emulators, Flutter static/widget checks, Web and Android:
  pending validation-only repository CI. No results are inferred from source inspection.

The initial wallet test collection encountered a missing bracket, corrected before
unit validation. CI run [40504234000](https://github.com/Thngyh/EaZy/actions/runs/40504234000)
found one integration assertion expecting 403 where the preserved scope-hiding
policy returns 404; that assertion was corrected. Its emulator result was 10 passed,
1 failed. It also found Dart formatting, missing control-flow braces and two
strict-inference warnings; these were corrected without weakening checks. That run
passed Windows startup/regression, Flutter's 27 tests and Web compilation before
being superseded during Android validation. Subsequent runs superseded by changes
are cancelled rather than counted as passes. No failed/blocked result is hidden.

Run [40505463493](https://github.com/Thngyh/EaZy/actions/runs/40505463493) then passed
12 emulator cases and exposed an incomplete test request: the existing Point edit
contract requires `name`. The race fixture now supplies the complete request,
preserving the API contract. That run also established clean Flutter analysis and
27 passing widget tests. CI now retains a one-day JUnit diagnostic artifact without
changing test commands, permissions or failure propagation. Superseded runs are
not treated as final passes. Final source/build evidence will be recorded below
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


## Financial invariants and security evidence

- Integer sen only; strict MYR decimal strings; positive bounded funding; no floats.
- Deterministic Personal/Home uniqueness; no Home wallet for a non-prepaid point.
- Both transfer balances, operation, balanced ledger, history and receipt identity
  commit together. Clearing and Owner-adjustment counterentries balance to zero.
- Create-only ledger/history/audit/decision writes and deny-all direct client rules.
- Current property ownership, active tenancy guard, explicit point access and prepaid
  state are read inside posting; revocation and prepaid changes serialize with funds.
- Identical keys replay the outcome, changed payloads conflict, declined insufficient
  funds remain declined, and concurrent spending cannot overdraw.
- Allowlisted verifiers are separate from ordinary Owner permissions; self-verification
  is forbidden. Direct Home funding rechecks the original requester at approval.
- Adjustments require Home Owner scope, reason and recent verified Firebase `auth_time`.
- Shared history/receipts omit another contributor's private Personal ID, balance and UID.
- Failed writes produce no partial balance or ledger posting; rejected funding changes
  no balance. Receipts only exist for committed transactions and are marked simulated.

Unit and real-emulator tests cover the RM100/two RM80 race, concurrent approval and
same-key replay, payload conflicts, reconciliation, scoped isolation, revoked access,
prepaid/tenancy races, direct Home funding, recent-auth adjustments and injected
pre-commit failure. Flutter tests cover narrow/wide overviews, loading/revocation,
network key preservation, insufficient funds, re-authentication without password
submission, paginated history/receipts and verifier rejection.

## API and user-visible behavior

Twelve authenticated routes provide wallet discovery/detail, paginated history,
Personal-to-Home transfer, top-up creation/outcomes, Home adjustment, committed
receipt and isolated verifier queue/decisions. See the exact [API table and request
contracts](STAGE_4_WALLETS.md#api). Existing error envelopes and scope-hiding 404s
are retained. Every mutation uses a bounded idempotency key. UI labels all funds
as FYP test credit and displays actual pending/posted/rejected/failed results.

## Acceptance coverage

| Criteria | Evidence / limits |
| --- | --- |
| AC-01–02 | Deterministic creation and distinct prepaid point wallets; scoped discovery tests |
| AC-03–04 | Concurrent exactly-once approval; pending/rejected balances unchanged |
| AC-05–07 | Atomic transfer, direct Home credit, insufficient-funds and conservation tests |
| AC-08 | Scope, reason, recent/missing/future/stale auth and nonnegative adjustment tests |
| AC-09–10 | Balanced create-only journals, reconciliation and committed receipt tests |
| AC-11–14 | Personal/Owner isolation, tenancy revocation and real client-rule denials |
| AC-15–18 | Replay/conflicting payload, spending races, allowlist/self-verification and simulation guard tests |
| AC-19–20 | Existing auth/management/telemetry tests retained; telemetry implementation files unchanged |
| AC-21–24 | Flutter/static/emulator/Web/Android/native Windows checks reported above with actual results |

## Exact changed-file manifest

40 changed files relative to the verified base. Dependency lockfiles,
telemetry implementation, Firebase rules, workflow permissions and FYP1 are unchanged.

```text
.env.example
.github/workflows/validate.yml
AGENTS.md
README.md
apps/flutter/assets/eazy_power_icon.png
apps/flutter/lib/app.dart
apps/flutter/lib/auth/firebase_identity_gateway.dart
apps/flutter/lib/auth/identity_boundary.dart
apps/flutter/lib/auth/identity_gateway.dart
apps/flutter/lib/management/management.dart
apps/flutter/lib/wallets/wallets.dart
apps/flutter/pubspec.yaml
apps/flutter/test/wallets_test.dart
backend/scripts/seed_emulator.py
backend/src/eazy/config.py
backend/src/eazy/domain.py
backend/src/eazy/firebase_identity.py
backend/src/eazy/main.py
backend/src/eazy/management/firestore.py
backend/src/eazy/management/ports.py
backend/src/eazy/management/service.py
backend/src/eazy/services.py
backend/src/eazy/wallets/__init__.py
backend/src/eazy/wallets/api.py
backend/src/eazy/wallets/models.py
backend/src/eazy/wallets/service.py
backend/tests/management_support.py
backend/tests/test_emulators.py
backend/tests/test_wallets.py
backend/tests/test_wallets_emulators.py
docs/API_CONTRACT.md
docs/DATABASE_SCHEMA.md
docs/DEVELOPMENT_PLAN.md
docs/FRONTEND_SCREEN_FLOW.md
docs/LOCAL_DEVELOPMENT.md
docs/OPEN_ISSUES.md
docs/STAGE_4_READINESS.md
docs/STAGE_4_REPORT.md
docs/STAGE_4_SPECIFICATION.md
docs/STAGE_4_WALLETS.md
```
