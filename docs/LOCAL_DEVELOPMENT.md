# EaZy local development

**V2.0 local development:** the locked toolchain below remains applicable.
Use the [V2 demo runbook](v2/DEMO_RUNBOOK.md) for genuine emulators, simulated
financial posting and current Flutter workflows. Use the separate
[Spark runbook](v2/SPARK_PRESENTATION_RUNBOOK.md) for the configured real
Firebase Staging profile. Earlier stage-specific statements below are historical;
see [current validation](v2/CURRENT_STATUS.md) for Windows, Android and CI.

Stage 3 telemetry/simulation/aggregation is authorized; financial, physical hardware,
AI and cloud deployment remain outside scope. All commands below run from the repository root unless a `cd` is shown.
The project stays PRIVATE. Node.js runs Firebase CLI tooling only.

## Prerequisites and locked dependencies

- Python 3.12 (tested 3.12.14) and uv (tested 0.12.23).
- Node.js 22 or 24 (tested 24.19.0) and npm; Firebase CLI 15.34.1 is pinned in
  [package.json](../package.json) and [package-lock.json](../package-lock.json).
- Java 21 for the Firestore/RTDB emulators.
- Flutter 3.47.8, Dart 3.13.7, Chrome for Web and Android SDK/emulator for Android.
  The Flutter SDK pin is in [the app](../apps/flutter/.flutter-version).
- First-time downloads require access to official package registries and
  `storage.googleapis.com`. This execution environment blocks that host, so the
  local full-suite and Flutter execution remain blocked; the authorized GitHub
  runner supplies alternative runtime validation. See the
  [actual results](STAGE_1_REPORT.md).

Python dependencies are resolved in [uv.lock](../backend/uv.lock). Use frozen
installation; update locks deliberately. Flutter direct dependency versions are
pinned; maintain [pubspec.lock](../apps/flutter/pubspec.lock) with the pinned
Flutter 3.47.8 SDK, preserving compatible package versions during SDK upgrades.
Both bootstrap scripts enforce the existing lock; dependency updates are deliberate.
See the [Flutter 3.47.8 upgrade report](FLUTTER_3_47_8_UPGRADE.md) for SDK provenance,
the six required transitive dependency changes and actual validation evidence.

```bash
uv sync --project backend --frozen
npm ci --ignore-scripts --no-audit --no-fund
cp .env.example .env
bash scripts/bootstrap_flutter.sh
```

The root `.env` is backend-only and ignored. Its [example](../.env.example) contains
local defaults, not secrets. Flutter uses the checked-in development JSON files
through `--dart-define-from-file`; changing `.env` does not configure Flutter.

The Flutter bootstrap uses the pinned SDK's official Android template in a
temporary directory, copies only native Android files, installs a debug-only
loopback HTTP policy and runs `flutter pub get`. It preserves EaZy Dart/test/web
sources. The reviewed official Android template and real package lock are now
included; an existing native project is preserved. Local SDK execution is still
blocked, while CI supplies actual analysis/tests/build evidence. No application-
specific native business logic is added.

The existing native project retains Gradle 8.14 (`-all` distribution), Android Gradle
Plugin 8.11.1 and Kotlin 2.2.20. Java/Kotlin language targets are 17; the documented
JDK 21 is used to run Gradle and Firebase emulators. Follow Flutter's generated
ignore rules: SDK-injected `gradlew`, `gradlew.bat`, wrapper JAR, plugin registrant,
`local.properties`, IDE metadata and caches are not committed. Flutter bootstrap/
build commands supply the wrappers; avoid invoking bare Gradle before that setup.
The application ID is a development placeholder, release signing is not configured
for production, and generated launcher icons are Flutter's development placeholders.
Use debug/local commands only; no release or deployment is authorized.

These Android build-tool versions meet Flutter 3.47.8's supported minimums. The
SDK warns that future Flutter releases will require newer Gradle/AGP/Kotlin;
this isolated upgrade retains the compatible versions. The SDK-generated
`android.builtInKotlin=false` and `android.newDsl=false` settings preserve the
existing Kotlin plugin and Android DSL. The full Android debug build is covered
by the linked upgrade report and PR evidence.

## Start and stop Firebase

In terminal 1:

```bash
npm run emulators
```

This explicitly selects `demo-eazy-local` and
[the local configuration](../firebase/firebase.json), starting Auth at
`127.0.0.1:9099`, Firestore at `127.0.0.1:8081` and RTDB at `127.0.0.1:9000`.
Hub/logging ports are 4400/4500; UI is disabled. Firestore and RTDB deny all client
reads/writes, including authenticated clients. Business records are accessed only by the authenticated backend; the Admin
Firestore adapter must enforce current ownership/tenancy in every transaction. Auth emulator exposes local administration, so it is loopback-only and
must never be exposed to an untrusted network. No `firebase login` or service
account is needed. Do not run deploy commands.

RTDB explicitly binds `database.rules.json` to instance/namespace
`demo-eazy-local`, matching the Flutter database URL and REST test `ns` parameter.
The CLI's object-form configuration otherwise targets `demo-eazy-local-default-rtdb`;
using that form with the app's namespace left the intended namespace unprotected
in the first real-emulator test. Keep this alignment explicit. Unconfigured
emulator namespaces are outside this app's configuration; this local emulator
configuration is not a production access policy.

Stop with Ctrl+C in that terminal. No exports/imports are configured; data is
ephemeral and test identities must be re-created on restart. `emulators:exec`
test commands automatically shut down the processes on completion/failure.

## Start and stop FastAPI

In terminal 2:

```bash
uv run --project backend uvicorn eazy.main:create_app --factory \
  --host 127.0.0.1 --port 8000 --no-access-log
```

Stop with Ctrl+C. Access logs are disabled because they may include query values;
EaZy logs allowlisted JSON events without tokens, bodies or query strings.

```bash
curl http://127.0.0.1:8000/api/v1/health
curl -i http://127.0.0.1:8000/api/v1/me
```

Health is liveness only, even if emulators are stopped. The second request must
return 401 without a Firebase ID token. OpenAPI is available at
[localhost docs](http://127.0.0.1:8000/docs) while the API runs. Implemented management routes are listed in [the API contract](API_CONTRACT.md).
`POST /api/v1/auth/verify` accepts a diagnostic
`platform` of `OWNER_WEB`, `TENANT_ANDROID` or `OWNER_ANDROID`; it never selects or
changes a role. It uses the same Bearer-token verification as `/me`.

## Create local development identities

With Auth emulator running:

```bash
uv run --project backend python backend/scripts/seed_emulator.py
```

The script creates/reset fixed `.test` accounts `local-owner`, `local-tenant` and
`local-unassigned` through the Auth emulator. It sets server-controlled
`eazy_role` claims for Owner/Tenant and no role for the unassigned rejection case.
It generates random passwords into ignored `.local-data/auth-identities.json`
with owner-only file permissions; no passwords are committed or printed. Reruns
reset the passwords. Read that local file privately to sign in through the Flutter
development form. Do not paste tokens/passwords into issues, logs or screenshots.

These fixtures are not production signup, tenancy provisioning or a protected
financial verifier. The API verifies the Firebase ID token, checks disabled/
revoked status and reads the current role from Auth instead of trusting old token
role claims. Resource authorization reads current Firestore ownership and tenancy in the same
transaction as the protected operation. Auth fixtures alone grant no property
access; an Owner must approve explicit Tenant scopes.

## Run Flutter Web

After bootstrap succeeds, in terminal 3:

```bash
cd apps/flutter
flutter run -d chrome --web-hostname localhost --web-port 8080 \
  --dart-define-from-file=config/development.web.json
```

Open [EaZy local Web](http://localhost:8080). CORS permits this exact local origin.
Use `q` in the Flutter terminal to stop. The shell checks API liveness, supports
emulator sign-in and opens the management workspace under Identity after backend role verification.
The Foundation tab retains Stage 1 diagnostics. Planned financial/control routes
remain labelled “Not yet implemented”.
Web Auth persistence and Firestore offline persistence are disabled in this slice.

## Run Flutter Android

Start an Android emulator using Android Studio, then:

```bash
cd apps/flutter
flutter devices
flutter run -d <android-device-id> \
  --dart-define-from-file=config/development.android.json
```

Android's `10.0.2.2` maps to the host machine loopback. The generated debug manifest
permits local HTTP only to localhost, 127.0.0.1 and 10.0.2.2. No release/cloud
network configuration is authorized. Tenant Android is the initial target; Owner
Android remains planned and the shared foundation does not claim business parity.
Physical-device USB testing requires explicit `adb reverse` mappings for ports
8000/9099/8081/9000 and localhost Dart defines; it has not been validated here.

## Automated checks

```bash
uv run --project backend ruff format --check backend simulator scripts/check_repository.py
uv run --project backend ruff check backend simulator scripts/check_repository.py
uv run --project backend mypy --config-file backend/pyproject.toml backend/src simulator
uv run --project backend pytest -c backend/pyproject.toml backend/tests -m 'not emulator'
npm run test:auth
npm run test:emulators
python scripts/check_repository.py
git diff --check
```

`test:auth` starts only Auth and runs real-token identity checks. `test:emulators`
starts all three and additionally checks anonymous/authenticated Firestore and
RTDB denials. Default-deny service tests cannot pass merely because a port is
closed: they require the service's actual HTTP denial. Do not report a blocked
startup or a skipped integration check as passing.

```bash
cd apps/flutter
dart format --output=none --set-exit-if-changed lib test
flutter analyze
flutter test
```

Widget tests use explicitly injected test interfaces; the running application
uses Firebase identity. No hardcoded application users or financial/control
simulation is enabled.

Before committing, review `git status --short` and `git diff --cached --check`.
Use this feature branch and a reviewable PR; do not merge until review and the
Stage 3 checks and review are complete.

## Environment and future boundary

Backend accepts only Development/Test, `demo-` project IDs and loopback emulator
addresses. Flutter accepts only Development/Test, `demo-eazy-local` and explicitly
local URLs (Android emulator alias included). Changing to Staging/Production,
cloud addresses or disabling emulators fails closed; there is no fallback.
Future cloud adapters/configurations need a later approved stage and separate
identities/projects. No service-account JSON, real API key, FCM delivery, tariff
calculation, financial posting, device ingestion/control, AI or deploy job is added.
Arial remains declared without a bundled font; platform availability/licensing
and visual review on Windows/physical Android remain unresolved.

## Windows PowerShell setup

Use Windows PowerShell 5.1 or PowerShell 7, Git, Python 3.12, uv, Node.js 22/24,
Java 21, Flutter **3.47.8** (including Dart **3.13.7**) and Chrome. Download this
exact SDK from the [official Flutter SDK archive](https://docs.flutter.dev/install/archive),
extract it to a user-writable directory such as `C:\src\flutter`, and add its
`bin` directory to your user PATH. Verify both versions with `flutter --version`;
avoid a floating `flutter upgrade` when reproducing this checkout. For Android, install
Android Studio, its SDK/command-line tools and an emulator; accept SDK licenses
with `flutter doctor --android-licenses`. Ensure `flutter`, `uv`, `node`, `npm`
and `java` are on PATH; Windows may require a new terminal after installation.
Use a normal user-owned checkout and enable Windows Developer Mode if Flutter
requests symlink support. `flutter doctor -v` reports missing platform components.
No Bash, WSL, real Firebase project, Firebase login or service-account file is
required by this workflow.

From the repository root (substitute your own checkout directory):

For a new Windows checkout, authenticate GitHub through Git Credential Manager
or your existing Git setup, then clone the private repository first:

```powershell
git clone https://github.com/Thngyh/EaZy.git C:\src\EaZy
```

```powershell
Set-Location C:\src\EaZy
git switch main
uv python install (Get-Content .python-version)
uv sync --project backend --frozen
npm ci --ignore-scripts --no-audit --no-fund
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
.\scripts\bootstrap_flutter.ps1
```

The Windows setup uses uv's managed CPython build to install the exact
`.python-version` pin, including security releases unavailable through
`actions/setup-python` on Windows. This does not change the project's Python version.

The backend declares `tzdata` as a Windows runtime dependency. Python's `zoneinfo`
uses this packaged IANA database when Windows has no system timezone database;
the application keeps using `Asia/Kuala_Lumpur`. After pulling the fix (or
checking out its review branch), rerun `uv sync --project backend --frozen` in an
existing checkout. This installs the locked dependency without an unpinned
manual `pip install` or a timezone/business-rule workaround.

To verify backend timezone initialization before starting the services:

```powershell
uv run --project backend --frozen python backend/tests/test_timezone.py
```

On Windows this regression runs a fresh Python process with system timezone
lookup disabled, constructs the application, and checks the Malaysian UTC+08:00
conversion and daily usage boundary. It requires no running Firebase emulators.
CI also runs it after a production-only `--no-dev` locked install on a genuine
Windows runner, followed by the Python unit suite. The existing Ubuntu Firebase
Emulator and Flutter checks remain enabled.

The [PowerShell bootstrap](../scripts/bootstrap_flutter.ps1) checks the genuine SDK
version, fails on each failed native command, generates official Android files
only when absent, preserves EaZy Dart sources, installs the same debug-only
loopback HTTP overlay as Bash, and resolves dependencies. Existing lockfiles are
enforced rather than silently rewritten. It restores the working directory and
cleans only its own temporary directory on failure. If execution policy blocks
this reviewed local script, use a process-only invocation, without changing the
machine's execution policy:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\bootstrap_flutter.ps1
```

Open separate PowerShell terminals at the repository root:

```powershell
# Terminal 1
npm run emulators
```

```powershell
# Terminal 2
uv run --project backend uvicorn eazy.main:create_app --factory --host 127.0.0.1 --port 8000 --no-access-log
```

```powershell
# Terminal 3: seed only local test identities, then start Web
uv run --project backend python backend/scripts/seed_emulator.py
Set-Location apps\flutter
flutter run -d chrome --web-hostname localhost --web-port 8080 --dart-define-from-file=config/development.web.json
```

For Android, start an Android emulator in Android Studio, then:

```powershell
Set-Location C:\src\EaZy\apps\flutter
flutter devices
# Replace emulator-5554 with the ID listed above.
flutter run -d emulator-5554 --dart-define-from-file=config/development.android.json
```

Use `Invoke-RestMethod http://127.0.0.1:8000/api/v1/health` for liveness. Use
`curl.exe -i http://127.0.0.1:8000/api/v1/me` to inspect the expected unauthenticated
401; `curl.exe` avoids Windows PowerShell's `curl` alias. Stop emulators/API with
Ctrl+C; stop Flutter with `q`. Do not run multiple emulator suites on the same
ports. Test passwords are generated, never committed. POSIX mode 0600 is enforced
on Linux/macOS; Windows uses the checkout user's inherited NTFS ACLs, so keep
`.local-data` in a private, unshared folder. The mode value is not a Windows ACL
guarantee.

Checks from the repository root:

```powershell
uv run --project backend ruff format --check backend simulator scripts/check_repository.py
uv run --project backend ruff check backend simulator scripts/check_repository.py
uv run --project backend mypy --config-file backend/pyproject.toml backend/src simulator
uv run --project backend pytest -c backend/pyproject.toml backend/tests -m 'not emulator'
npm run test:emulators
python scripts/check_repository.py
Set-Location apps\flutter
dart format --output=none --set-exit-if-changed lib test
flutter analyze
flutter test
flutter build web --dart-define-from-file=config/development.web.json
flutter build apk --debug --dart-define-from-file=config/development.android.json
```

CI is configured to run the PowerShell bootstrap on Linux with a genuine SDK; this does not
substitute for a Windows desktop execution result. Actual results and remaining
platform limitations are tracked in [the Stage 2 report](STAGE_2_REPORT.md).

## Pull-request validation proposal

The [validation workflow](../.github/workflows/validate.yml) is restricted to
same-repository pull requests and relevant source/configuration changes. One
Ubuntu job has a 20-minute timeout, read-only contents permission, no persisted
checkout credential, no application secrets, no deployment and no auto-merge.
New pushes cancel obsolete runs. Action revisions are pinned; caches are disabled
and small generated-source artifacts expire after one day. Documentation-only
updates do not rerun the expensive SDK setup. A private repository may consume
included or billable Actions minutes/storage; account budget and Actions settings
are not readable through the available connector, so no free-run claim is made.

CI attempts Python checks, real Auth/Firestore/RTDB denial tests, genuine SDK
bootstrap through PowerShell and Bash, Dart format enforcement, Flutter analysis/
tests/Web build and Android debug build where an SDK exists. Generated Android
source, genuine lockfile and canonical Dart formatting are exported for review
before committing. A download/startup failure fails the job; tests cannot pass
because services are absent. See the report for whether a run actually started
and completed; the workflow's presence alone is not execution evidence.

## Stage 2 reproducible local exercise

Start all emulators and the API before business operations. In an additional
terminal at the root (Bash and PowerShell use the same command):

```text
uv run --project backend python backend/scripts/seed_devices.py --owner-uid local-owner --name "Local Core A"
uv run --project backend python backend/scripts/seed_devices.py --owner-uid local-owner --name "Local Core B"
```

This operator-only script verifies the current Owner role in the Auth emulator,
uses deterministic local device IDs and writes `LOCAL_TEST_ONLY`,
`control_capable=false` identities. It creates no credentials, readings or
hardware claims. It is not a public registration endpoint or third app role.
Reruns preserve existing device identities and assignments. Production hardware
provisioning remains blocked on a reviewed credential/ownership policy.

1. Sign in as the seeded Owner in Flutter's Identity tab; create a property,
   units and freely named monitoring points. `prepaid_enabled` is configuration
   only; no wallet is created. Assign/replace a provisioned logical device.
2. Create an invitation; copy the raw code shown once. It expires in 24 hours by
   default and can be revoked. Do not put it in logs or Git.
3. Sign out and sign in as Tenant (or use another browser session). Submit the
   invitation. Verify PENDING status and no property access.
4. Sign in as Owner and approve the request with each unit/point explicitly
   selected. Empty selections grant property metadata only; a unit grants no
   implicit monitoring scope. Refresh the Tenant's property list after approval.
5. End tenancy as Owner. Every subsequent Tenant resource request is denied even
   using the same token. Open workspace/detail screens refresh every 30 seconds
   and expose Refresh; backend revocation does not depend on polling. Previously
   displayed information cannot be erased from a user's memory or screenshots.

Owner property/unit tenant lists show UID references, not another account's email,
password or private wallet data. Completed join-request status remains visible to
its requester as minimal own-request evidence after termination; property, unit,
point, device and ended-tenancy records are no longer readable by that Tenant.
Emulator data is persistent across requests, not across a restart unless an
operator deliberately exports it to ignored local storage. No exports are checked
in or enabled automatically. See [Stage 2 report](STAGE_2_REPORT.md) for runtime
results and [schema](DATABASE_SCHEMA.md) for current collections.

## Stage 3 simulator and monitoring

Follow [telemetry policies and commands](STAGE_3_TELEMETRY.md) after assigning a
local logical device to an Owner point. Both Bash and PowerShell can invoke the
same single-line `uv run --project backend python -m simulator.run` commands.
The simulator invokes the real backend service/repository locally; it does not
send a Firebase user token to a device-ingestion endpoint. No HTTP injection
route exists. Use `--recover` to drain bounded pending projection intents after
RTDB failure/restart. RTDB is loopback administrative access only.

In Flutter open Identity → Property → Monitoring points → Point / device details
→ Live monitoring / usage. Use the seeded Tenant only after explicit point approval.
End the tenancy from the Owner workspace, then refresh/poll the same Tenant view;
all protected values/history must clear. Zero W and missing readings leave supply
UNKNOWN. Use the documented deterministic boundary fixtures/unit tests for
calendar transitions; do not backdate a new assignment to accept historical data.
Detailed 90-day eligibility is metadata only; no TTL/deletion command is enabled.


## Stage 4 financial simulation

Use the existing emulator startup and backend commands above. In your ignored
local `.env`, opt in with `EAZY_FINANCIAL_SIMULATION=true` and explicitly set
`EAZY_TEST_VERIFIER_UIDS=local-verifier` after running the Auth fixture seeder.
The seeder creates `local-verifier` with Owner application role, but its UID gains
verification authority only through this server setting. Sign in with the generated
fixture credentials from the ignored owner-readable file; never copy them into Git.
Restart the backend after configuration changes. Keep `demo-eazy-local` and
loopback emulator addresses; no real Firebase project is supported.

Open Wallets from the authenticated Owner/Tenant workspace. Request Personal or
Home test credit, then sign in as the distinct verifier at the explicit Web route
`/#/test-admin`. Approve/reject there, return to the requesting account, and refresh
the request/balance. For transfer validation, approve RM100.00 in Personal and make
an authorized transfer to a prepaid Home Wallet. Pending/rejected requests do not
change balances. The verifier cannot approve its own request.

Owner Home adjustments prompt for Firebase re-authentication and a reason. Passwords
go only to Firebase; current verified `auth_time` must be within five minutes.
See [wallet/API contracts and limits](STAGE_4_WALLETS.md) and
[actual validation evidence](STAGE_4_REPORT.md). Simulation is off in the committed
example settings. No bill deductions, automatic transfer or physical control occurs.
