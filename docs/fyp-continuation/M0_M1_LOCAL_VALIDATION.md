# M0/M1 Local integration validation

30 November 2026 (Asia/Kuala_Lumpur). **LOCAL VERTICAL SLICE: PASS. OVERALL FYP: PARTIAL.**
No merge, Staging/Production acceptance, real financial posting or hardware approval.

## Source and scope

Canonical development starts at PR17 `32c6f8772d58554f8ef08c248db00009112caab0`.
PR12–16 are inherited. PR11 `f55837c119976555d24ab054228c5b446366ce1f` contributes
its verified telemetry implementation; PR10 overlaps and is not imported twice.
Static Preview remains independent. Ten original worktrees and PR9–17 were
verified unchanged; the repository remains private.

The [concurrency review](CONCURRENCY_REVIEW.md) preserves the fixed400 initial
trial outcomes and the separate correction sample (99 complete passing trials,
one retained observation-blocked trial). Wallet and Device Binding remain OPEN.
Callback pacing changes only eligible replay timing. Five attempts, financial
arithmetic, atomic posting/idempotency, current-scope checks and visible errors
remain intact. Approved Wallet P1 repository and original39 tests are unchanged.

The Local telemetry reconciliation preserves ordinary user authentication,
read-only Auth access outside the independent onboarding worker, immutable first
registration choice, generic secure legacy eligibility, CORS, A1 hardening,
Firestore/RTDB rules and cloud adapters. Explicit Local opt-in starts a separate
direct HTTPS device listener, exact private peers, TLS1.2+, device credential,
64KiB/60-event/10-second upload bounds and persistent24-batch/minute device limit.
Normal user API never acquires ingress. Staging/Production reject it, including
copied settings objects. No new application dependency/lockfile version changes.

Trusted Local operator issuance reserves synthetic origin on a fresh binding.
Rotation preserves that origin. Payloads cannot supply origin/billing permission.
PZEM_PILOT uses separate epochs/aggregates, `billing_eligible:false`, and never
enters Stage5A simulator pricing. A mixed pilot aggregate is explicitly unverified.
Four existing deterministic rules read their correct source epoch; NO_DATA or
untrusted-clock events do not reuse an older accepted sample as a new consumption
alert. They remain deterministic rules, not ML or confirmed electrical faults.

## Actual local results

| Check | Result / limits |
| --- | --- |
| Complete backend regression |778 passed;40 emulator tests deselected; JUnit retained |
| Original Wallet P1 tests |39 executed/passed, unchanged assertions |
| A1 permanent security cases |59 executed/passed |
| Complete genuine Firebase suite |40 passed: real Auth, Firestore, RTDB, unchanged rules |
| Injected timing/loss/account group |89 passed; separate3 binding no-op/revocation/role tests pass |
| Device client contracts |20 passed, including corrupt ACK, loss/restart,401/409/429/503 and closed endpoint guards |
| Flutter analysis |Final-source CI caught two test lint issues after an earlier local pass; narrow correction locally analyzed successfully, updated-head CI pending |
| Flutter tests |154 passed, existing assertions preserved |
| Normal release Web |main.dart genuine JS build passed; no resources CDN for rendering assets |
| Ruff / mypy / repository guards |Passed; mypy65 source files; Markdown and secret-pattern scan |
| Browser desktop/mobile |Actual Chromium156, Owner1440×1000 / Tenant390×1000, real Firebase SDK12.12.0: passed |
| Windows / Android |Local native unavailable; hosted Windows job succeeded on b561289; Android step succeeded but build versus skip cannot be confirmed without inaccessible logs |
| Firmware / physical / real cloud |Not part of this PASS; separately gated |

The genuine emulator TLS tests exercise an actual socket and reject the private
certificate without its CA. Partial Firestore commit followed by injected503
keeps the original client queue pending. Replay yields actual duplicate receipts,
RTDB PENDING recovery then SYNCED, and exactly one set of checkpoints. Scope is
checked through the authenticated read API; Tenant access ends after tenancy
revocation with the original token. No financial collection changes.

The client preserves original capture time and sequence, exact ordered ACK and
reading-ID/binding/epoch checks, terminal faults and explicit completed-batch
replay. Its atomic temporary-file replacement/fsync supports the tested process
restart; it is not evidence of physical MicroSD or power-loss durability.

## Genuine Flutter evidence

The existing normal Flutter application and production pages are reused. No
synthetic Firebase SDK, fake token provider, replacement application or mocked
API response is used. Test setup creates disposable demo-emulator identities via
the existing registration/verification/independent-worker path; current browser
checks execute actual SDK login/session and telemetry, not a new claim of live
Staging registration acceptance.

The permanent repository harness executed successfully for both roles:

- Authenticated login, authoritative Owner/Tenant dashboard, logout and same-UID login.
- Dedicated verified HTTPS client writes five synthetic events. Three actual
  readings and WARMUP/NO_DATA status receipts are stored; original-batch replay
  returns five DUPLICATE ACKs without extra energy or financial posting.
- Actual scoped Flutter monitoring shows SYNTHETIC TEST, six measurement fields,
  latest NO_DATA and historical accepted values. Physical connection/supply stay
  UNKNOWN. Empty readings and baseline-only usage remain unknown, not zero.
- Reports label pilot usage separately from simulator cost previews; no cost of
  these pilot measurements or billing eligibility is implied.
- Owner-only point returns200 to Owner,404 to Tenant using actual SDK tokens.
- Real elapsed time makes the readings STALE; UI explicitly marks old measurements.
- Owner ends synthetic tenancy, actual next10-second poll returns404, old values
  clear. Browser refresh retains identity but not revoked point access.
- No unexpected external hosts or browser page errors. Only loopback application
  traffic and genuine www.gstatic.com SDK assets. No direct client RTDB reads.

Runtime network policy was actually enforced at observed/spec revision19 and
allowed www.gstatic.com; normal HTTPS SDK fetch returned200, SHA256
`45998b08a31ce51453ab8cb2f4971ed65e53aaab4d97c9b80d57f4628465bcae`.
No proxy, certificate verification or OS trust change was made.

A representative loopback upload took0.228s for five events; observed navigation
through visible monitoring took2.188s desktop /2.397s mobile in one run. These
include the stated local paths and are not cloud-scale/device-radio benchmarks.
The final run records its own values; preserve each run rather than cherry-pick.

## Reproduce the permanent harness

Install only the already pinned application dependencies and real Flutter3.47.8.
The browser interpreter separately needs the existing Playwright tool and real
Chromium at `/usr/lib/chromium/chromium`; it is not a runtime app dependency.

```sh
cd apps/flutter
flutter build web --release --no-web-resources-cdn \
  --dart-define=EAZY_API_BASE_URL=http://localhost:18000/api/v1 \
  --output=build/fyp2-telemetry
cd ../..
backend/.venv/bin/python scripts/emulator_session.py \
  --state /tmp/eazy-telemetry-new-emulators \
  --firebase-cli /workspace/EaZy/node_modules/.bin/firebase -- \
  backend/.venv/bin/python backend/tools/telemetry_browser_services.py \
  --evidence-dir /tmp/eazy-telemetry-new-browser \
  --browser-python /opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin/python
```

Choose fresh temporary paths and actual installed tool paths on another machine.
The wrapper refuses recorded state, validates loopback/demo destinations and
rejects ambient .env. API18000, worker18002, deviceHTTPS18443, Web8145 and emulator
ports stay on loopback. It stops only owned processes; all services terminate
after the bounded test. No public portal, emulator forwarding or live cloud URL.

## Retained failures and limits

- Pre-mitigation genuine suite:38 pass/1 Wallet failure `[200,503]`; preserved.
- First browser attempt: application venv lacked Playwright; existing host tool
  interpreter resolved the setup issue without app dependencies or fake SDK.
- Initial presentation change failed two old Staging text assertions; restored
  the original truthful messages and retained unchanged assertions. Subsequent
  complete154-case Flutter run passed.
- Initial extended browser revocation observer allowed5sec while polling is10sec.
  That run remains FAIL. Corrected test waits for actual404 and then verifies
  the same data-clear assertions; neither app polling nor assertions weakened.
- Secondary temporary startup script reused one evidence folder and overwrote
  that folder's private startup/provider logs/manifest. JUnit, test/command logs,
  all matrix snapshots and browser run folders remain. The permanent launcher
  now refuses nonempty recorded state and has a regression test. Do not claim
  those overwritten private logs are retained.
- Initial normalized-pointer smoke referenced the wrong session-manifest path
  and stopped before a trial. Corrected fresh one-trial smoke passed; not a
  replacement for any of the fixed400/100 trials.
- Existing Firebase dependency WASM dry-run warnings and Cupertino font-family
  warning remain. JS builds/rendering pass; WASM/native/hardware not inferred.
- STALE_REPORTING uses age of accepted measurement, not proof of a disconnected
  TCP client or an electrically disconnected load. Pilot historical-source reads
  are available via scoped `source=PZEM_PILOT`; UI follows the active source.

## Preservation, CI and next gates

Original10 worktrees were compared by HEAD, branch, status, staged/unstaged binary
diff and tracked/nonignored file SHA256. All unchanged. Original CORS diff SHA256
`87d7fa2074af8751140cbad364ed2b67f966cbe6e9387e9fc2ad1963ebd6144a` preserved.
PR9–17 exact heads/bases and OPEN/Draft states unchanged. New canonical validation
trigger is restricted to that new branch, existing read-only jobs and exact push
SHA; no deployment steps or permission expansion. Actual CI results must be
retrieved after publication, including real Android build versus conditional skip.

Full local evidence is `/tmp/eazy-fyp2-continuation-20261130`; final source/evidence
manifests identify exact bytes. Private logins, tokens, keys, queues, builds and
screenshots are excluded from commits. Source, tests, review reports and sanitized
summary hashes may be published only to the authorized new development branch.

Continue firmware software under the explicitly UNVERIFIED assumptions authorized
by the user; no physical upload/actuation. PlatformIO core6.2.0 installed separately,
official Espressif32v8.0.0 metadata verified; normal registry HTTPS is proxy-denied
and bounded SDK package acquisition timed out45sec. No registry substitution or
TLS bypass. Host logic/tests and authorized genuine CI remain independent paths.

Keep financial P01–P11 policy, cloud resources/project/account access, IAM/Billing,
public endpoint/cost/legal decisions, real notifications/payments, physical safety
acceptance and main merge under their separate gates. Continue advisory AI,
notifications, isolated prepaid/control demo and academic evidence under the full
development authorization. Do not declare the overall project complete at M0/M1.

## First published exact-head CI and retained correction

Canonical push head `b561289f3e4846a39a6380724d2f477329ca6c96`,
[run46364463540](https://github.com/Thngyh/EaZy/actions/runs/46364463540),
finished **FAILURE**. Windows startup/timezone and backend regression job succeeded.
Foundation backend safeguards and genuine emulator step succeeded; Flutter tests
and Web build steps succeeded. Android conditional step succeeded, but metadata
alone does not establish whether an APK was actually built. No Android build or
device-execution acceptance is claimed from that metadata.

Flutter analysis failed. Local execution reproduced missing braces and an untyped
empty collection in `test/reports_pilot_test.dart`; the final analysis check had
been missed after the latest test additions. The two-line test-only correction
adds braces and `Map<String, Object?>` typing. No assertion, lint setting,
application behavior or dependency changed. Real local `flutter analyze` and both
report tests passed after correction. The original failed run is retained; a new
head must independently pass its checks.

Complete workflow logs and artifact download were attempted with normal GitHub
CLI access. Both redirected Actions log storage and artifact storage returned
HTTP403 under the enforced network policy. No TLS/proxy bypass was attempted.
Job/step status is verified API metadata, not a replacement for inaccessible logs,
JUnit counts or Android build output. Logs and JUnit retrieval remain blocked.
Original manifest identity before this test-only correction was
`a0ef4f82f6e8b7f5ca534d19555cc05d5fac4748c66378bdab3bb49e7cc54b38`.
The current source manifest records the corrected exact test bytes.


Correction head `ee999103b0e34ef6ee99bc86203584a8f35293eb` subsequently completed
[run46366461118](https://github.com/Thngyh/EaZy/actions/runs/46366461118) **SUCCESS**:
Windows job and foundation job succeeded, including Flutter analysis. The Android
step remains conditional: without its execution log, actual APK construction is
still unverified. This does not erase the failed first run or close concurrency
risks. A subsequent CI-only evidence helper records fresh JUnit counts and binary
hashes through normal Actions annotations to distinguish build from skip; full
logs/artifacts remain required where accessible.
