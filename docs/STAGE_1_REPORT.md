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

The workspace still blocks the official Flutter download host with proxy HTTP
403. The authorized alternative is GitHub-hosted Ubuntu Actions. Its
[first run](https://github.com/Thngyh/EaZy/actions/runs/40189365489), on commit
`717cd34785dca09fd8d6002632587655144de8b9`, installed genuine Flutter 3.38.5 and
completed both bootstrap scripts, dependency resolution, analysis, five Flutter
tests, Web build and Android debug build. It failed the committed-format check
and one real RTDB security test. Those failures are retained below; no partial
run is called a successful overall validation.

Canonical formatter output and genuine generated files were imported after
review. The RTDB configuration is corrected to explicitly target the app's
namespace. A new regression check brings local unit tests to 26 passing tests;
strict typing/lint/format checks pass. The
[second CI run](https://github.com/Thngyh/EaZy/actions/runs/40190627031), on code
commit `c879a6450c66af60143df9832f94079560d18c78`, completed successfully: all
requested automated validation, including both database security matrices and
both platform builds, passed. The final follow-up commit changes documentation
only; application, configuration, workflow and test blobs remain exactly those
validated by that successful run. No redundant SDK run is triggered for the
documentation-only evidence update. Nothing is merged, deployed or advanced to
Stage 2.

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
  passwords in ignored `.local-data/auth-identities.json`; POSIX mode is 0600 and
  Windows inherits the user's private-folder ACLs. It implements no production
  provisioning or financial administrator.
- Python dependency lock, reproducible commands and a dependency-free repository
  check for local Markdown links, selected-file secrets and environment-file guards.

## Flutter foundation and genuine generated files

Flutter/Dart sources include emulator-first bootstrap, shared verified yellow/
white Material 3 theme, responsive foundation/identity/planned navigation,
Firebase identity interface/adapter, environment-validated API client, local
sign-in boundary, loading/empty/error states and five smoke/unit/widget tests.
Later features are explicitly unimplemented and have no mock financial/control
actions. Owner Web and Tenant Android are the initial targets; Owner Android
remains planned.

Flutter remains absent locally; no installation or local execution is invented.
The GitHub runner provided the genuine SDK and generated a real `pubspec.lock`
with 45 packages plus official Android project files. Artifact `12597369035`,
`stage1-generated-40189365489-1`, had ZIP SHA256
`e3bc01d54cf42c6814a24d49499b8c1b0ef9e7771eaa84779c50248aecfa36f0`.
The reviewed output supplies source and lockfiles, not a rehosted SDK or emulator.

Review confirmed Gradle 8.14, Android Gradle Plugin 8.11.1, Kotlin 2.2.20,
Java/Kotlin target 17, development app ID `my.eazy.fyp2.eazy`, standard Flutter
embedding and only the local debug HTTP overlay. Launcher label is corrected to
`EaZy`; generated Flutter icons remain development placeholders. SDK-injected
Gradle scripts/JAR, plugin registrant, IDE metadata, local paths, caches, signing
keys and build outputs are excluded. Flutter supplies wrappers during bootstrap/
build. Release signing remains an official-template placeholder, not production
signing. Both bootstrap scripts enforce an existing lockfile.

All 16 verified theme tokens and missing component settings were restored from
FYP1 blob `1e66bc1871d4f93e27d959d156121473a610eb0c`: status colors, secondary ink,
muted surface, light scheme, surface tints, input borders, navigation selected/
unselected label style, filled/outlined buttons and divider. No business logic is
copied and no UI redesign is introduced.

No independent screen/asset source was imported from FYP1. Arial is declared as
specified but has no bundled asset; native/web availability/licensing is still
unverified. Production font and accessible rendering claims are not made.

## Actual checks and outcomes

| Check | Result |
| --- | --- |
| Python dependency installation | PASS: frozen uv lock resolved/installed on Python 3.12.14 |
| Firebase tooling installation | PASS: Firebase CLI 15.34.1 on Node 24.19.0; Java 21 available |
| Ruff formatting / lint | PASS locally and in CI on backend and repository-check script |
| Strict mypy | PASS on all nine Python source files; narrow vendor-SDK typing exceptions are documented inline |
| Foundation tests | PASS: 26 locally and in successful CI, including namespace regression; two emulator tests deliberately excluded from unit invocation and run separately |
| Auth-only emulator integration | PASS: one real-emulator test for sign-in token, fresh role lookup, unsupported Both role and disabled-account rejection |
| Auth fixtures | Original Stage 1 PASS retained: script generated ignored credentials against real Auth emulator; not counted as a newly repeated fixture-seed check |
| Live localhost API | Original Stage 1 network smoke PASS retained: health 200 and unauthenticated `/me` 401; current health/rejection behavior also covered by repeated unit tests |
| Full emulator suite | PASS on successful CI: Auth, Firestore and RTDB start; 2 integration tests pass, with 26 unit tests excluded from integration invocation; local JAR download remains BLOCKED |
| Firestore read/write denials | PASS: authenticated and unauthenticated GET/PATCH requests return actual PERMISSION_DENIED against running emulator |
| RTDB read/write denials | PASS after explicit namespace binding: authenticated and unauthenticated GET/PUT requests return permission-denied responses against running emulator; initial HTTP 200 failure is preserved in history |
| Flutter dependency resolution / native Android generation | PASS on GitHub runner; genuine lock/template reviewed and imported |
| PowerShell bootstrap | PASS on GitHub Ubuntu with genuine SDK; local PowerShell 7.4.7 parser and missing-SDK rejection PASS; native Windows desktop execution not performed |
| Dart formatting | PASS on committed rerun: 10 files, 0 changed; clean Git diff check. Initial formatting failure fixed using genuine SDK formatter output |
| Flutter analysis / five tests | PASS on both GitHub runs; successful rerun reports no analysis issues and 5 passed tests |
| Flutter Web build | PASS on both GitHub runs, local configuration only |
| Android debug build | PASS on both GitHub runs, including committed official native files and EaZy launcher label; no physical-device/Windows desktop execution |
| Workflow validation | PASS: actionlint 1.7.7; pinned actions and read-only contents permission |
| Repository links / secret-pattern / Git whitespace checks | PASS before publication; no real credentials or emulator exports selected |

New follow-up runtime execution is the two linked GitHub runs, local Python/
Auth regression checks and PowerShell parser/missing-SDK guard checks. There are
no remaining failed checks in the successful code-validation run. Unexecuted or
blocked items remain explicit: local Flutter/full database-emulator downloads,
native Windows desktop execution, physical-device/live UI sign-in smoke tests
and full visual/font/accessibility validation. Build and widget success are not
claims that those manual end-to-end checks ran.

The RTDB failure was a real namespace mismatch: object-form Firebase CLI config
applied deny rules to `demo-eazy-local-default-rtdb`, while Flutter and REST clients
used `demo-eazy-local`. The corrected array-form config explicitly binds the rules
to `demo-eazy-local`. The test still requires actual permission-denied responses
and verifies its authenticated identity first. A failed download/startup remains
a failed test run, never a security pass. Test fixture repr now hides ID tokens.

Non-failing warnings: Starlette's `httpx` TestClient deprecation, restricted local
Firebase MOTD fetch, upstream tooling deprecations and a Web icon-font tree-shaking
warning. No real credentials are supplied. Do not run emulator suites concurrently
on the same ports.

The successful runner also warned about low disk space (70 MB remaining near the
end) and Node-20-targeted action revisions being forced onto Node 24. The job and
Android build completed successfully. These are recorded CI maintenance limits;
no runner upgrade, extra paid capacity or unrelated action-version change was
silently introduced to suppress them.

## Windows and validation-only Actions

[PowerShell bootstrap and full Windows instructions](LOCAL_DEVELOPMENT.md) cover
prerequisites, setup, API/emulator/Web/Android startup, shutdown and tests. It uses
PowerShell 5.1-compatible syntax; real execution evidence is PowerShell on Linux,
not a claimed Windows desktop test. POSIX credentials use mode 0600; Windows
inherits the user's NTFS ACLs and requires a private checkout folder.

The PR workflow uses one standard Ubuntu job with a 20-minute timeout, same-repo
source-change filters, cancellation of obsolete runs and `contents: read` only.
It has no production credentials, deployment, payments, device control or merge
automation. Caches are disabled; small source artifacts expire in one day. The
two runs took about 10 minutes 17 seconds and 10 minutes 33 seconds (about 20 minutes
50 seconds combined observed elapsed time, not an invoice calculation).
Private-repository included minutes,
billing and settings are not readable through the connector; actual invoice cost
cannot be verified. No spending setting, runner plan or repository visibility is
changed. Documentation-only result updates do not trigger redundant SDK builds.

## Scope and documentation reconciliation

The Stage 0 verification record is retained as historical evidence. README,
AGENTS, development plan and relevant specs now distinguish the authorized Stage
1 implementation from proposed later behavior. `.env.example` now includes only
backend fields actually accepted by typed settings. Flutter compile-time
configuration is separate and described in [local development](LOCAL_DEVELOPMENT.md).
Production/Staging values fail closed rather than selecting unimplemented cloud
adapters. Tests live within each language project instead of an empty top-level
test directory. The user's review follow-up authorizes the implemented PR-only
workflow; the earlier CI-proposal-only status is superseded. No deployment or
automated merge is enabled.

Financial/tenancy/control/AI policies in OPEN_ISSUES remain unresolved. Current
Auth role fixtures are a local test-provisioning mechanism, not approval of
production signup/role changes. Deny-all scope checks do not claim working tenancy
revocation or live-stream membership grants. Firebase Admin bypasses client rules;
future Services must enforce scope regardless of rules.

There are no real top-ups, ledger postings, transfers, tariffs, billing scheduler,
device ingestion, physical switching, AI models or cloud deployments. FYP1 is
unchanged and no history/source architecture is imported. Stage 2 is not started.
## Remaining merge blockers and limitations

The original automated blockers are resolved: the genuine lock/native output is
committed, formatting is clean, the corrected full-emulator matrix passes, and
Flutter analysis/tests/Web/Android debug builds pass. The branch is ready for the
user's Stage 1 review; **merge remains blocked on explicit review/approval** and
PR #1 remains a draft. No merge or Stage 2 is authorized by a green CI run.

Windows desktop/live-device execution, live Flutter sign-in, Arial availability/
licensing and full visual/accessibility verification remain unexecuted manual
checks. CI disk headroom and upstream action/runtime warnings remain maintenance
limitations. They are not described as failing automated checks or production
readiness. All later business modules and cloud deployment remain outside scope.

## Created and changed files

The complete change manifest against main contains 82 files. `A` means added; `M` means modified. Generated caches, wrappers, credentials and build outputs are excluded.

```text
M .env.example
A .github/workflows/validate.yml
M .gitignore
A .node-version
A .python-version
M AGENTS.md
M README.md
A apps/flutter/.flutter-version
A apps/flutter/analysis_options.yaml
A apps/flutter/android/.gitignore
A apps/flutter/android/app/build.gradle.kts
A apps/flutter/android/app/src/debug/AndroidManifest.xml
A apps/flutter/android/app/src/debug/res/xml/eazy_local_network.xml
A apps/flutter/android/app/src/main/AndroidManifest.xml
A apps/flutter/android/app/src/main/kotlin/my/eazy/fyp2/eazy/MainActivity.kt
A apps/flutter/android/app/src/main/res/drawable-v21/launch_background.xml
A apps/flutter/android/app/src/main/res/drawable/launch_background.xml
A apps/flutter/android/app/src/main/res/mipmap-hdpi/ic_launcher.png
A apps/flutter/android/app/src/main/res/mipmap-mdpi/ic_launcher.png
A apps/flutter/android/app/src/main/res/mipmap-xhdpi/ic_launcher.png
A apps/flutter/android/app/src/main/res/mipmap-xxhdpi/ic_launcher.png
A apps/flutter/android/app/src/main/res/mipmap-xxxhdpi/ic_launcher.png
A apps/flutter/android/app/src/main/res/values-night/styles.xml
A apps/flutter/android/app/src/main/res/values/styles.xml
A apps/flutter/android/app/src/profile/AndroidManifest.xml
A apps/flutter/android/build.gradle.kts
A apps/flutter/android/gradle.properties
A apps/flutter/android/gradle/wrapper/gradle-wrapper.properties
A apps/flutter/android/settings.gradle.kts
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
A apps/flutter/pubspec.lock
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
A scripts/bootstrap_flutter.ps1
A scripts/bootstrap_flutter.sh
A scripts/check_repository.py
```
