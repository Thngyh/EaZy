# Flutter 3.47.8 / Dart 3.13.7 upgrade

IMPLEMENTATION PROPOSAL — isolated tooling and compatibility maintenance,
submitted for review in [Draft PR #5](https://github.com/Thngyh/EaZy/pull/5).
No Stage 4, FYP1 changes, deployment or automatic merge is authorized.

## Baseline and genuine SDK

PR #4 was confirmed merged. This branch, `chore/flutter-3.47.8-upgrade`, starts
from main commit `7a974b8d43594f8c9696e3c6181a6341b3d1c2b1`.

The official Flutter tag
[3.47.8](https://github.com/flutter/flutter/tree/3.47.8) resolves to
`737ba8f885dc774b53b442759999a312c9461e4e`, verified through the GitHub Git refs
API and `git ls-remote`. The genuine SDK's `flutter --version --machine` in CI
reported that same framework revision, Flutter **3.47.8** and Dart **3.13.7**.

The app's `.flutter-version`, CI installer and both bootstrap scripts use the
new SDK. The app's SDK constraints are now Dart `>=3.13.7 <4.0.0` and Flutter
`>=3.47.8`. Both bootstrap scripts reject a different Flutter or Dart version,
preserve existing platform/application sources and enforce the committed lock.
[Windows setup](LOCAL_DEVELOPMENT.md#windows-powershell-setup) uses the exact
official SDK archive and user PATH configuration.

## Dependency changes

Run `flutter pub get` against the existing lockfile; do not run a blanket
`flutter pub upgrade`. All direct package versions remain unchanged:
`firebase_core 4.2.1`, `firebase_auth 6.1.2`, `cloud_firestore 6.1.0`,
`firebase_database 12.1.0`, `http 1.6.0` and `flutter_lints 6.0.0`.

The genuine SDK resolver changed only these six transitive dependencies:

| Package | Previous | New | Why the old version cannot remain |
| --- | --- | --- | --- |
| characters | 1.4.0 | 1.4.1 | Flutter SDK requires `^1.4.1` |
| matcher | 0.12.17 | 0.12.20 | flutter_test pins `0.12.20` |
| material_color_utilities | 0.11.1 | 0.13.0 | Flutter SDK pins `0.13.0` |
| meta | 1.17.0 | 1.19.0 | Flutter/flutter_test require `^1.18.3` |
| test_api | 0.7.7 | 0.7.12 | flutter_test pins `0.7.12` |
| vector_math | 2.2.0 | 2.4.3 | Flutter/flutter_test require `^2.4.0` |

Requirements were checked against the tagged SDK's
[flutter pubspec](https://github.com/flutter/flutter/blob/737ba8f885dc774b53b442759999a312c9461e4e/packages/flutter/pubspec.yaml)
and [flutter_test pubspec](https://github.com/flutter/flutter/blob/737ba8f885dc774b53b442759999a312c9461e4e/packages/flutter_test/pubspec.yaml).
Other compatible locked versions and package checksums are preserved. The
lockfile comes from real SDK execution, not a hand-authored resolution.

## Source and Android compatibility

Dart 3.13's formatter changed 11 existing Dart files. A lexical comparison
against main confirms unchanged tokens and string literals, allowing only
whitespace and optional trailing commas. No UI values, theme configuration,
API behavior or test assertions were changed. The CI formatter check remains
enabled and requires committed formatting.

The SDK migrated `analysis_options.yaml` to exclude generated build/native/Web
directories. `lib` and `test` remain analyzed, with strict casts and inference
preserved. It also added `android.builtInKotlin=false` and
`android.newDsl=false` to `android/gradle.properties`, retaining the existing
Kotlin plugin and Android DSL behavior.

Retain Gradle **8.14**, Android Gradle Plugin **8.11.1**, Kotlin **2.2.20**,
Java/Kotlin targets **17**, and JDK **21** for Gradle/emulators. These meet
the SDK's supported minimums and built the debug APK successfully. Do not copy
the new template over the existing native/application project. Android identity,
manifests, local-network policy and signing configuration remain unchanged.

The SDK warns that future support will require at least Gradle 9.1.0,
AGP 9.0.1 and Kotlin 2.3.20. Those are future maintenance items; adopting the
new template's major build-tool migration is not needed for this SDK upgrade.

## Actual validation and limits

The first genuine-SDK
[migration run](https://github.com/Thngyh/EaZy/actions/runs/40281407119) validated
source commit `1f06ebcb3e39f228dcd5c4f5d4f2f83f649a57ab` in 10m 27s.
Its overall result was **FAIL**, solely because the committed-format check
detected the new formatter's output. That output and the real lock/configuration
changes were then reviewed and imported. All 14 imported files matched the Git
blob hashes recorded by the runner, including the unchanged test fixture that
GitHub masked in its textual diff.

| Check in the migration run | Actual result |
| --- | --- |
| Frozen Python install, Ruff formatting/lint, mypy and repository safeguards | PASS |
| Python unit/regression tests | 71 passed; emulator tests run separately |
| Real Auth, Firestore and RTDB security tests | 8 passed |
| SDK identity and `flutter pub get` | PASS; exactly six transitive updates |
| Genuine PowerShell and Bash bootstrap / enforced-lock rerun | PASS |
| Dart formatting | Ran successfully; changed 11 of 14 files |
| Require already committed Dart formatting | FAIL; resolved by importing the genuine formatter output |
| Flutter analysis | PASS; no issues found |
| Flutter tests | 18 passed |
| Flutter Web build | PASS; `build/web` produced |
| Android debug build | PASS; `build/app/outputs/flutter-apk/app-debug.apk` produced |
| Generated-source ZIP upload | PASS; 41,940 bytes, one-day retention |

Local actionlint 1.7.12, Bash syntax, Ruff, mypy, all 71 Python unit tests,
repository safeguards and Git whitespace checks also passed. Local genuine SDK
startup was **BLOCKED** by a 403 from the environment proxy on the official Dart
download host. Flutter, Firebase emulators and Android therefore execute on the
authorized GitHub-hosted runner. No local Flutter pass is claimed.

The temporary unlocked CI migration step is removed from the final workflow.
Both bootstrap scripts retain default lockfile enforcement. CI additionally
requires the lockfile, analyzer configuration and tracked Android files to stay
unchanged after all builds. The final committed-source CI run and its actual
results are linked in [Draft PR #5](https://github.com/Thngyh/EaZy/pull/5).

Existing non-failing Python/npm/Firestore notices and the Android future-support
warnings are recorded in the logs. Linux PowerShell execution does not establish
a native Windows test, and builds/widget tests do not establish manual browser,
physical Android or pixel-level visual validation. The private repository,
read-only CI permissions, full action SHA pins, 20-minute timeout, all regression
tests and Firebase security rules are preserved.
