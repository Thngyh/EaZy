# Native Android validation — not executed in this cloud environment

7 December 2026, Asia/Kuala_Lumpur. This cloud executor is Linux, not the user's
Windows PC. A mobile/touch Web case or Android-target widget test is not Pixel7
execution. No native visual PASS is claimed without actual device evidence.

On the authorized Windows machine, preserve all existing EaZy/EaZy-claude/
EaZy-firebase-preview/review directories and their Git status. Use a separate safe
checkout of `fix/flutter-uiux-consistency` and compare HEAD to the exact publication
receipt. Do not reset a dirty project or use the old PR19 SHA as the new candidate.
Use existing `C:\Users\Asus\flutter\bin\flutter.bat` and its bundled Dart; do not
upgrade toolchains/signing or load real Firebase configurations.

The approved parent guide remains the service setup reference:
[Windows emulator/API/worker guide](../software-stabilization/WINDOWS_ANDROID_VALIDATION.md).
Skip its old branch-clone section: keep this new Draft's exact source for both the
backend environment and Flutter app. Start only loopback demo-eazy-local Auth9099,
Firestore8081, RTDB9000, worker18002 and API8000. Finance and device ingress remain
false. Reject unrelated occupied ports and ambient real credentials/.env. Never
kill an existing service merely to free a port. No real cloud users or data.

From this candidate's apps/flutter:

```powershell
$EazyFlutter = 'C:\Users\Asus\flutter\bin\flutter.bat'
& $EazyFlutter --version
& $EazyFlutter pub get --enforce-lockfile
& $EazyFlutter analyze --no-pub
& $EazyFlutter test --no-pub
& $EazyFlutter devices
```

Select the actual existing Pixel7 emulator ID (never assume emulator-5554):

```powershell
$EazyDevice = Read-Host 'Actual Pixel7 Android Emulator device ID'
& $EazyFlutter run -d $EazyDevice --debug --dart-define-from-file=config/development.android.json --dart-define=EAZY_ANALYSIS_ENABLED=true --dart-define=EAZY_CONTROL_DEMO_ENABLED=true
```

Record exact source/build/device versions and real outcomes: visible normal app,
backend connection, Owner/Tenant login, one fixed semantic brand returning to the
correct guarded dashboard, ordinary/back navigation, short MYT dates and English
DD/MM/YYYY date input, Unknown versus verified stale/offline states, no stretched
overscroll, menu touch/mouse/keyboard clipping/focus, no language option, and named
Owner deletion confirmation/Cancel/read-only dependency restriction. All deletion
states remain blocked pending policy; no property/history may disappear.

Keep owned services/app running for inspection if requested locally. Do not claim
success from compilation alone. Preserve first failures and sanitized screenshots/
relevant logs; no token/password/OOB code or raw private log dump. Do not merge,
publish, deploy, change IAM/Billing, access real Firebase or touch electrical hardware.
