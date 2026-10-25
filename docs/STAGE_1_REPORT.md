# Stage 1 foundation report

Date: 25 October 2026, Asia/Kuala_Lumpur. Stage 0 was reviewed and Stage 1 explicitly
approved by the user. Baseline: `253dafd847d948024a9d169af6db7769354cd920`.
Repository: [Thngyh/EaZy](https://github.com/Thngyh/EaZy), PRIVATE, default `main`.
Work branch: `feat/stage-1-foundation`. Main is not developed on or merged into.
The final completion message/PR identifies the actual published commit SHA.

## Conditional review follow-up

The user conditionally accepted the foundation and requested validation follow-up
on PR #1. The review started from clean `970bd215668c5aaadafad08227a2d743a09aad1c`;
main still matched the approved baseline. Do not merge or begin Stage 2.

Current local evidence: the official Flutter download host still returns proxy
HTTP 403. Python lint, formatting, strict typing and all 25 unit tests pass again.
The restored theme matches all 16 literal color tokens in the verified FYP1 blob
`1e66bc1871d4f93e27d959d156121473a610eb0c`; missing component settings are restored.
PowerShell bootstrap and Windows instructions are added; official PowerShell 7.4.7
on Linux passes syntax parsing and correctly exits 1 when the real Flutter SDK
is absent. That is a guard test, not a successful Flutter bootstrap. The PR-only workflow
passes actionlint and is being submitted as the authorized alternative runtime;
its execution, generated files and database-emulator results are still pending.
No pending CI check is counted as passing. The historical results below remain
evidence of the original Stage 1 submission until the follow-up table is finalized.

## Functional foundation

- FastAPI factory with `/api/v1/health`, `/api/v1/me` and
  `POST /api/v1/auth/verify`, Pydantic input/output/error schemas, local-only typed
  settings, CORS, request IDs, sanitized centralized failures and JSON logs.
- Separate API, Service, Domain and Repository responsibilities. Firebase Admin
  verifies emulator ID tokens, including disabled/revoked-account checks, then
  reads the current single role from Auth. No runtime hardcoded users or client
  role selection. Token verification never discovers cloud credentials.
- Resource authorization port checks current access on every call. Its installed
  repository denies everything; no property/tenancy module, grants or positive
  permission claims are implemented.
- Firebase CLI tooling pinned in npm lockfile; local demo project and loopback
  ports; deny-all Firestore/RTDB client rules. No business collections or production
  Firebase services are created. Emulator Auth and fixture creation actually ran.
- Auth fixture script creates fixed test-account identifiers with generated
  passwords in ignored `.local-data/auth-identities.json`, restricted to owner
  access. It implements no production provisioning or financial administrator.
- Python dependency lock, reproducible commands and a dependency-free repository
  check for local Markdown links, selected-file secrets and environment-file guards.

## Flutter scaffolding and unavailable validation

Flutter/Dart sources include emulator-first bootstrap, shared verified yellow/
white Material 3 theme, responsive foundation/identity/planned navigation,
Firebase identity interface/adapter, environment-validated API client, local
sign-in boundary, loading/empty/error states and five smoke/unit/widget tests.
Later features are explicitly unimplemented and have no mock financial/control
actions. Owner Web and Tenant Android are the initial targets; Owner Android
remains planned.

**Flutter/Dart SDK is absent.** The network proxy rejects CONNECT to
`storage.googleapis.com` with HTTP 403, preventing official SDK acquisition.
Bootstrap, `flutter analyze` and `flutter test` were attempted and could not run.
Dart formatting and Flutter compilation/rendering are therefore unverified.
Direct Flutter dependencies are pinned, but the transitive package lock and
official native Android template cannot be generated here. The checked-in
bootstrap generates only platform files using Flutter 3.38.5 and installs the
debug-only local HTTP manifest before resolving packages. That remaining Stage 1
work must run on a suitably provisioned machine and be reviewed before merge.

No independent screen/asset source was imported from FYP1. Arial is declared as
specified but has no bundled asset; native/web availability/licensing is still
unverified. Production font and accessible rendering claims are not made.

## Actual checks and outcomes

| Check | Result |
| --- | --- |
| Python dependency installation | PASS: frozen uv lock resolved/installed on Python 3.12.14 |
| Firebase tooling installation | PASS: Firebase CLI 15.34.1 on Node 24.19.0; Java 21 available |
| Ruff formatting / lint | PASS on backend and repository-check script |
| Strict mypy | PASS on all nine Python source files; narrow vendor-SDK typing exceptions are documented inline |
| Foundation tests | PASS: 25 tests including wrong-project Firebase token rejection; two emulator tests excluded from this unit run |
| Auth-only emulator integration | PASS: one real-emulator test for sign-in token, fresh role lookup, unsupported Both role and disabled-account rejection |
| Auth fixtures | PASS: script ran against Auth emulator, generated ignored credentials and shut down cleanly |
| Live localhost API | PASS: HTTP health 200 and unauthenticated `/me` 401 on port 8000 |
| Full emulator suite | BLOCKED before tests: Firestore JAR download denied at `storage.googleapis.com` |
| RTDB standalone startup | BLOCKED: RTDB JAR download denied at the same host |
| Firestore/RTDB connectivity and denial integration | NOT EXECUTED; no success inferred from configuration or closed ports |
| Flutter dependency resolution / native Android generation | BLOCKED: Flutter SDK absent and download denied |
| Flutter/Dart formatting, analysis and five tests | NOT EXECUTED; attempted Flutter commands report command not found |
| Android device/build execution | NOT EXECUTED: SDK/toolchain/device unavailable in this workspace |
| Repository links / secret-pattern / Git whitespace checks | PASS before publication; no real credentials or emulator exports selected |

Python tests emit a Starlette deprecation warning about its current `httpx`
TestClient adapter; assertions pass. Firebase CLI's optional MOTD/config fetch
also warns under restricted networking, without preventing Auth emulator tests.
An initial simultaneous diagnostic emulator invocation hit the shared hub port;
the RTDB check was rerun alone and reached the actual blocked artifact download.
Do not run multiple emulator suites on the same configured ports concurrently.

## Scope and documentation reconciliation

The Stage 0 verification record is retained as historical evidence. README,
AGENTS, development plan and relevant specs now distinguish the authorized Stage
1 implementation from proposed later behavior. `.env.example` now includes only
backend fields actually accepted by typed settings. Flutter compile-time
configuration is separate and described in [local development](LOCAL_DEVELOPMENT.md).
Production/Staging values fail closed rather than selecting unimplemented cloud
adapters. Tests live within each language project instead of an empty top-level
test directory. CI is described as a future check-only proposal; no workflow or
deployment automation is enabled.

Financial/tenancy/control/AI policies in OPEN_ISSUES remain unresolved. Current
Auth role fixtures are a local test-provisioning mechanism, not approval of
production signup/role changes. Deny-all scope checks do not claim working tenancy
revocation or live-stream membership grants. Firebase Admin bypasses client rules;
future Services must enforce scope regardless of rules.

There are no real top-ups, ledger postings, transfers, tariffs, billing scheduler,
device ingestion, physical switching, AI models or cloud deployments. FYP1 is
unchanged and no history/source architecture is imported. Stage 2 is not started.
No merge is authorized; SDK/data-emulator validation remains a review blocker.

## Created and changed files

The following 59 files are added (`A`) or modified (`M`). Installed
dependencies, generated credentials, emulator logs and exports are excluded.

```text
M .env.example
M .gitignore
A .node-version
A .python-version
M AGENTS.md
M README.md
A apps/flutter/.flutter-version
A apps/flutter/analysis_options.yaml
A apps/flutter/config/development.android.json
A apps/flutter/config/development.web.json
A apps/flutter/lib/app.dart
A apps/flutter/lib/auth/firebase_identity_gateway.dart
A apps/flutter/lib/auth/identity_boundary.dart
A apps/flutter/lib/auth/identity_gateway.dart
A apps/flutter/lib/core/api_client.dart
A apps/flutter/lib/core/environment.dart
A apps/flutter/lib/design/states.dart
A apps/flutter/lib/design/theme.dart
A apps/flutter/lib/main.dart
A apps/flutter/platform_templates/AndroidManifest.debug.xml
A apps/flutter/platform_templates/eazy_local_network.xml
A apps/flutter/pubspec.yaml
A apps/flutter/test/foundation_test.dart
A apps/flutter/web/index.html
A backend/pyproject.toml
A backend/scripts/seed_emulator.py
A backend/src/eazy/__init__.py
A backend/src/eazy/api.py
A backend/src/eazy/config.py
A backend/src/eazy/domain.py
A backend/src/eazy/firebase_identity.py
A backend/src/eazy/logging.py
A backend/src/eazy/main.py
A backend/src/eazy/repositories.py
A backend/src/eazy/services.py
A backend/tests/conftest.py
A backend/tests/test_emulators.py
A backend/tests/test_foundation.py
A backend/uv.lock
M docs/API_CONTRACT.md
M docs/DATABASE_SCHEMA.md
M docs/DECISION_LOG.md
M docs/DESIGN_SYSTEM.md
M docs/DEVELOPMENT_PLAN.md
M docs/FRONTEND_SCREEN_FLOW.md
A docs/LOCAL_DEVELOPMENT.md
M docs/OPEN_ISSUES.md
M docs/PERMISSIONS_AND_TENANCY.md
M docs/PRODUCT_REQUIREMENTS.md
A docs/STAGE_1_REPORT.md
M docs/SYSTEM_ARCHITECTURE.md
M docs/TEST_PLAN.md
A firebase/database.rules.json
A firebase/firebase.json
A firebase/firestore.rules
A package-lock.json
A package.json
A scripts/bootstrap_flutter.sh
A scripts/check_repository.py
```
