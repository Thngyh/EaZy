# EaZy seven UI/UX corrections — reviewed local candidate

7 December 2026, Asia/Kuala_Lumpur. Base PR19:
`3deb6295b8d5ecfc0240938e16d64f792b6a2971`.
Isolated branch `fix/flutter-uiux-consistency`, targeting
`feat/software-internal-stabilization`. All original work is preserved.

**Current determination: PARTIAL.** Six presentation/interaction corrections are
implemented; the supported Owner deletion entry/review is implemented, but actual
removal remains blocked for every state by an unapproved lifecycle/retention policy.
Native Android execution is unavailable on this Linux cloud host. Neither a Web
touch viewport, target-platform widget case nor CI APK constitutes native acceptance.
Final external publication receipt identifies the exact new commit/PR/CI; this is
the source-matching local review snapshot, not cloud/FYP release acceptance.

## Seven-item checklist and exact boundaries

| Issue | Implementation | Status / limits |
| --- | --- | --- |
| 1 Delete Property | Existing Owner Edit dialog exposes destructive-colour action, named confirmation/Cancel and current protected dependency review. Stale versions, error/retry/denial and repeated reads are safe. | PARTIAL: no approved delete/archive contract, including an otherwise empty Property with its creation audit. No actual deletion/list removal/success toast or invented cascade. |
| 2 Burger shadows | Menu owns its Material/ink inside a hard clip, separated from fixed footer. Compact icons have one visual tooltip and explicit accessible label; scrolling dismisses stale tooltips without swallowing notifications. | Implemented; mouse/touch/keyboard/focus and actual responsive browser evidence required. Card/theme shadows and focus states are retained. |
| 3 Date/time | Shared MYT instant formatter: HH:mm DD/MM/YYYY; date-only DD/MM/YYYY; time-only HH:mm; month context MM/YYYY. Date-only buckets do not acquire an invented instant. English framework date input also uses DD/MM/YYYY and24h. | Implemented; UTC storage, API ISO strings/month keys, ordering, billing math and audit values unchanged. No new dependency. |
| 4 Unknown | Shared display mapping canonicalizes null/missing/unsupported/unknown status to Unknown; verified Offline/Disconnected/Abnormal/Stale remain distinct. Sensor No data/Warming up and RTC status retain their meaning. | Implemented; no backend enum change, fabricated zero or physical-state inference. |
| 5 Overscroll | App/secure startup use common ClampingScrollPhysics and no stretch/glow indicator. Ordinary scroll, notifications, desktop scrollbar and intentional pull-refresh remain. | Implemented/platform-widget validated; Android native visual check BLOCKED here. |
| 6 Brand/home | One fixed root header reuses the existing Brand asset/wordmark, minimum48px target. All normal/deep-linked routes share it; root body semantics cannot hide it. Logo uses the existing guarded Overview route, resolving current Owner/Tenant or login. Back-to-environment and nested back routes remain. | Implemented; no role/route guard bypass, duplicate menu logo, new navigation taxonomy or dashboard redesign. |
| 7 Language | Removed the existing language-preference placeholder; English fixed for this version. Framework English localization retained with regional date/time overrides. | Implemented; no dead language route/button, unrelated preference or dependency removal. |

[Deletion contract boundary](PROPERTY_DELETION_POLICY_GAP.md) records bounded
property-scoped room/point/binding/tenancy/invitation/Wallet/audit checks. Financial
clearance is Unknown when not established, never an inferred absence. The new API
is only `GET /api/v1/properties/{id}/deletion-status`, Owner403/other Owner404,
`can_delete: false`. It has no destructive fallback. No finances/history change.

## Evidence and verification

- Complete backend non-emulator: **945 passed**, zero failure; original Wallet P1,
  authorization, retry, security and financial assertions retained.
- Full genuine Firebase Auth/Firestore/RTDB: **45 passed**, no failure/error/skip;
  includes actual identity/transaction/no-data-loss deletion inspection.
- Final local Flutter after semantic/tooltip fixes: **223 passed**, analysis clean;
  formatting checked. New coverage includes boundaries/offset/leap/invalid dates,
  DD/MM input, Unknown aliases, all10role/width home cases, public login guard,
  clipped menu/focus/footer, one compact tooltip, real refresh and platform scroll.
- Normal `lib/main.dart` genuine JS release Web build: PASS. Existing WASM/font
  warnings retained; no WASM claim, fake SDK or alternative demo application.
- Genuine browser final matrix: **10/10 responsive Owner/Tenant cases PASS**,
  widths320/390/768/1024/1440, plus **4/4 unchanged account/prepaid journeys PASS**
  (fresh Owner20 lifecycle steps, Tenant22; fixed-template2 each). Actual SDK,
  browser/touch/mouse/keyboard and local synthetic services; no SDK fixture.
  Pre-cleanup financial state unchanged and active binding unique. This is not
  resolution of historical concurrency risk. See [actual images](VISUAL_EVIDENCE.md).
- Android native: BLOCKED (no SDK/adb/emulator/KVM/Windows connection). See
  [native handoff](NATIVE_ANDROID_VALIDATION.md). New-head CI APK is separate.
- CI: evaluated on the new published head after Draft creation. Old PR19 CI is
  not substituted for missing execution of this source.

Final hashes, exact commands, JUnit summaries, screenshot provenance and individual
browser outcomes belong in the source/evidence manifests and publication receipt.
[Executed evidence manifest](Validation_Evidence.json), [source manifest](Source_Manifest.json)
and [formatting artifact equivalence](Formatting_Artifact_Equivalence.json) preserve
the final byte identities. The final Dart formatting-only correction recompiled to
**byte-identical main.dart.js**, so the actual browser-tested application artifact
is unchanged; final analysis,223 tests and release build were rerun successfully.
Raw private identities/tokens/OOB/logs/build bundles/evidence ZIPs do not enter Git.
Only separately inspected, non-private visual evidence is eligible for documentation.
[Failures and limits](FAILURES_AND_LIMITS.md) distinguishes failed intermediate
patches, observation/tooling errors and final executed evidence.

## Preserved scope and remaining review

Original12worktrees, all19historical PRs and21remote branches are preservation
checks, including PR19, main, Static Preview and the original CORS patch. Critical
Wallet P1/five-attempt budget, account-only pacing/privileged writer, CORS/A1 security,
Firebase rules, dependency locks and firmware stay unchanged. Historical Wallet
and Device Binding concurrency risks remain OPEN; passing this task does not close
them. No merge, force-push, real Firebase/user/cloud/IAM/Billing/FCM/payment or
physical ESP32/PZEM/electricity operation is performed.

The separate [clutter assessment](CLUTTER_ASSESSMENT_PROPOSAL.md) contains only
recommendations awaiting approval. No overall information architecture, Home
Dashboard, feature set or module naming is redesigned by this work.
