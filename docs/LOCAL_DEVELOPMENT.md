# Stage 1 local development

Stage 1 is authorized; later business modules and cloud deployment remain outside
scope. All commands below run from the repository root unless a `cd` is shown.
The project stays PRIVATE. Node.js runs Firebase CLI tooling only.

## Prerequisites and locked dependencies

- Python 3.12 (tested 3.12.14) and uv (tested 0.12.23).
- Node.js 22 or 24 (tested 24.19.0) and npm; Firebase CLI 15.34.1 is pinned in
  [package.json](../package.json) and [package-lock.json](../package-lock.json).
- Java 21 for the Firestore/RTDB emulators.
- Flutter 3.38.5, Dart 3.10.x, Chrome for Web and Android SDK/emulator for Android.
  The Flutter SDK pin is in [the app](../apps/flutter/.flutter-version).
- First-time downloads require access to official package registries and
  `storage.googleapis.com`. This execution environment blocks that host, so the
  full emulator suite and Flutter execution were not verified here. See the
  [actual results](STAGE_1_REPORT.md).

Python dependencies are resolved in [uv.lock](../backend/uv.lock). Use frozen
installation; update locks deliberately. Flutter direct dependency versions are
pinned, but a real `pubspec.lock` cannot be generated until Flutter is available;
no fabricated transitive lockfile is provided.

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
sources. **Native Android generation, Flutter package resolution, Dart formatting
and analysis are still pending in this environment.** Review/commit the generated
Android sources and real package lock in this Stage 1 branch before considering
the Flutter setup validated. No project-specific native implementation exists yet.

## Start and stop Firebase

In terminal 1:

```bash
npm run emulators
```

This explicitly selects `demo-eazy-local` and
[the local configuration](../firebase/firebase.json), starting Auth at
`127.0.0.1:9099`, Firestore at `127.0.0.1:8081` and RTDB at `127.0.0.1:9000`.
Hub/logging ports are 4400/4500; UI is disabled. Firestore and RTDB deny all client
reads/writes, including authenticated clients. There are no business collections
or grants. Auth emulator exposes local administration, so it is loopback-only and
must never be exposed to an untrusted network. No `firebase login` or service
account is needed. Do not run deploy commands.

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
[localhost docs](http://127.0.0.1:8000/docs) while the API runs. Only health, `/me`
and `POST /api/v1/auth/verify` are implemented. The latter accepts a diagnostic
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
role claims. Resource authorization has a separate fresh-lookup interface with a
deny-all implementation; no fixture grants property/monitoring/wallet access.

## Run Flutter Web

After bootstrap succeeds, in terminal 3:

```bash
cd apps/flutter
flutter run -d chrome --web-hostname localhost --web-port 8080 \
  --dart-define-from-file=config/development.web.json
```

Open [EaZy local Web](http://localhost:8080). CORS permits this exact local origin.
Use `q` in the Flutter terminal to stop. The shell checks API liveness, supports
emulator sign-in and shows a verified Owner/Tenant foundation label. Other routes
say “Not yet implemented”; there are no mock balance, transfer or switch actions.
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
uv run --project backend ruff format --check backend scripts/check_repository.py
uv run --project backend ruff check backend scripts/check_repository.py
uv run --project backend mypy --config-file backend/pyproject.toml backend/src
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
outstanding SDK/data-emulator checks are complete.

## Environment and future boundary

Backend accepts only Development/Test, `demo-` project IDs and loopback emulator
addresses. Flutter accepts only Development/Test, `demo-eazy-local` and explicitly
local URLs (Android emulator alias included). Changing to Staging/Production,
cloud addresses or disabling emulators fails closed; there is no fallback.
Future cloud adapters/configurations need a later approved stage and separate
identities/projects. No service-account JSON, real API key, FCM delivery, tariff
calculation, financial posting, device ingestion/control, AI or deploy job is added.
Arial remains declared without a bundled font; platform availability/licensing
and actual Flutter rendering remain unresolved.
