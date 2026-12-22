# Windows / native Android validation handoff

2 December2026 (Asia/Kuala_Lumpur). User confirmed an existing Windows/local
Android environment. These commands are a **handoff, NOT execution evidence**.
Run only after the reviewed new branch is published; match its exact final SHA
from the publication receipt. No real Firebase project/account or production key.

## 1. Isolated checkout and installed resources

In a new PowerShell terminal, clone a separate directory (do not reset an existing
checkout). The final delivery supplies the exact commit; compare it before testing.

```powershell
git clone --single-branch --branch feat/software-internal-stabilization https://github.com/Thngyh/EaZy.git EaZy-software-review
Set-Location EaZy-software-review
git rev-parse HEAD
git status --porcelain
flutter --version
java -version
node --version
uv --version
adb devices
flutter devices
```

Expected Flutter3.47.8/Dart3.13.7, Node24.19.0, Java21, Python3.12.14. Use already
authorized installed SDK resources; a missing/incompatible tool is BLOCKED, not
permission to change versions, accept unrelated terms or bypass TLS. Choose the
actual authorized emulator/device ID from the output, never a production device.

```powershell
uv sync --project backend --frozen
npm ci --ignore-scripts --no-audit --no-fund
```

## Windows backend regressions (before starting the services)

From the checkout root in a separate terminal, with no real-cloud credentials:

```powershell
uv sync --project backend --frozen --no-dev
uv run --project backend --frozen --no-dev python backend/tests/test_timezone.py
uv sync --project backend --frozen
uv run --project backend --frozen ruff format --check backend simulator scripts/check_repository.py
uv run --project backend --frozen ruff check backend simulator scripts/check_repository.py
uv run --project backend --frozen mypy --config-file backend/pyproject.toml backend/src simulator
uv run --project backend --frozen pytest -c backend/pyproject.toml backend/tests -m 'not emulator' --junitxml="$env:TEMP/eazy-windows-results.xml"
uv run --project backend --frozen python scripts/check_repository.py
git diff --exit-code -- backend/pyproject.toml backend/uv.lock apps/flutter/pubspec.lock
```

Check each exit code (`$LASTEXITCODE`) and stop/classify a failed prerequisite.
The no-dev timezone check deliberately runs before restoring development packages,
as in CI. Do not run dependency synchronization while the API/worker is using the
environment. Keep the JUnit file outside Git. Existing hosted Windows CI and local
Windows/native Flutter execution are separate evidence categories.

## 2. Terminal1 — genuine demo emulators

From the new checkout:

```powershell
.\node_modules\.bin\firebase.cmd emulators:start --project demo-eazy-local --config firebase/firebase.json --only auth,firestore,database
```

This config binds Auth9099, Firestore8081 and RTDB9000 to127.0.0.1, UI disabled,
unchanged rules and demo project. These are the ordinary local PC ports; the Cloud
computer uses18081 because8081 is reserved there. Never expose ports publicly.
If startup/rules/download fails, save a private log and mark BLOCKED; do not change
rules, use another registry/project or bypass TLS/trust.

## 3. Terminal2 — independent worker and normal API

Use a fresh PowerShell terminal in the same checkout. The following environment
changes are process-local. They do not delete/read credentials or change machine
configuration. They exclude ambient real-cloud selection from these owned children.

```powershell
if ((Test-Path .env) -or (Test-Path backend/.env)) { throw 'Use an isolated checkout without ambient .env; do not read or load it.' }
foreach ($EazyName in @('GOOGLE_APPLICATION_CREDENTIALS','CLOUDSDK_AUTH_CREDENTIAL_FILE_OVERRIDE','CLOUDSDK_AUTH_ACCESS_TOKEN','CLOUDSDK_CONFIG','FIREBASE_TOKEN','FIREBASE_CONFIG','EAZY_STAGING_PROJECT_ID','EAZY_RTDB_URL','EAZY_RTDB_PROJECT_ID','EAZY_RUNTIME_SERVICE_ACCOUNT')) {
  Remove-Item "Env:$EazyName" -ErrorAction SilentlyContinue
}
foreach ($EazyPort in @(8000,18002)) {
  if (Get-NetTCPConnection -LocalPort $EazyPort -State Listen -ErrorAction SilentlyContinue) { throw "Port $EazyPort is occupied; do not stop unrelated services." }
}
$EazyRoot = (Get-Location).Path
$EazyPython = Join-Path $EazyRoot 'backend\.venv\Scripts\python.exe'
$EazyState = Join-Path ([IO.Path]::GetTempPath()) ('eazy-native-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $EazyState | Out-Null
$env:EAZY_ENV = 'test'
$env:EAZY_USE_EMULATORS = 'true'
$env:FIREBASE_PROJECT_ID = 'demo-eazy-local'
$env:GOOGLE_CLOUD_PROJECT = 'demo-eazy-local'
$env:GCLOUD_PROJECT = 'demo-eazy-local'
$env:FIREBASE_AUTH_EMULATOR_HOST = '127.0.0.1:9099'
$env:FIRESTORE_EMULATOR_HOST = '127.0.0.1:8081'
$env:FIREBASE_DATABASE_EMULATOR_HOST = '127.0.0.1:9000'
$env:EAZY_DEVICE_TELEMETRY_ENABLED = 'false'
$env:EAZY_FINANCIAL_SIMULATION = 'false'
$env:EAZY_ANALYSIS_ENABLED = 'true'
$env:EAZY_CONTROL_DEMO_ENABLED = 'true'
$env:EAZY_ONBOARDING_LOCAL_WORKER_URL = 'http://127.0.0.1:18002'
$env:EAZY_ONBOARDING_LOCAL_CALLER_TOKEN = & $EazyPython -c "import secrets; print(secrets.token_urlsafe(32))"
$env:EAZY_ONBOARDING_REGISTRATION_EPOCH = [DateTimeOffset]::UtcNow.AddSeconds(-1).ToUnixTimeSeconds().ToString()
$EazyWorker = Start-Process -FilePath $EazyPython -ArgumentList @('-m','uvicorn','eazy.accounts.emulator:create_local_worker','--factory','--host','127.0.0.1','--port','18002','--ws','none') -PassThru -RedirectStandardOutput (Join-Path $EazyState 'worker-private.log') -RedirectStandardError (Join-Path $EazyState 'worker-private-error.log')
$EazyApi = Start-Process -FilePath $EazyPython -ArgumentList @('-m','uvicorn','eazy.accounts.emulator:create_local_api','--factory','--host','127.0.0.1','--port','8000','--ws','none') -PassThru -RedirectStandardOutput (Join-Path $EazyState 'api-private.log') -RedirectStandardError (Join-Path $EazyState 'api-private-error.log')
Start-Sleep -Seconds 3
$EazyHealth = Invoke-RestMethod http://127.0.0.1:8000/api/v1/health
if ($EazyHealth.project_id -ne 'demo-eazy-local' -or $EazyHealth.firebase_mode -ne 'emulators') { throw 'Wrong profile; stop only the owned processes.' }
$EazyHealth
```

Do not print the caller token or copy it into chat/Git. Worker and API inherit the
same temporary secret; ordinary API still cannot directly write Custom Claims.
No Auth account is created by the setup itself. Finance starts disabled; approved
manual simulation requires a separate disposable verifier UID/explicit Local flag,
never a role/policy shortcut. Native Auth validation can proceed with finance off.

## 4. Terminal3 — actual APK and native execution

For a genuine Android emulator on this Windows machine:

```powershell
Set-Location apps/flutter
flutter pub get --enforce-lockfile
flutter analyze --no-pub
flutter test --no-pub
flutter build apk --debug --dart-define-from-file=config/development.android.json --dart-define=EAZY_ANALYSIS_ENABLED=true --dart-define=EAZY_CONTROL_DEMO_ENABLED=true
Get-FileHash build/app/outputs/flutter-apk/app-debug.apk -Algorithm SHA256
flutter devices
$EazyDevice = Read-Host 'Enter the actual authorized Android emulator device ID'
flutter run -d $EazyDevice --debug --dart-define-from-file=config/development.android.json --dart-define=EAZY_ANALYSIS_ENABLED=true --dart-define=EAZY_CONTROL_DEMO_ENABLED=true
```

The emulator config uses10.0.2.2→this PC's loopback API8000/Auth9099/Firestore8081/
RTDB9000. A successful build/hash is BUILD evidence only; record actual launched
app/SDK/backend interactions separately. Do not modify signing/production credentials.

For an authorized **physical test phone** attached by adb, use loopback forwarding
instead of10.0.2.2. This is phone-app testing, not ESP32/PZEM integration:

```powershell
$EazyDevice = Read-Host 'Enter the actual authorized connected test phone serial'
adb -s $EazyDevice reverse tcp:8000 tcp:8000
adb -s $EazyDevice reverse tcp:9099 tcp:9099
adb -s $EazyDevice reverse tcp:8081 tcp:8081
adb -s $EazyDevice reverse tcp:9000 tcp:9000
flutter run -d $EazyDevice --debug --dart-define-from-file=config/development.android.json --dart-define=EAZY_EMULATOR_HOST=127.0.0.1 --dart-define=EAZY_API_BASE_URL=http://127.0.0.1:8000/api/v1 --dart-define=EAZY_ANALYSIS_ENABLED=true --dart-define=EAZY_CONTROL_DEMO_ENABLED=true
```

## 5. Record real outcomes; no prefilled PASS

Use fresh `@eazy.test` identities in the emulators only. Record device/Android/API/
Flutter version, exact source SHA and each PASS/FAIL/BLOCKED/NOT EXECUTED:

1. Fresh Owner registration/first role intent, background/reopen before verification,
   same immutable choice, real emulator verification action, return to the app,
   refresh/onboard and correct Owner dashboard.
2. Same fresh Tenant flow and correct Tenant dashboard; no changing permanent role.
3. Logout/login, background/foreground/session persistence, profile save/conflict,
   wrong-current-password denial, valid password change, old password denial,
   emulator password-reset action and login using the new password.
4. Owner property/room/point forms, persistent selected tab after refresh, invitation,
   Tenant pending denial, exact scope approval and later same-token revocation.
5. Loading/error/empty/offline recovery, initial Account deep link, and private data
   cleared on observed denial. A mobile Web viewport is not evidence for this list.

Use emulator-generated verification/reset action links locally; they are private
OOB credentials, not real email delivery. Return from the browser to the app and
use its existing refresh flow. Do not register real Firebase accounts or use a
Production/Staging console. Model data without adequate history must remain
insufficient/unknown, never fabricated zero or a fake forecast.

Keep logs private. If needed, capture only this app's process log after launch:

```powershell
$EazyAppPid = (adb -s $EazyDevice shell pidof my.eazy.fyp2.eazy).Trim()
if (-not $EazyAppPid) { throw 'App process is not running; no native acceptance.' }
adb -s $EazyDevice logcat --pid=$EazyAppPid -d > eazy-native-private.log
```

Review/redact ID/refresh tokens, passwords, OOB URLs/codes, caller secrets and user
identifiers before sharing. Never commit logs/screenshots with private identities.
Report actual errors; do not clear app data repeatedly or rerun until green while
omitting first failures. Provide a sanitized result table plus source/device/build
hash and relevant error excerpt; no whole unreviewed log dump is requested.

## 6. Stop only owned test services

Stop `flutter run` withq/Ctrl-C. In Terminal2:

```powershell
foreach ($EazyProcess in @($EazyApi, $EazyWorker)) {
  if ($EazyProcess -and -not $EazyProcess.HasExited) { $EazyProcess.Kill(); $EazyProcess.WaitForExit() }
}
Remove-Item Env:EAZY_ONBOARDING_LOCAL_CALLER_TOKEN -ErrorAction SilentlyContinue
```

Ctrl-C Terminal1's owned demo emulators; do not delete real users or kill unrelated
processes. Remove only this test's adb reverse mappings when no longer needed.
Do not merge/deploy, activate Billing/IAM, enable real payments/FCM or touch ESP32.
