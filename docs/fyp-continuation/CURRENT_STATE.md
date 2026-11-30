# FYP2 continuation checkpoint

30 November 2026 (Asia/Kuala_Lumpur). **DEVELOPMENT CANDIDATE — NOT MERGE / RELEASE READY**.

## Source and preservation

- Worktree `/workspace/EaZy-fyp2`; canonical `integration/fyp2-completion`.
- Starting base `32c6f8772d58554f8ef08c248db00009112caab0` (PR17). M0 committed
  `055d76f4a4b64a5c3fd3f06d692e504d14138406` after exact staged738-case validation.
  M1 committed `3537b593c4438563273ccb287334d83e0c802885`. CI commit and first
  new-branch push follow; no remote publication yet at this checkpoint.
  Do not reapply existing patches.
- Main verified `15037f05be3bf746e841bfebe6fafb9a3f7cad0f`. PR12–16 already
  ancestors of PR17; do not import them again. PR11 telemetry is reconciled from
  `f55837c119976555d24ab054228c5b446366ce1f`; PR10 overlaps, do not duplicate.
- Static Preview remains separate `594f211e6ba2231c75936321b471d106b008672f`.
- Ten original worktrees rehashed unchanged. Original CORS diff SHA256
  `87d7fa2074af8751140cbad364ed2b67f966cbe6e9387e9fc2ad1963ebd6144a` unchanged.
- Read-only GitHub check confirms PR9–17 heads, bases, OPEN/Draft states unchanged;
  repository remains private. New canonical remote branch absent before publication.
- Snapshot index_sha256 is the staged binary diff hash, not Git index-file bytes.
- User authorization v2.0 content preserved as LF-normalized Markdown in
  AUTHORIZATION_2026-11-30.md; AUTHORIZATION_PROVENANCE.json records normalization.
  Original uploaded CRLF source SHA2569a20a0315918d5d02044b23839edbc8214b80f93d8f31679852e0aee24b86128.
- Named initial assessment file was not located; current facts reconstruct the
  available source/evidence rather than invent that missing assessment.

## Executed and failed checks

- Initial baseline697 non-emulator pass; with initial tools706, later774, current
  **778 passed /40 emulator deselected** (`final-m0m1-backend.xml`).
- Current complete genuine Auth/Firestore/RTDB suite **40 passed**; earlier
  pre-mitigation M1 run38 pass/1 failure at original Wallet [200,503] assertion.
  Retain failure; original39 Wallet P1 and59 Staging security cases all executed.
- Flutter **154 passed**, analyze pass, normal main.dart release Web build pass.
  No Flutter entrypoint replacement or Static Preview integration. JS build has
  existing Firebase WASM-dry-run and Cupertino font warnings; WASM not accepted.
- Ruff format/check, mypy65 source files, Markdown/secret-pattern safeguards pass.
  Lockfiles/dependency versions untouched. Later docs/tools require final checks.
- Initial offline uv lacked cached mypy wheel, then normal frozen installation
  succeeded. First baseline attempt therefore lacked pytest (setup failure).
- Auth readiness probe initially used unsupported GET /accounts405; corrected to
  genuine GET /config. Later launcher now refuses nonempty prior evidence dirs.
- Native Windows/Android local runtime not available; not claimed passed. New
  canonical-only push CI trigger prepared to execute actual hosted checks.

## M0 concurrency — local mitigation, historical risks OPEN

Initial fixed source matrix400 genuine trials, all completed and retained:

| Source | Wallet pass/fail | Binding pass/fail |
| --- | --- | --- |
| main15037f0 |39/11|49/1|
| PR13b6e67de |44/6|47/3|
| PR1732c6f87 |48/2|48/2|
| candidate (same PR17 production source) |37/13|48/2|

Source exports, frozen observer and predeclared plans under evidence directory.
All used current frozen SDK2.34.1, CLI15.34.1, Firestore1.22.0/RTDB4.11.2;
not a historical dependency reproduction or controlled performance benchmark.
Real read Aborted and commit Aborted exhaustion observed; max5 callbacks per
repository operation. No natural begin/rollback failure observed. Provider logs
contain lock-timeout/conflict classes. No observed financial invariant violation.
Binding zero-result snapshots lack complete independently reconstructable pointer
fields; do not overclaim. Full discussion: CONCURRENCY_REVIEW.md and JSON summary.

Narrow correction: management/contention.py paces only WalletService.run and
DEVICE_ASSIGNMENT_CHANGED callback replays before their first read. Four waits
25–50/50–100/100–200/200–400ms, <=750ms total. No extra retries/transactions;
original repository/SDK retains five attempts. Approved Wallet P1
management/firestore.py and accounts/transactions.py bytes unchanged. No financial
arithmetic, permissions, error hiding or uncertain-commit behavior change.

Separate fixed post-correction sample: Wallet trial1 has valid HTTP/financial
state but Auth observer rejected alternate11099 port; remains OBSERVATION_BLOCKED.
No replacement. Only remaining wallet2–50 ran:49/49 complete pass; binding1–50:
50/50 pass. Real aborts still observed (122 commit+5 read Wallet;57 binding commit).
All99 complete trials have pre-cleanup Auth/DB evidence. Source manifest at that
sample0dcd6cbd6bf55da7bec69f7920d1bc2bd4fdd1d13b313f203572b47ebb36f2de;
later diagnostic/client/UI additions are not covered by that earlier manifest.
Injected89-case budget/response-loss/account group and3 additional binding
exhaustion/revocation tests pass; injected events are separate from natural evidence.

Matrix startup initially EADDRINUSE between revisions; preserved main100 and only
resumed unstarted revisions. Socket state was not captured; TIME_WAIT only likely.
POSIX probe permits closed sockets; Windows uses exclusive binding. Live-listener
rejection tested. No unrelated process killed. All8 cells finished; supervisor0
is not a claim every child test passed. Final collector exports normalized hashed
binding pointers and tests no-op state even without successful HTTP; one genuine
new collector smoke passed. It does not replace initial samples.

## M1 telemetry / genuine Flutter vertical slice

PR11's18 non-composition files imported deliberately; main/config reconciled while
preserving accounts, claims-read-only normal API, CORS, Staging security and RTDB
cloud hardening. Local opt-in listener only, no device route on normal API;
Staging/Production rejected including copied profile objects. Synthetic origin
reserved by trusted Local operator and immutable through credential rotation.
Pilot epochs/aggregates excluded from Stage5A pricing; no financial writes.

Data origin, sensor status, reporting freshness and unknown physical supply are
separate. NO_DATA/RTC failure cannot label old accepted values current. Baseline-only
usage is unknown. Reports distinguish pilot usage and simulator cost. Existing
four deterministic rules read matching source epochs; no ML claim. Generic
historical-roleless account logic and initial registration role intent unchanged.

simulator/device_client.py reuses real DeviceBatch/ACK schemas, explicit private
verified TLS, original sequence/time queue, atomic replace, strict ACK/reading-ID
validation, fault retention and explicit replay. No token stored. CLI requires
Local demo opt-in, hidden interactive token and trusted synthetic binding origin.
20 client unit cases and genuine TLS/emulator integration pass; no SD hardware
power-loss durability claim.

Actual headless Chromium156 + real Firebase Web SDK12.12.0 against loopback only:
- desktop Owner1440 and mobile Tenant390 login/dashboard, TLS-ingested pilot data,
  NO_DATA warning, pilot/simulator pricing isolation, private point scope,
  logout/login **PASS** (web-second).
- expanded test confirmed empty data and real elapsed-time STALE; first Tenant
  revocation check failed because5sec window was shorter than10sec poll. Keep FAIL.
- corrected observer waited for actual404 poll; **both roles PASS**, old values
  cleared, same-token revoked read404, refresh retained identity but not revoked
  access (web-revocation-observed). No product polling or assertions weakened.
- first attempt lacked Playwright in application venv. Existing host Python with
  Playwright1.62 used; no new app dependency. Initial setup failure retained.
- SDK CDN normal HTTPS200 verified; runtime enforced policy spec/observed19 allows
  www.gstatic.com. No TLS/proxy/trust changes. Browser unexpected network/pages0.
- permanent portable backend/tools browser harness executed: both roles PASS,
  full stale/revocation/refresh checks. PTY session10373 finished; do not repeat.
  Evidence state browser-emulators-permanent, output web-permanent. Do not duplicate.

Temporary secondary launcher accidentally reused m1-full-emulators directory;
its startup/private logs/manifest were overwritten by later sessions. Original
JUnit and command/test logs, all matrix and browser evidence remain preserved.
New launcher refuses recorded nonempty state. Initial normalized smoke had wrong
manifest path and stopped before first trial; corrected one-trial smoke passed.
Do not omit these limitations from reports.

## Tools / evidence / next

All commands/exit codes/JUnit/source snapshots under
`/tmp/eazy-fyp2-continuation-20261130`; private logs, credentials, queues, build
outputs and screenshots stay out of Git. Shared installed Firebase CLI path:
`/workspace/EaZy/node_modules/.bin/firebase` (read only). Canonical backend venv
backend/.venv; Flutter3.47.8 at /tmp/eazy-flutter-3478-toolchain/flutter;
PUB_CACHE=/tmp/eazy-flutter-3478-toolchain/pub-cache. Cloud root workspace ready.

At most2 major packages. M0 implementation/sampling finished with OPEN risks;
M1 final evidence/publication checks then M2 firmware. M0 and M1 committed; CI commit / first new-branch push pending.
Next: inspect permanent-browser result, final diff/security/manifest and preservation;
commit canonical-only validation CI trigger separately;
push only new authorized development branch normally; observe exact-head CI.
No final consolidated main Draft until integration candidate ready; no main merge.
Then continue M2, not stop at one commit/CI. Original PR9–17 untouched.

M2 discovery examined15 EaZy refs and supplied attachments: no firmware path found
in inspected sources (not a claim all prior source absent). g++ available; cmake
not found. User replied30Nov: “先继续使用假设” — use explicitly UNVERIFIED software
board/GPIO assumptions while physical outputs remain disabled; no firmware upload
or mains action. No need to ask the same question again.

PlatformIO6.2.0 canonical PyPI metadata verified; >=Python3.9. User-owned tool venv
/tmp/eazy-fyp2-firmware-toolchain installed successfully (session50338 finished). App locks
unchanged. PlatformIO registry HTTPS normal-trust probe hit ProxyError (host absent
from enforced allowlist); do not bypass proxy/TLS or substitute registries. Record
actual package-manager failure before asking for any narrow network change; continue
host logic/tests and use authorized genuine CI build if appropriate. Read runtime
Packages skill before installs (already read). No scanner/system package installed.

## Still independently gated

No real Firebase/project data read/write, no production eazy-1d9af access, no actual
accounts, cloud provisioning, IAM/Billing/deployment, paid notification/payment,
physical upload/actuation, main merge/auto-merge. Stage5B P01–P11 remain proposals;
only approved posting contracts and isolated synthetic non-posting demo allowed.
User-confirmed manual deletion of2 disposable Staging Auth users is recorded as
USER-CONFIRMED COMPLETE, not independently verified or repeated. Hardware, actual
cloud, Windows/Android runtime, legal/console/cost approval and human UAT separate.
Remaining AI, notification, isolated prepaid/control demo and academic evidence
phases require continued implementation under full user authorization; no completion
or Staging/Production readiness claim yet. Keep goal active and durable checkpoints.

Latest M1 report: M0_M1_LOCAL_VALIDATION.md. Permanent harness PASS complete.
Bounded SDK install (session89271) timed out45sec; direct registry probe confirmed
proxy-denied403. Official Espressif32v8.0.0 metadata read via GitHub API, not installed
via an alternate registry/URL. PlatformIO telemetry disabled, strict proxy SSL true.
M0/M1 code/tests now locally complete; commit/push preflight and exact-head CI next,
then M2. Source manifests must be generated before source publication.

M0/M1 source manifest: a0ef4f82f6e8b7f5ca534d19555cc05d5fac4748c66378bdab3bb49e7cc54b38; 222 source/config files.

Publication checkpoint: M0 055d76f4a4b64a5c3fd3f06d692e504d14138406; M1
3537b593c4438563273ccb287334d83e0c802885. Both committed after local source/tests
preflight. No existing PR or original worktree changed. CI workflow commit follows
this checkpoint; get actual HEAD/remote/Actions state rather than assuming results.

## Published development head — 30 November

Normal first push succeeded: integration/fyp2-completion at
b561289f3e4846a39a6380724d2f477329ca6c96 (CI commit; parent M1
3537b593c4438563273ccb287334d83e0c802885). Remote SHA independently matched.
Only this new branch pushed; no PR created or historical PR modified, no main merge.
Exact-head push workflow46364463540 in progress:
https://github.com/Thngyh/EaZy/actions/runs/46364463540 . Do not call it PASS yet.
Preserve execution logs/outcomes; continue M2 while CI runs. Avoid another push
that cancels this run before exact-head evidence is collected.

Canonical worktree was clean at push. This checkpoint edit is subsequent local
documentation, not published yet. M0/M1 sources still match the published manifest.

User's “先继续使用假设” authorizes explicitly labelled development assumptions
only; physical mapping/outputs remain unverified, inactive and unapproved.
Firmware phase reads C3–C9 complete. Core6.2.0 installed in own venv; SDK registry
probe proxy403 and pio pkg install espressif32@8.0.0 timed out45sec. Telemetry off,
strict proxy SSL true, no registry/CA/proxy change. Host g++ ready, no firmware
module created yet. Next: create clean versioned core with bounded durable queue,
sequence/ACK/reboot/fault cases, protocol tests and disabled hardware defaults,
then genuine ESP32 compilation where authorized toolchain is available.

## Superseding CI and firmware checkpoint

Run46364463540 at b561289 finished FAILURE: Flutter analysis caught missing
braces and empty-collection type in reports_pilot_test.dart, reproduced locally.
Earlier local analysis did not cover that final test addition. Fixed only those
lints; actual analyze and2 report tests PASS. Preserve the failed run. Windows
startup/timezone/backend job SUCCESS; foundation backend/emulators/tests/Web steps
SUCCESS by API metadata. Android conditional step SUCCESS is not proof of an APK.
Normal GitHub CLI workflow-log/artifact downloads failed at enforced storage
HTTP403; exact execution counts/Android real-build evidence remain unavailable.
No security/network bypass. Test lint correction + source manifest/report publish
next, firmware explicitly excluded from that commit.

Firmware module now exists UNTRACKED and INCOMPLETE: portable PZEM/decimal/date/
CRC/record core compiled with strict host compiler; no host suite or ESP32 build
claim yet. Arduino main is inactive scaffold; hardware-confirmed flag false and
no physical actuator GPIO. Continue durable queue/ACK/reboot/fault core and actual
contract tests. Local PlatformIO platform package acquisition remains BLOCKED.

## M1 CI resolved / M2 compile publication

Exact published ee999103b0e34ef6ee99bc86203584a8f35293eb passed workflow46366461118:
https://github.com/Thngyh/EaZy/actions/runs/46366461118 . Both foundation and
windows-timezone SUCCESS. Earlier b561 analysis failure remains retained. Full
logs/JUnit storage access still blocked403; Android conditional step success is
not proof of actual APK build. New workflow supplements logs with accessible
non-secret annotations after executed JUnit suites / real binary existence checks.
No assertion changes or environment skip promoted to PASS.

M2 software implementation now includes portable core, SD/RTC/PZEM/OLED/Wi-Fi/HTTPS
adapters, inactive main, empty private config template and separate pinned toolchain.
48 actual native C++ tests PASS with ASan/UBSan; emitted60-event mixed-status batch
accepted by actual backend schema. Arduino adapters NOT locally compiled; local
registry denied, no bypass. Firmware CI job compiles real target without upload.
All physical initialization still blocked by kHardwareConfirmed=false; no actuator
GPIO. SD power-loss/FAT durability not claimed; ambiguous replacement fails closed.
New firmware CI publication next; preserve old complete run, no cancellation.
All10 original worktrees rehashed unchanged before this publication. App source/
critical hashes unchanged; manifest extended only with scripts/ci_evidence.py.
Continue M2 compile/fix/software integration, then M4/M5 independent software work.
Do not stop whole project at this checkpoint; goal remains active.
