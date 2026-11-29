# EaZy static Preview — operator runbook

Status: LOCAL ARTIFACT VERIFIED. Hosting is FUTURE DEPLOYMENT VALIDATION and requires separate approval.
Date: 28 November 2026, Asia/Kuala_Lumpur.

The prepared ZIP is `artifacts/static-preview/EaZy-static-preview.zip`, relative to
the repository root. It contains `index.html` at the archive root and all required
JavaScript, CanvasKit, fonts, image assets and static response headers. Upload this
ZIP only. Do not upload the repository, normal Local/Staging output, source patch,
evidence archive, `.env` files or Firebase configuration.

## Local rebuild

Use the existing pinned Flutter 3.47.8 / Dart 3.13.7 toolchain. No Firebase or
backend setup is needed. Do not substitute the normal `lib/main.dart` target.

```bash
cd apps/flutter
flutter pub get --offline --enforce-lockfile
flutter analyze
flutter test
flutter build web --release --target=lib/main_preview.dart --no-web-resources-cdn --output=build/preview
cd ../..
python3 scripts/package_static_preview.py apps/flutter/build/preview --archive artifacts/static-preview/EaZy-static-preview.zip
```

The packaging step is required: it installs the independent Preview HTML shell,
removes the normal Firebase helper and Service Worker registration/file, pins the
engine resource path to this origin, and adds the static CSP/security headers.
It never changes the normal `web/index.html`. Do not upload a raw rebuild before
packaging. Do not introduce `--dart-define-from-file` Firebase/project settings.

The packaging script fails on a wrong target, a known real project configuration,
credential-shaped content or an unexpected Flutter bootstrap. Its conservative
file-count/size guards are local checks; they do not certify current account
quotas or hosting prices. The embedded artifact manifest lists delivered file
hashes, excluding itself. The external `Artifact_Manifest.json` also hashes that
manifest and the exact ZIP.

For local testing, serve the packaged folder over loopback HTTP using a static
server. Opening `index.html` with `file://` does not provide the origin/fetch
behavior required by CanvasKit. Genuine browser automation is available in
`scripts/static_preview_browser.py`; it uses an existing sandboxed Chromium CDP
instance on `127.0.0.1:9223` and creates a temporary loopback-only static server.

## Upload only after separate deployment approval

1. Verify `Artifact_Manifest.json`, the ZIP checksum and ZIP root `index.html`.
2. Use an approved Cloudflare account and an independent Pages project/origin.
   Do not reuse a Production/Firebase hostname or an origin with an old app's
   Service Worker. No Git repository connection is required for Direct Upload.
3. In the Pages area of the Cloudflare dashboard, select the Direct Upload /
   upload-assets workflow. Choose the separately approved project name and upload
   the prepared ZIP. Dashboard wording can change; consult the official guide.
4. Check the selected account's current file limits, plan, terms and permissions.
   This report does not promise a free plan, bandwidth entitlement or spending cap.
5. Keep Pages Functions, Workers, backend bindings, Firebase integration, analytics,
   injected third-party scripts and device/payment integrations absent. Do not add
   credentials or configure a real API URL. No environment variables are needed.
6. Perform the post-deployment checklist below before sharing the URL.

Expected URL formats, **not allocated or verified URLs**:

```text
https://<approved-project-name>.pages.dev
https://<deployment-id>.<approved-project-name>.pages.dev
```

This is a public demonstration. A deployment identifier, `noindex`, persona
selection and hidden navigation are not authentication. All records are invented;
never enter real credentials or personal information.

## Post-deployment acceptance checklist

- Verify a normal valid HTTPS certificate, correct origin and no mixed content.
  Do not bypass certificate verification to make a check pass.
- Check `index.html`, bootstrap, main JS, local CanvasKit and fonts load normally.
  Compare asset hashes against the manifest; investigate unexpected rewrites.
- Confirm `_headers` is applied as response headers, including CSP,
  `frame-ancestors 'none'`, `nosniff`, no-referrer and disabled browser capabilities.
  HTML meta CSP cannot replace response-only frame protection.
- Confirm every page retains `DEMO MODE — SIMULATED DATA`. Test desktop and actual
  mobile browsers, including current Android Chrome and iOS Safari where available.
  Local validation used Chromium viewports, not physical phones or all engines.
- Select both personas. Visit Properties/Rooms/Points, Monitoring, Pricing, Reports,
  Alerts/History, Tenant/Join, Help and demo account information.
- Switch normal, abnormal, stale and empty scenarios. Missing measurements/costs
  must remain unknown. Cost estimates are synthetic, partial and non-posting.
- Reload/reopen at the root and a hash route. Persona selection and transient edits
  reset; no sign-in, password or saved account is involved. Hash URLs require no
  API server or path-based rewrite rules.
- Inspect the complete browser network trace: static resources from the approved
  origin only; no Firebase SDK/CDN, Auth, Firestore, RTDB, application API, payment,
  telemetry, analytics or device requests. Hosting/CDN injections must be reviewed.
- Verify no Service Worker registration, Firebase globals, account databases,
  ID tokens or private demo logins appear in browser storage.
- Verify Finance and device actions remain disabled; rule/pricing forms are
  read-only in Preview. Public join/management demonstrations change tab memory
  only. Closing/reloading the tab discards them.
- Do not interpret this checklist as Cloud Staging, native Android/Windows,
  hardware, financial, security rules or Production acceptance.

Official operator references:

- [Pages Direct Upload](https://developers.cloudflare.com/pages/get-started/direct-upload/)
- [Pages limits](https://developers.cloudflare.com/pages/platform/limits/)
- [Static response headers](https://developers.cloudflare.com/pages/configuration/headers/)

Fetching these references from this environment on 28 November 2026 returned
proxy `403 Forbidden`. Current dashboard wording, account limits and plan terms
therefore require operator verification in a normal approved environment. No TLS,
proxy or trust bypass was attempted. No Cloudflare deployment has been performed.
