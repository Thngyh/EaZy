# Stage 4 implementation and validation report

Stage 4 S4.1–S4.5 is implemented for Draft PR review on
`feat/stage-4-wallet-ledger`, from verified main
`4c279dd12e96d37fe67db9cadd2c6673c0a21e9f`. The user authorized this scope on
27 October 2026 (Asia/Kuala_Lumpur). No merge, auto-merge or deployment is authorized.

See [wallet architecture, API, limits and security](STAGE_4_WALLETS.md),
[source specification](STAGE_4_SPECIFICATION.md) and
[readiness review](STAGE_4_READINESS.md).

## Final review refinements — 27 October 2026

The user authorized P2 history ordering and P3 failed-transaction UX refinements
on the existing Draft PR #7, from branch head
`366f30c7da8c01d81f4df0b874a0e15705796aad`. This section supersedes the original
validation counts below for the refined implementation. No merge, auto-merge,
deployment or FYP1 change is authorized.

### Behavior and security

- History is newest first by trusted posting timestamp, with descending immutable
  document ID as a stable tie-breaker. Existing cursor/API shape is retained;
  authorized cursor resolution feeds the complete two-field keyset boundary.
- Wallet scope is rechecked on every page. Unknown/foreign cursors fail uniformly,
  and existing ledger/history evidence is never rewritten. A composite index is
  added to the declarative emulator configuration; no index is deployed.
- Confirmed terminal failures offer **Start New Transaction**, which clears inputs,
  enables a different amount/destination and allocates a fresh key only for the
  user's new operation. Network/5xx/identity/conflict uncertainty retains the old
  payload and key; pending/successful outcomes do not offer a new-operation action.
- An in-flight guard prevents double submission. Existing branding, server posting,
  financial authorization, privacy and idempotency controls are preserved.

### Final refinement validation

- Local Python unit/regression: **105 passed**, 14 emulator cases deselected.
- Local Python formatting/lint/strict typing: passed.
- Initial refinement CI [40527602646](https://github.com/Thngyh/EaZy/actions/runs/40527602646):
  105 Python tests passed on Ubuntu and Windows, 14 real-emulator tests passed,
  33 Flutter tests passed, static analysis passed, and Web compilation passed.
  The committed-format guard found two noncanonical Dart files; the pinned SDK's
  formatted artifact was applied. The run was superseded during Android validation.
- The final clean rerun [40528538308](https://github.com/Thngyh/EaZy/actions/runs/40528538308)
  passed both `windows-timezone` and `foundation` jobs against implementation source
  `c651995b085167cf3975e6ce7963561f36fbd0ba`. No final validation gate failed or was skipped.

| Final CI check | Actual result |
| --- | --- |
| Ubuntu Python unit/regression | 105 passed; 14 emulator cases deselected |
| Native Windows Python unit/regression | 105 passed; 14 emulator cases deselected |
| Native Windows locked runtime/timezone startup without dev dependencies | 1 passed |
| Real Firebase Auth/Firestore/RTDB integration | 14 passed; 105 unit cases deselected |
| Python formatting/lint/strict typing and repository safeguards | Passed |
| PowerShell/Bash pinned SDK bootstrap and lock reproducibility | Passed |
| Dart formatting and Flutter static analysis | Passed; 0 formatting changes, no analyzer findings |
| Flutter widget/presentation tests | 33 passed |
| Web development build | Passed; build/web produced |
| Android debug development build | Passed; app-debug.apk produced |

The refinements add nine cases overall: two Python unit cases, one real-emulator
case and six additional Flutter cases (including parameterized declines). All 152
cases across the Ubuntu unit, emulator and Flutter suites pass; Windows additionally
reruns the Python suite. The final report-only commit records these results without
changing tested runtime code, tests or configuration. It is checked locally with
repository safeguards and `git diff --check`; existing CI path filters do not rerun
platform builds for a documentation-only commit.

- Local full-emulator validation was attempted again and blocked before tests by
  the Firestore JAR download policy. Local Flutter bootstrap remains unavailable
  under the previously observed SDK download policy; genuine CI supplies those checks.

Tests now cover out-of-order posting times, timestamp ties crossing page boundaries,
new postings between page requests, scoped/invalid cursors, revocation, unchanged
ledger evidence, changed amount/destination with a new key, failed/rejected results,
uncertain committed outcomes through transport/401/409/503 retries, and double taps.

### Remaining limitations

History is a live keyset traversal rather than a snapshot spanning requests. Newer
postings above a cursor appear on refresh. Production index deployment remains
out of scope. Existing full-v2-reference and federated-provider device-validation
limitations below remain unchanged. There are no known unresolved defects in these
two refinements. PR #7 remains Draft, main remains at its verified base, repository
visibility remains private, and merge/auto-merge/deployment remain unauthorized.

### Exact refinement-file manifest

The following 11 files changed relative to PR head
`366f30c7da8c01d81f4df0b874a0e15705796aad`. No dependency, branding asset,
Firestore client rule, telemetry, workflow or FYP1 changes are included.

```text
apps/flutter/lib/wallets/wallets.dart
apps/flutter/test/wallets_test.dart
backend/src/eazy/management/firestore.py
backend/src/eazy/management/ports.py
backend/src/eazy/wallets/service.py
backend/tests/management_support.py
backend/tests/test_wallets.py
backend/tests/test_wallets_emulators.py
docs/STAGE_4_REPORT.md
docs/STAGE_4_WALLETS.md
firebase/firestore.indexes.json
```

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

## Original Stage 4 validation results

| Check | Actual result |
| --- | --- |
| Local Ubuntu Python unit/regression | 103 passed; 13 emulator tests deselected |
| CI Ubuntu Python unit/regression | 103 passed; 13 emulator tests deselected |
| CI native Windows Python unit/regression | 103 passed; 13 emulator tests deselected |
| Native Windows locked runtime/timezone startup without dev dependencies | 1 passed |
| Local locked runtime/timezone startup | 1 passed |
| Local actual Firebase Auth emulator regression, including verified auth_time | 1 passed; 115 other tests deselected |
| CI real Auth, Firestore and RTDB emulator integration | 13 passed; 103 other tests deselected |
| Python lint, formatting, strict typing | Passed locally and in CI |
| Repository Markdown/secret-pattern safeguards | Passed locally and in CI |
| Pinned Flutter bootstrap via PowerShell and Bash; lock reproducibility | Passed in CI |
| Dart formatting and Flutter static analysis | Passed in CI; no analyzer findings |
| Flutter widget/presentation regression | 27 passed (9 new wallet cases) |
| Flutter Web build with development config | Passed in CI |
| Android debug APK with development config | Passed in CI; app-debug.apk built |

Local full Firestore/RTDB emulator integration was blocked before tests because the
network policy rejected the emulator JAR download from `storage.googleapis.com`.
Local Flutter bootstrap was blocked by the same host policy for the Dart SDK.
Those platform/data checks were therefore not run locally; genuine CI execution
supplies the results above. No blocked local attempt is counted as a pass. There
are no waived tests. The marker deselections above are deliberate separation of
unit and emulator runs, not missing overall coverage. Existing upstream Starlette
HTTPX and SDK filter deprecation warnings remain; dependencies were not changed.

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
not treated as final passes. The completed final source/build evidence is recorded below.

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

## Original Stage 4 validation source

The complete implementation source is `1f030e280d03ed2cf2a766d04f43971a523058f5`.
Validation run: [40506978572](https://github.com/Thngyh/EaZy/actions/runs/40506978572).
Windows completed 103 Python tests and the standalone locked runtime/timezone
startup regression. The real Auth/Firestore/RTDB emulator step completed all 13
tests; the one-day JUnit artifact is `emulator-results-40506978572-1`. Flutter analysis,
27 widget tests, Web compilation and the Android debug APK build passed. Both
`foundation` and `windows-timezone` jobs completed successfully, with no failed or
skipped final validation gates.
A final documentation-only commit records the completed evidence without changing
this tested source. The final report-only change is checked locally with the
repository link/secret-pattern safeguards and `git diff --check`; the workflow's
existing path filters do not rerun platform builds for a documentation-only commit.
There are 45 new test cases: 31 Python wallet cases, 5 real-emulator cases and 9
Flutter wallet cases. Across the Ubuntu unit, emulator and Flutter suites, all
143 distinct cases pass; the Windows job additionally reruns the Python suite.
The repository remains private, main remains at the verified base, the PR is Draft,
no auto-merge is enabled and no deployment has occurred.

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

41 changed files relative to the verified base. Dependency lockfiles,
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
firebase/firestore.indexes.json
```
