#!/usr/bin/env bash
set -euo pipefail
eazy_root="$(cd "$(dirname "$0")/.." && pwd)"
if ! command -v flutter >/dev/null; then
  echo 'Flutter SDK 3.47.8 (Dart 3.13.7) is required; flutter is not on PATH.' >&2
  exit 1
fi
eazy_version="$(flutter --version --machine | python3 -c 'import json,sys; v=json.load(sys.stdin); print(v["frameworkVersion"], v["dartSdkVersion"].split()[0])')"
if [ "$eazy_version" != '3.47.8 3.13.7' ]; then
  echo 'Use the pinned Flutter SDK 3.47.8 (Dart 3.13.7) before generating platform files.' >&2
  exit 1
fi
echo 'Using Flutter 3.47.8 / Dart 3.13.7.'
# Generate official native templates without overwriting EaZy application sources.
if [ ! -f "$eazy_root/apps/flutter/android/settings.gradle.kts" ]; then
  eazy_generated="$(mktemp -d)"
  trap 'rm -rf "$eazy_generated"' EXIT
  flutter create --no-pub --platforms=android,web --project-name eazy --org my.eazy.fyp2 "$eazy_generated"
  mkdir -p "$eazy_root/apps/flutter/android"
  cp -R "$eazy_generated/android/." "$eazy_root/apps/flutter/android/"
fi
mkdir -p "$eazy_root/apps/flutter/android/app/src/debug/res/xml"
cp "$eazy_root/apps/flutter/platform_templates/AndroidManifest.debug.xml" "$eazy_root/apps/flutter/android/app/src/debug/AndroidManifest.xml"
cp "$eazy_root/apps/flutter/platform_templates/eazy_local_network.xml" "$eazy_root/apps/flutter/android/app/src/debug/res/xml/eazy_local_network.xml"
cd "$eazy_root/apps/flutter"
if [ -f pubspec.lock ]; then
  flutter pub get --enforce-lockfile
else
  flutter pub get
fi
echo 'Native Android template and package lock generated. Review them before committing.'
