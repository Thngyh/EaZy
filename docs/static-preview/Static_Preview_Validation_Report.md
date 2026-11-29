# EaZy independent static Preview — validation report

Date: 28 November 2026, Asia/Kuala_Lumpur.

**PASS — authorized local implementation, static build and Chromium acceptance.**
Public HTTPS hosting and physical-device/cross-browser acceptance remain
unexecuted future gates. This report does not declare Staging or Production ready.

## Candidate and preservation

- Isolated worktree: `/workspace/EaZy-static-preview`.
- Branch: `feat/static-web-preview`.
- Exact HEAD/base: `32c6f8772d58554f8ef08c248db00009112caab0`; no new commit.
- All nine original worktree snapshots match: HEAD, branch, index diff, status,
  tracked/nonignored file hashes and binary-diff hashes. Of 236 baseline files,
  227 are byte-identical; the remaining nine contain the explicit Preview hooks. This is source/worktree
  preservation evidence, not a claim to hash every ignored cache or virtualenv.
- PR #13–#17 heads, bases and OPEN/Draft states were read from GitHub before/after
  and are identical. No remote branch, PR, repository visibility or cloud setting
  was changed. The new local branch/worktree is the only Git topology addition.
- Original CORS binary-diff SHA-256:
  `87d7fa2074af8751140cbad364ed2b67f966cbe6e9387e9fc2ad1963ebd6144a`.
- Backend, Firebase rules, Wallet P1, authentication/onboarding, dependency locks,
  normal entrypoint and normal Web shell remain unchanged. All 16 original Flutter
  test files are byte-identical; their 142 tests/assertions were retained.

Evidence paths below are relative to the repository root, in the ignored local
directory `artifacts/static-preview/`. Evidence is not included in the public ZIP.
`Preservation.json` and `PRs-before.json` / `PRs-after.json` record preservation.

| PR | Head SHA | Base branch |
| --- | --- | --- |
| #13 | b6e67dea18b014e2e702a56fd939c33260067a4b | main |
| #14 | 236a441236bc0ab2d63874f1ef5087dcb811d241 | feat/cloud-staging-integrated-c1-c3 |
| #15 | 43b15af1dd62adb240f3722c1b77914fa06bd4c2 | feat/eazy-full-owner-tenant-ui |
| #16 | 3d4cf1c1ec9489032a1359088b42eec8ab4a0e6d | feat/a1-public-api-security-hardening |
| #17 | 32c6f8772d58554f8ef08c248db00009112caab0 | feat/account-registration-onboarding |

## Implementation and isolation

`lib/main_preview.dart` composes PreviewEnvironment, PreviewIdentityGateway and
PreviewApiClient with the existing ProductSession/ProductShell and production
pages. There is no second implementation of the product screens. The normal
`main.dart`, Firebase bootstrap, identity/authorization guards and server policies
are preserved. Shared changes are explicit Preview-only display, transport and
polling gates; normal Local/Staging behavior retains its existing branches.

PreviewEnvironment has no project ID, HTTP destination or Firebase settings.
Its URI uses the non-HTTP `preview:` scheme. Normal environment defines reject
`EAZY_ENV=preview`; only the separate entrypoint selects this runtime. Calling
the normal Firebase bootstrap with Preview fails before any SDK call.

Personas are public presentation state: `preview-owner` / `preview-tenant`.
No Firebase account, password, ID token, claim, privileged identity or backend role
is created. ID-token lookup always returns null; sign-in fails closed. Account
pages display demo information without modification, registration or recovery forms.

PreviewApiClient overrides request dispatch and health information. Every supported
route returns copied fixtures or explicit tab-memory demonstration state. Unknown
routes, real account, Wallet/financial, device, rule and pricing mutations fail
closed. Its injected transport has no delegate/socket; any send throws. The normal
ApiClient also rejects Preview before token lookup/transport. Tests require zero
tripwire sends. No fake bearer token substitutes for a real identity.

Owner/Tenant display scopes follow explicit active demo tenancies and point/unit
lists. Property/room/point edits, public invitations and join approval/termination
are ephemeral demonstrations; ending a demo tenancy removes its display access.
These fixtures do not replace or certify real server authorization or transactions.
Finance has no transaction forms or enabled posting actions. Device assignment,
rename/control, Firebase operations, ingestion and AI execution remain unavailable.
No backend/emulator is needed or started for this Preview.

Fixture IDs and values are deterministic for a fixed injected session anchor.
The browser uses one session timestamp so the existing Today/7-Day/Month pages
remain meaningful. This is a frozen synthetic snapshot, not a live data feed.
There are two invented properties, three rooms/points/virtual meters, one scoped
Tenant tenancy and synthetic invitation/request records. No account export or
real reading is used. Normal/abnormal/stale/empty scenarios are selectable.

Normal live power is 720 W; abnormal is 4800 W, with precomputed high-power,
increase and sustained detections. Stale is a 600-second-old synthetic reading and
connectivity history, separate from consumption. Supply/coverage remain unknown/
unverified. The last 28 days deliberately omit three bins; missing bins are not
zero-filled. Unassigned/new points have no live observation or estimated cost.
Pricing uses synthetic RM0.50/kWh and integer milli-kWh/sen arithmetic, not a TNB
tariff or a complete bill. Rules/pricing are read-only; “Reload demo detections”
returns precomputed fixtures, not a running monitoring worker.

The persistent DEMO banner surrounds the reused navigation, including detail
pages. Electricity/pricing/report/alert screens explain simulated or non-posting
data. Reload/reopen returns to the persona chooser and discards edits. No persona,
account or demo state is persisted in browser storage.

The independently packaged HTML contains no Firebase helper or configuration.
CanvasKit and fallback fonts are served from this origin. Packaging removes the
Service Worker file and registration; no background notification/polling service
runs. CSP limits resources to local static assets, permits Wasm compilation and
blocks external script/connect destinations. `_headers` adds response-only frame
protection and minimal static security headers. No TLS/trust/proxy policy changed.

## Executed validation

Pinned toolchain: Flutter 3.47.8, Dart 3.13.7. Browser: sandboxed headless
Chromium 156.0.8078.79 on Linux, using actual release CanvasKit/Flutter rendering.
No synthetic DOM replaces the application. Browser tests apply the shipped
response headers and HTML CSP using a temporary loopback-only static server.

| Check | Actual result / evidence |
| --- | --- |
| Frozen dependency resolution | PASS, offline `--enforce-lockfile`; lock unchanged |
| Flutter analyze | PASS, no issues; `final-analyze.log` |
| Complete Flutter suite | PASS, 169 tests = original 142 + 27 Preview; `final-tests.log` |
| Preview security/contracts | PASS: null tokens, no fallback/SDK init/transport, forbidden routes, immutable response copies, scoped tenancy/revocation, atomic failed edits, invitation targeting, invalid ranges, unknown/missing cost, pagination, both persona menus and no polling |
| Backend schema validation | PASS: 60 actual Dart response executions across 24 model/page categories, validated with unchanged backend Pydantic models and forbidden extras; `Contract_Responses.json` |
| Dedicated Preview release build | PASS, exact requested command executed from candidate `apps/flutter`; `candidate-preview-release.log` |
| Source/build correspondence | Candidate and validation Dart lib sources match; all 35 packaged files from candidate build are byte-identical to browser-tested output |
| Normal Local release build | PASS, normal main and development config; `final-local-build.log` |
| Normal Staging release build | PASS, normal main with format-only synthetic contract config kept in /tmp; `final-staging-build.log`. No cloud account or endpoint was contacted |
| Normal behavior regression | Original Local/Staging configuration, Firebase bootstrap, scope and financial tests retained and passed; real Staging acceptance is not claimed |
| Genuine browser | PASS: 144 main recorded checks plus 14 focused checks, desktop 1440×1000 and mobile 390×844; `browser/browser-results.json`, `browser-focused/browser-results.json` and actual PNGs/semantic snapshots |
| Network isolation | PASS: main trace 44 GET requests per viewport / 88 total; focused trace 11 per viewport / 22 total; all same-origin static resources; zero external attempts, Firebase/application API requests, HTTP errors or browser errors |
| Account/background state | PASS: no Firebase global/bridge, Service Worker registration, localStorage/sessionStorage keys or IndexedDB database in either context |
| ZIP / artifact hashes | PASS: CRC, complete file set and each ZIP file matched the actual packaged folder |
| Repository checks | PASS: source secret-pattern/link safeguards and diff whitespace; exact final manifest supplied separately |

Focused execution additionally verifies the real public invitation dialog and Copy
confirmation, Tenant submission remaining pending without access, explicit Owner
unit/point checkbox approval and subsequent Tenant property access. Clipboard
permissions were granted only to the loopback test origin, after replacing its
clipboard contents with a synthetic sentinel; no previous clipboard content or
real private invitation was read. Its harness is retained with the evidence.

Browser execution covers both personas and every available navigation menu,
Properties/Rooms, point selection, monitoring, non-posting pricing, Today/7-Day/
Monthly reports, rule configuration/history, demo account/help, disabled Finance/
device actions, refresh reset, ephemeral property creation/discard, abnormal/stale
scenarios and empty data. Screenshots were visually inspected at desktop/mobile
sizes. Point-level authorization/unknown-data edge cases are also covered by the
automated contract tests; a static demonstration is not a hardware acceptance test.

Exact command arrays, working directories, exit codes and intermediate failures
are retained in `commands.jsonl`. Intermediate compile/lint/test logs remain in
`/tmp/eazy-static-preview-20261128`; they were not discarded or relabeled as passes.
The first widget pass found a missing Overlay for the global toolbar. It was fixed
by placing the toolbar inside the normal root Navigator route; real browser checks
also confirmed the correction. Mobile lazy navigation and native dropdown menu
automation required locator/scroll fixes. A report assertion initially looked for
content outside the lazy viewport; the harness now scrolls actual rendered content.
Focused automation also needed the actual Copy workflow for a SelectableText
value, asynchronous checkbox-state assertions and reopening Requests after the
existing workspace refresh resets its tab to Units. This last behavior is preserved
production UX, not a new Preview behavior. Existing application assertions were
never weakened.

The release compiler reports an existing Firebase Database plugin Wasm dry-run
interop warning and missing optional Cupertino icon-family warning. The delivered
build is successful dart2js/CanvasKit, not a claimed Wasm application build. Chromium
reports its default software WebGL fallback deprecation warning; no unsafe renderer
flag, disabled sandbox or certificate bypass was introduced. Final browser errors
are zero. Physical phones, Safari/Firefox and native Android/Windows are not tested.

## Artifacts and exact identity

- Static directory: `apps/flutter/build/preview/`.
- Upload ZIP: `artifacts/static-preview/EaZy-static-preview.zip`.
- ZIP bytes: `14171324`; 35 files, `42472662` uncompressed bytes.
- ZIP SHA-256: `5c80121c95322426aef16cc0fcf41c9fb8adabc696641762abab767d54abd1c9`.
- Main JS SHA-256: `46391e5e564292ffde4f1e76e305219923bdec2168177dd4f642a236d3acf079`.
- Exact changed-file list/bytes/hashes and complete review patch:
  `Source_Manifest.json`, `Preview_Review.patch`, in the evidence directory.
- Full delivered-file/ZIP hashes: `Artifact_Manifest.json`.
- Operator instructions: [Cloudflare Direct Upload](Cloudflare_Direct_Upload.md).

New files contain the entrypoint, five Preview boundary/composition modules,
independent HTML, Preview regression tests and packaging/schema/browser helpers.
Nine shared Flutter files add Preview gates/copy only: environment, API client,
product shell/features, management, monitoring, pricing, alerts and reports.
Two documents complete the review handoff. No binary build/evidence is intended
for a Git commit; this task did not stage, commit, push or create a PR.

## Remaining gates and risks

1. **Public HTTPS URL: not created.** Separate approval and an authorized human
   Cloudflare Direct Upload are required. Expected formats are documented, not
   claimed live URLs. Actual certificate, deployed headers, asset integrity,
   mobile-engine compatibility and absence of host-injected scripts need acceptance.
2. Cloudflare official documentation fetches returned proxy 403. Account permissions,
   current upload quotas, plan terms and dashboard workflow require operator checks;
   no price/free-tier entitlement or cost cap is asserted.
3. This URL will be public. Noindex and persona selection do not authenticate it.
   Do not add private identities/data or connect the fixtures to a real endpoint.
4. Historical Device Binding concurrency remains **OPEN**. Wallet P1, CORS,
   security hardening and other backend risks are preserved, not resolved by a
   static build. No real Firebase/security-rule/concurrency acceptance is claimed.
5. Preview memory intentionally resets and its rule detections are precomputed.
   It is not durable account management, a payment system, hardware monitoring,
   calibrated energy evidence, live cloud ingestion, AI or physical control.

No cloud resources, users, permissions, Billing, deployment or image publication
were created/changed. Stop at the local review/delivery gate.
