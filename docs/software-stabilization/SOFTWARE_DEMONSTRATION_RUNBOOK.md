# Reproduce the software-only EaZy demonstration

2 December2026 (Asia/Kuala_Lumpur). Normal production Flutter UI and existing
FastAPI modules, synthetic demo emulators only. No hardware, cloud or real accounts.
Preserve a dirty checkout; use the reviewed new branch in an isolated directory.

## Frozen prerequisites and genuine build

Use Python3.12.14, Node from `.node-version`, pinned Firebase CLI15.34.1, Java21,
official cached Firestore/RTDB emulator jars, Flutter3.47.8/Dart3.13.7, Chromium and
an existing Playwright-enabled Python interpreter. Do not change lockfiles,
registries, TLS/proxy/trust or use synthetic SDK fixtures to bypass a blocker.

From root, create the ordinary frozen backend environment and CLI with the existing
project setup (`uv sync --project backend --frozen`; `npm ci --ignore-scripts
--no-audit --no-fund`). In this managed environment, an isolated equivalent Python
is `/tmp/eazy-software-stabilization-20261202/python-env/bin/python`; pinned CLI is
read-only `/workspace/EaZy/node_modules/.bin/firebase`. Substitute real paths for a
fresh checkout, never another worktree's source imports.

From `apps/flutter`:

```sh
flutter pub get --enforce-lockfile
flutter analyze --no-pub
flutter test --no-pub
flutter build web --release --no-pub --target=lib/main.dart --no-web-resources-cdn --dart-define=EAZY_ANALYSIS_ENABLED=true --dart-define=EAZY_CONTROL_DEMO_ENABLED=true --dart-define=EAZY_API_BASE_URL=http://localhost:18000/api/v1 --output=build/fyp2-analysis
```

This is a JS release build, not WASM acceptance or the separate Static Preview.
The existing font/WASM warnings are disclosed; no dependency upgrade suppresses them.
Startup now shows existing progress UI during the original Firebase bootstrap.
Invalid initialization remains fail-closed with a sanitized error, no automatic retry.

## Owned genuine browser cases

All commands below run from root. Each needs a **new** private `/tmp` evidence and
session directory. Run them sequentially: they own the same loopback ports.
`PYTHON` below means the actual frozen backend interpreter; `BROWSER_PYTHON` means
the existing interpreter with Playwright. Example managed values:

```sh
PYTHON=/tmp/eazy-software-stabilization-20261202/python-env/bin/python
BROWSER_PYTHON=/opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin/python
FIREBASE_CLI=/workspace/EaZy/node_modules/.bin/firebase
```

Actual property/room/point forms, logical assignment, invitation/exact approval,
manual simulated Wallet request/separate verifier/history, revocation and sessions:

```sh
"$PYTHON" scripts/emulator_session.py --state /tmp/eazy-core-session-unique --firebase-cli "$FIREBASE_CLI" -- "$PYTHON" backend/tools/software_browser_services.py --wallet-simulation --evidence-dir /tmp/eazy-core-evidence-unique --browser-python "$BROWSER_PYTHON"
```

The test explicitly holds the real Firebase SDK request, checks the visible
Loading UI/no premature workspace and then continues the genuine HTTPS request.
No response bytes/SDK implementation are substituted. The unchanged non-posting
seed runs first; only then does the trusted test adapter select approved Local
manual simulation and one disposable allowlisted Owner verifier. It is not a new
role or policy. Actual expected funding is10000sen, one balanced immutable ledger;
non-posting pilot data does not fund it. The temporary credentials stay private.

For the synthetic TLS pipeline and existing control/analysis/account workflows,
choose the appropriate existing journey, preserving the same full-feature build:

```sh
"$PYTHON" scripts/emulator_session.py --state /tmp/eazy-telemetry-session-unique --firebase-cli "$FIREBASE_CLI" -- "$PYTHON" backend/tools/telemetry_browser_services.py --analysis --control-demo --journey telemetry --evidence-dir /tmp/eazy-telemetry-evidence-unique --browser-python "$BROWSER_PYTHON"
```

Use another fresh pair of directories for each:

- `--journey control`: confirmed Stop/top-up/restore, same-key503 retry, safety,
  expiry and observation distinctions; physical supply remains UNKNOWN.
- `--journey analysis`: actual forecast/baselines, source-limited advice, insufficient
  history, evaluation/inbox/read state/mock delivery, refresh and revocation.
- `--journey accounts --prepaid-presentation`: original full fresh Owner/Tenant
  registration/immutable role intent/verification/worker onboarding/profile/password/
  session journeys, plus fixed85.00 credit and30/10 template presentations. No
  denominator/cycle/consumption/automatic-threshold financial rule is evaluated.

For original report/pricing/rule-history UI assertions with finance disabled:

```sh
"$PYTHON" scripts/emulator_session.py --state /tmp/eazy-reports-session-unique --firebase-cli "$FIREBASE_CLI" -- "$PYTHON" backend/tools/software_browser_services.py --journey reports --evidence-dir /tmp/eazy-reports-evidence-unique --browser-python "$BROWSER_PYTHON"
```

The report tool uses the normal localhost API, genuine Chromium and SDK. Its old
assertions are retained; the API base is configurable only for the owned Local
ports and rejects remote/userinfo/query/fragment destinations. It no longer needs
an unrelated browser CDP9223 session. No finance flag is accepted in report mode.
The original eight quality simulator scenarios run before the journey. STALE checks
wait for actual elapsed time and retain the original age/quality/supply assertions.

## Demonstration narrative

1. Explain emulators, synthetic/partial data, UNKNOWN physical supply, and separate
   Owner/Tenant authorization. Show progress while real SDK initialization is pending.
2. Create a property and room, then a prepaid-configured point. Creation/refresh
   keeps the selected tab; loading/denied states never show cached private rows.
3. Use existing trusted operator logical provisioning, then actual Owner assignment.
   No physical device is enrolled or driven by this test.
4. Generate the private invitation, join as Tenant, show denial while pending,
   approve explicit unit/point scope and confirm access only afterwards.
5. Show authenticated synthetic HTTPS telemetry, ACK/replay, accepted/projection
   and actual UI readings. Missing is unknown, offline/stale is not electricity Off.
6. Show approved manual Local Wallet funding/history separately from price preview
   and fictional control credit. Stop survives top-up, blocked restore stays safe,
   and no physical observation is fabricated.
7. Show Today/7-Day/Monthly per-point reports and partial estimated Custom-rate
   cost; rule detections and immutable history. No official TNB bill or product export.
8. Show controlled synthetic history, actual learned model and simpler baselines,
   honest insufficiency/coverage/date, source-limited advice and mock-only inbox.
9. End tenancy, demonstrate denied same-token old-point access, retained own Personal
   Wallet, cleared private UI and logout/login. No real user deletion is performed.

## Full regression and reproducible model

```sh
"$PYTHON" -m pytest -c backend/pyproject.toml backend/tests -m 'not emulator'
"$PYTHON" scripts/emulator_session.py --state /tmp/eazy-full-session-unique --firebase-cli "$FIREBASE_CLI" -- "$PYTHON" -m pytest -c backend/pyproject.toml backend/tests -m emulator --run-emulator --junitxml=/tmp/eazy-full-results-unique.xml
"$PYTHON" backend/tools/analysis_evaluation.py --output /tmp/eazy-model-evaluation-unique.json
```

Full suites include original retry budgets/security assertions and the same-app
financial-isolation regression with real emulators. A marker-only run or test
collection is not execution. Keep first failures, JUnit, screenshots and actual
pre-cleanup evidence; never replace a failed sample by running until green.

## Interactive preview, platform limits and teardown

For an interactive **non-posting** walkthrough, the preserved telemetry tool's
`--serve` mode is documented in the [original integrated runbook](../fyp-continuation/DEMO_RUNBOOK.md).
It starts only owned loopback services and stops on Ctrl-C; previews are offered
but not opened automatically. Manual simulated Wallet acceptance is the distinct
explicit core command above, not implicit finance authority in a non-posting mode.

Owned ports: Auth9099, backend Firestore18081, RTDB9000, hub14400/logging14500/
websocket19150, API18000, independent worker18002, TLS ingress18443 and Web8145.
Occupied listeners are rejected; TIME_WAIT uses the existing platform-safe check.
Never kill another service or publish emulator ports. A loopback URL is not a
public hosted URL. No shared browser/preview was opened for this gate.

Android debug APK compilation is independently checked in exact-head CI. This
Linux environment has no SDK/adb/emulator/KVM, so native execution is BLOCKED.
The user confirmed Windows/local Android resources; follow
[the native validation commands](WINDOWS_ANDROID_VALIDATION.md) and match the final
publication SHA. Those instructions are not execution evidence.
On that SDK-equipped machine, use the frozen normal Android
configuration; when API runs18000 override only its Local base to
`http://10.0.2.2:18000/api/v1`. Keep Auth9099/owned emulator configuration and do
not add production signing/credentials or register real Firebase apps. A browser
mobile viewport and successful APK never count as device verification.

Every harness tears down only its own services in finally; the wrapper discards
only owned synthetic emulator state. Save failure evidence before cleanup. Do not
run cleanup/deletion commands against a real project or copy private logins,
ID/refresh tokens, OOB codes, logs, bundles or evidence ZIPs into Git.
