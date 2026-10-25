# Stage 2 implementation report

## Scope and provenance

**APPROVED REQUIREMENTS:** Stage 0/1 approved; PR #1 merged. Main verified at
`2a24c787071e4e01cc7033a82177d5ac61b35651`. Thngyh/EaZy remains PRIVATE.
The user authorized Stage 2 on `feat/stage-2-property-tenancy` and a Draft PR to
main. [Draft PR #2](https://github.com/Thngyh/EaZy/pull/2) contains this work.
No merge, FYP1 change, visibility change, deployment or Stage 3 is authorized.

Validated source commit: `177a4e80cdec79ec5065f2bb39c8b1308429d95e`.
The final report commit changes documentation only; runtime/configuration/test
blobs are compared with that source commit before publication. Documentation-only
changes do not repeat the SDK workflow. User-facing date: 25 October 2026,
Asia/Kuala_Lumpur.

## Implemented features

**IMPLEMENTATION PROPOSALS, implemented for review:**

| Area | Functional local-emulator behavior |
| --- | --- |
| Properties | Owner create/list/read/edit; multiple properties; immutable ownership; bounded names; no editable balance |
| Rental units | Create/list/read/edit under owned property; same-parent validation; Owner per-unit tenant/history list; no circuit assumption |
| Invitations / joins | Cryptographically random code shown once, hash only at rest, expiry/revoke, per-account attempt limit, PENDING submission, correct-Owner explicit-scope approval or rejection |
| Tenancies | One ACTIVE Tenant/property relationship containing multiple independent unit/point grants; multiple tenants per unit; versioned termination; history retained |
| Authorization | Current Firebase identity/role on every API request; ownership and ACTIVE tenancy re-read inside the business transaction; same old token denied after termination |
| Monitoring points | Free-text name, optional same-property unit association, prepaid_enabled configuration only, stable point ID, UNVERIFIED physical coverage |
| Logical devices | Operator-only local provisioning, own catalog/rename, assign/unassign/replace, one active binding, preserved history/epoch identity, control_capable=false |
| Flutter | Authenticated Owner/Tenant property workspaces, forms, approval checkboxes, tenant/history lists, invitations, logical-device details; loading/empty/error/denial states; responsive layouts |
| Audit / persistence | Firestore SDK repository, buffered atomic writes, scoped mutation audits and account references; no application in-memory database outside explicit tests |

The approved stack remains Flutter/Dart, Python/FastAPI/Pydantic and Firebase.
API/models, business Services/domain rules, Repository ports and Firestore adapter
have separate responsibilities in `backend/src/eazy/management/`. Stage 1 settings,
Firebase identity verification and structured logging remain shared. Flutter
business data travels only through authenticated REST; database client rules
remain deny-all and RTDB is reserved for later live telemetry.

## API endpoints and Firestore entities

Actual management route groups under `/api/v1`: properties and property detail;
property units plus unit detail/tenancies; property monitoring points plus point
detail; join codes/revoke; own/scoped join requests and approve/reject; own ACTIVE
and Owner historical tenancies plus end; owned devices/rename; point device
bindings and end/history. Health/me/auth verification remain from Stage 1.
No DELETE, public role assignment, public device registration or financial/live/
power/AI endpoint exists. OpenAPI generated successfully: 25 paths, 37 schemas.
See [typed contract, input/response fields and statuses](API_CONTRACT.md).

Actual collections: `users`, `properties`, `units`, `monitoringPoints`, `joinCodes`,
`joinRequests`, `tenancies`, `tenancyAccess`, `joinAttempts`, `devices`,
`deviceBindings`, `auditEvents`. Guards/attempt records are required for uniqueness
and abuse resistance. No wallet/ledger/billing/telemetry collection is created.
See [schema and transaction boundaries](DATABASE_SCHEMA.md).

## Security decisions and limits

Exactly Owner/Tenant; no client role selection or production signup policy.
Local device creation verifies current Owner role through the documented operator
script, with no device secret or physical installation claim. Direct database
access is denied even with a valid Firebase token. The Admin adapter's bypass
of rules is protected by current resource authorization within each transaction.

Approval atomically writes request, tenancy, guard and audit. Same approved scope
replay returns the existing ACTIVE tenancy; conflicting/ended replay returns 409.
Termination clears current access and retains the ended record/audit. Device
replacement atomically closes the old binding, clears the old device and updates
new binding/device/point pointers. Entity edits use expected_version, with 409 on
stale writes. SDK transaction exhaustion returns sanitized retryable 503. No
external notification or hardware side effect executes in a retried callback.

Implementation choices for review: up to 50 explicit units and 50 points per
active Tenant/property tenancy; no implicit point permission from a unit. Codes
last 24h by default (API 1–168h), with five syntactically valid submitted attempts
per account/10 minutes, including invalid codes. Expiry/revoke blocks new
submissions; already-PENDING requests remain separately Owner-decidable. Codes
are never stored raw or logged. ACTIVE invitation metadata still requires an
unexpired timestamp for validity.

Tenant own-request receipts retain only status/identifiers/timestamps after
termination; they grant no property metadata, ended-tenancy or device access.
Owner sees historical relationships. All future Auto Transfer processing must
check ACTIVE tenancy inside the financial transaction, independent of cleanup.
No Auto Transfer rules/worker exist in Stage 2. Server-defined fields are guarded
in API schemas and service creation/edit allowlists.

## Actual test evidence

Local execution:

- 38 Python unit/API tests passed; the five emulator tests were deliberately
  deselected in that command. Stage 1's 26 unit tests remain included.
- Real Auth-only emulator: 1 passed, proving current-role and disabled-account
  rejection using a genuine local token.
- Ruff formatting/lint passed (24 Python files); strict mypy passed (15 source
  files). OpenAPI/schema inspection passed using the locked uv environment.
- Repository check: 100 selected files, 111 local Markdown file links and secret
  patterns passed. Diff whitespace and actionlint 1.7.7 workflow checks passed.
- Full local emulator attempt failed downloading Firestore 1.22.0 from
  storage.googleapis.com. Flutter/Dart SDK is unavailable locally. These are local
  blockers, not passes; the authorized GitHub runner supplies runtime evidence.

Final PR run [40200879771](https://github.com/Thngyh/EaZy/actions/runs/40200879771)
at source `177a4e80cdec79ec5065f2bb39c8b1308429d95e`:

| Check | Actual result |
| --- | --- |
| Python lint/format/typing and unit/API | PASS, 38 tests |
| Real Auth + Firestore + RTDB | PASS, 5 emulator tests |
| Genuine Flutter 3.38.5, PowerShell + Bash bootstrap / locked resolution | PASS |
| Dart formatting and Flutter analyze | PASS, no analyzer issues |
| Dart/Flutter tests | PASS, 13 tests |
| Flutter Web build with local configuration | PASS |
| Android debug build | PASS, genuine app-debug.apk built |

Real integration tests include persistent Firestore records; authenticated and
anonymous default-deny reads/writes; scoped workflow and same-token revocation;
concurrent approval produces one tenancy; concurrent edits yield one 200 and one
409; conflicting device assignments yield one active binding; operator provisioning
is idempotent and rejects Tenant targets. Start/download failures fail the runner;
no skipped test is counted as runtime security evidence.

Flutter tests retain all five Stage 1 regressions and exercise authenticated HTTP
payloads/errors/pagination, actual property-form calls, independent approval
checkboxes, PENDING join status and 390/1100px layouts. Revocation tests retain
assertions that denied refresh clears prior content. HTTP in Flutter tests is an
explicit test double; real Firebase/API integration is Python-side. No full
browser-to-emulator end-to-end session or physical Android UI execution is claimed.

### Earlier failures, preserved honestly

- [Run 40198975959](https://github.com/Thngyh/EaZy/actions/runs/40198975959), source
  `687bbc5d7d037f3f5a446cff14a0e6ee619483ed`: Python 34 and emulator 4 passed;
  formatting and analysis failed (25 lint/style/inference issues); widgets 8 passed /
  5 failed because setState callbacks returned assigned Futures. Both Web and
  Android builds passed. Fixed callbacks, braces, mounted guard and typed lists.
- [Run 40199961734](https://github.com/Thngyh/EaZy/actions/runs/40199961734), source
  `74b459fae620b1cb330a3fccf6bc3a51ca92d166`: Python 38, emulator 5, formatting,
  analysis and both builds passed; widgets 11 passed / 2 failed. Immediate API
  denials arrived before the next frame attached FutureBuilder's error listener.
  The shared observer now handles that interval while preserving the original
  error delivered to the UI. The denied-refresh tests were not weakened.
- Genuine first-run formatter artifact SHA-256
  `113258070906ccfaa8b43049049490cf3e6e3636646c4b566d9b16e1c13d7aaf` was verified.
  Generated native files and pubspec.lock matched the approved baseline. No fake
  SDK/native files/lock were substituted. Later formatting is enforced by CI.

CI is one bounded Ubuntu job with read-only contents, pinned actions, no persisted
checkout credentials, no real Firebase credentials and no deployment/auto-merge.
Android build now requires passing widgets to avoid costly repeats of known failed
UI validation. Unused ephemeral runner SDK directories are removed because Stage
1 measured only 70 MB free during Android build. A standard GitHub-hosted Ubuntu runner is used; no larger runner is selected.
Private Actions minutes/storage may be billable. Account budget is not readable
through the connector, so no free-execution claim is made. Upstream Starlette/httpx, test-query, Firebase CLI/action
runtime and Gradle deprecation warnings remain; no dependency audit is claimed.

## Partial/unimplemented behavior and known limitations

- **UNVERIFIED TECHNICAL ASSUMPTIONS:** production signup/account recovery/role
  assignment, device proof-of-possession/credentials/ownership transfer and font
  availability/licensing remain unresolved. Only emulator operator fixtures exist.
- **IMPLEMENTATION PROPOSALS:** changing a tenancy's scopes currently requires
  end + new request/approval. Large-property search is future work; Flutter
  auto-pagination is bounded near 5,000 records and fails explicitly past its cap.
  Current member labels are minimal UID references, not private account profiles.
- **FUTURE DEPLOYMENT VALIDATION:** real Windows desktop, physical Android UI,
  browser end-to-end, accessibility/text scaling/keyboard review and Owner Android
  support remain separate from successful compile/widget evidence. PowerShell
  bootstrap ran on Linux with the genuine SDK, not on Windows desktop.
- **FUTURE DEPLOYMENT VALIDATION:** production Firestore index requirements,
  contention/limits, trusted clocks, quotas, abuse controls across accounts/IPs,
  retention, backups and cloud IAM remain unverified. Emulator query success is
  not proof of production index/operational readiness.
- Firestore is persistent across API requests/restarts while the emulator runs.
  Emulator data/identities are ephemeral after suite shutdown; exports are not
  configured or committed. Structured logs omit tokens/bodies/raw join codes.
- Open workspaces/details refresh every 30 seconds and provide manual Refresh;
  every backend call enforces current scope immediately. Previously seen data
  cannot be erased from a user's memory/screenshots. No resource cache is persisted.
- No wallet, ledger, tariff/billing, Auto Transfer, credit percentage, telemetry,
  firmware, switching, AI or cloud deployment is implemented. Prepaid-enabled is
  configuration only. No Home Wallet is fabricated and no kWh baseline is invented.

The 24 decision groups, verified FYP1 theme and financial/control specifications
are unchanged. Earlier Stage 1-only status prose was reconciled in README,
requirements, architecture, schema, contract, flows, permissions and open issues;
the Stage 1 report remains historical. See [open issues](OPEN_ISSUES.md).

## Local startup, review gate and Stage 3 dependencies

[Local development](LOCAL_DEVELOPMENT.md) contains frozen installs, Windows
PowerShell/Bash setup, emulator/API/Web/Android startup/shutdown and a reproducible
Owner → pending Tenant → approval → device assignment → termination exercise.
No Firebase login or real service account is required; all ports stay loopback.

All Stage 2 technical checks passed in the final run; no unresolved CI failure
remains. Recommend Stage 2 review. Merge remains gated on user review/approval of
the implementation choices and limits above; the PR stays Draft and unmerged. Stage 3 requires fresh authorization, validated counter
baseline/reset/epoch and late-reading policies, overlap/physical-coverage rules,
device credential policy and aggregation invariants. A binding epoch is an identity
boundary only. This work stops at Stage 2.

## Complete file manifest against approved main

33 files: `A` created, `M` changed; no deletions. The report includes itself.

```text
M	.github/workflows/validate.yml
M	AGENTS.md
M	README.md
M	apps/flutter/lib/app.dart
M	apps/flutter/lib/auth/identity_boundary.dart
M	apps/flutter/lib/core/api_client.dart
M	apps/flutter/lib/design/states.dart
A	apps/flutter/lib/management/management.dart
A	apps/flutter/test/management_test.dart
A	backend/scripts/seed_devices.py
M	backend/src/eazy/main.py
A	backend/src/eazy/management/__init__.py
A	backend/src/eazy/management/api.py
A	backend/src/eazy/management/firestore.py
A	backend/src/eazy/management/models.py
A	backend/src/eazy/management/ports.py
A	backend/src/eazy/management/service.py
A	backend/tests/management_support.py
A	backend/tests/test_management.py
A	backend/tests/test_management_emulators.py
M	docs/API_CONTRACT.md
M	docs/DATABASE_SCHEMA.md
M	docs/DEVELOPMENT_PLAN.md
M	docs/FRONTEND_SCREEN_FLOW.md
M	docs/LOCAL_DEVELOPMENT.md
M	docs/OPEN_ISSUES.md
M	docs/PERMISSIONS_AND_TENANCY.md
M	docs/PRODUCT_REQUIREMENTS.md
A	docs/STAGE_2_REPORT.md
M	docs/SYSTEM_ARCHITECTURE.md
M	docs/TEST_PLAN.md
M	firebase/firebase.json
A	firebase/firestore.indexes.json
```
