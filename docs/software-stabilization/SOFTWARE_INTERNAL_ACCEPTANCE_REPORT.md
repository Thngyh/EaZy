# EaZy software internal stabilization and acceptance

2 December2026, Asia/Kuala_Lumpur. This report records software-only work under
[the current user instruction](AUTHORIZATION_2026-12-02.md) and v2.0 restrictions.
It is a pre-publication evidence snapshot; final Git head/PR/CI receipts identify
publication without a self-referential source hash. **No full FYP, deployment,
physical, real-payment or cloud acceptance is claimed.**

## Concrete corrections and integration scope

Historical candidate PR18 at `17002aeffab82e2da15d7cd4b027f7d4f5b43f30` was verified
Draft/main before work. New isolated worktree `/workspace/EaZy-software-stabilization`,
branch `feat/software-internal-stabilization`. Main, PR9–18, Static Preview and the
original eleven worktrees remain preservation targets, not integration destinations.

Only production Flutter presentation/navigation changes are proposed:

1. In PropertyWorkspace, creating a monitoring point or refreshing destroyed the
   DefaultTabController with the loading subtree, returning the user to Units.
   Actual browser screenshot/API201 and two initially failing390/1100-width cases
   reproduce it. The controller now sits outside FutureBuilder. The chosen tab
   survives refresh; original loading/error branches still remove private data.
2. Main previously awaited Firebase bootstrap before mounting any application UI.
   A real cold browser remained blank at startup. The exact network cause is not
   established. SecureStartup now displays the existing LoadingView while one
   original initialization attempt runs, exposes the application only on success,
   and retains the original sanitized error message. Configuration validation still
   precedes Firebase, and no timeout, automatic retry, fallback identity, Auth/
   claims/persistence order or authorization policy changes. A real SDK request
   hold/release case proves progress before genuine SDK completion, then completes
   normal Owner/Tenant workflows. The SDK is never replaced with a fixture.
   An intermediate temporary Navigator consumed the initial Account deep link;
   original registration cases caught it. The final pending/error boundary has no
   Navigator, and a fourth permanent startup regression preserves the initial route.
   Fresh final Owner20/Tenant22 lifecycle groups plus both fixed-template cases pass.

Backend application code, Wallet P1, five-attempt adapter/pacing, account-only retry,
CORS, A1 hardening, rules, dependency locks, firmware and yellow/white Material3
remain preserved. Test tools reuse the normal `lib/main.dart`, gateways and API;
there is no alternative demonstration application or fake Firebase SDK.

## Android original failure and one controlled recheck

[Android evidence](Android_Controlled_Recheck.json) distinguishes external supplied
error text from independently retrieved metadata. User supplied original NDK
side-by-side28.2.13676358 `ZipFile unknown archive` / sdkmanager exit1. Original
complete attempt1 logs remain Forbidden/zero bytes. Failed push46690804848 and
successful original PR46690849586 both used ubuntu-24.04 but distinct runners.

One predeclared `gh run rerun46690804848 --failed` recheck ran at exactly17002ae.
Attempt2 passed foundation, Linux937/Firebase43 and actually built APK157365293
bytes, SHA256 `6dc42b7b450c3faccbb39c1513a73f291b50fb8b90575531a6a1b3b2604d4cc6`.
The first failure remains preserved. Results are consistent with a transient NDK
installation/archive problem, but absent failed bytes/checksum/full log prevent
conclusive attribution to network transport rather than another installer cause.
No Gradle/AGP/Kotlin/Flutter/NDK version, TLS/trust/proxy, dependency or CI test
change was introduced. New candidate-head CI must be separately verified after
publication; the17002ae recheck does not compile the later UI source.

## Wallet and Device Binding: scoped findings, no false closure

The fixed100 genuine-emulator trials executed all planned samples without
replacement, setup/observation loss or unsafe invariant. All100 include actual
sanitized Auth, database and SDK transaction-phase evidence before cleanup.

| Scenario | Actual outcomes | Natural aborts | Maximum callbacks / operation |
| --- | --- | --- | --- |
| Wallet50 |50 PASS,0 FAIL; duplicate approvals200/200, same transaction; competing transfers200/409, replay unchanged |116 commit,1 read;1 successful rollback |3 of original5 |
| Binding50 |50 PASS,0 FAIL; assignment200/409, one active binding and consistent versions/epoch/audit, financial state unchanged |52 commit;50 successful rollbacks including domain conflicts |3 of original5 |

See [all trial outcomes](Concurrency_Validation.json) and the
[predeclared plan](Predetermined_Validation_Plan.json). These are bounded local
observations, not production incidence estimates or proof of permanent reliability.
Historical Wallet and Double503 Device Binding risks remain **OPEN / locally
mitigated**. Preserve prior natural failures and their documented missing capture
limitations; no passing sample overwrites them. No new application defect justified
changing financial or binding semantics in this phase.

Original permanent39 P1 tests and pacing/lifecycle/access tests remain unchanged.
All75 original test files are byte-identical; AST checks preserve all original
assertions in the four modified browser helpers.
Three additional service regressions use the genuine SDK retry decorator with
explicitly synthetic transport: atomic writes commit and the acknowledgement is
lost. Service503 remains visible, with no internal replay; explicit Wallet same-key
retries preserve exact transaction/balances/immutable ledger. Binding explicit
stale-CAS retries return409 and require reconciliation, not a fabricated200; one
assignment remains. They complement prior client-HTTP-response-loss tests rather
than claiming real server transport fault injection.

## Same-app combined profile and financial distinctions

A new permanent genuine-emulator test enables approved Local manual Wallet
simulation, analysis and fictional control together in the existing app. Actual
Auth, scope and transactions produce one new manual funding ledger. The Tenant's
real simulated Personal Wallet remains10000sen while independent fictional control
credit becomes15000sen. Analysis, persisted evaluation, duplicated notification
refresh, read state and mock delivery leave the financial fingerprint unchanged.
Revoking the tenancy denies analysis/inbox/control with the same token while the
Tenant retains their own Personal Wallet. [Pre-cleanup evidence](Combined_Profile_Evidence.json).

No pilot kWh-to-wallet posting, unapproved denominator/cycle/crossing, Auto Transfer,
physical command or real payment is introduced. Pricing remains the approved
non-posting Custom-rate/partial-observation preview.30/10 messages remain labelled
presentation templates; they are not an automatic threshold policy. Finance,
Device Ingress, AI and physical execution remain disabled for real Staging.

## Actual regression and runtime evidence

| Check | Status / executed evidence |
| --- | --- |
| Backend complete non-emulator |PASS940; original assertions retained |
| Full genuine Auth/Firestore/RTDB |PASS44, no failure/skip; includes combined profile |
| Flutter current full |PASS181; static analysis PASS |
| Current genuine JS release Web |PASS, normal entrypoint and explicit Local flags; WASM/font warnings retained, no WASM claim |
| Genuine core management/Wallet/session |PASS final-source Owner6/Tenant4 groups, desktop1440/mobile390; real SDK-held loading then normal auth; one expected ledger, balanced/no duplicate, binding unique |
| Current accounts / reports |PASS all4 fresh/template account cases; PASS report Owner/Tenant including original eight quality simulator scenarios |
| Current telemetry |PASS Owner/Tenant using real HTTPS ingestion, stale/revocation and financial isolation |
| Current control / analysis |PASS both Owner/Tenant for each, real UI/API; final frozen-source matrix reports all4 suites exit0 |
| Deterministic AI evaluation |PASS: parsed results exactly reproduce the preserved synthetic evaluation |
| Ruff/mypy/repository safeguards |PASS actual CI-scoped Ruff/format,78-source mypy,55-file Dart formatting and repository checks; final allowlist recheck required |
| New exact-head Windows / Android CI |PENDING publication; historical external CI distinguished above |
| Native Android runtime |BLOCKED on this cloud host: no adb/emulator/sdkmanager/SDK/KVM. User has Windows/local Android resources; [exact handoff commands](WINDOWS_ANDROID_VALIDATION.md) supplied, not yet executed evidence. APK is not runtime acceptance |
| Windows Flutter runtime |NOT EXECUTED; hosted Windows backend is separate |

Commands, exit codes, logs, source/artifact hashes and all failure receipts stay in
`/tmp/eazy-software-stabilization-20261202`. The final sanitized evidence manifest
selects shareable evidence; private logins/tokens/OOB/database exports never enter
Git or the review source archive. No failed sampling trial is replaced by green.

The real telemetry path remains synthetic client → verified TLS listener →
FastAPI → immutable Firestore evidence → RTDB projection/recovery → read API →
normal Flutter. Full suites cover invalid measurements/timestamps/replay/conflicts,
projection recovery, scopes, security and non-billable pilot isolation. Measurements
are labelled synthetic; no ESP32/PZEM acquisition claim is made.

## AI, notifications and reports: limits kept explicit

[Reproduction receipt](AI_Reproducibility.json) and [full controlled evaluation](AI_Evaluation.json)
fix actual model source, seed, chronological splits and results. The learned ridge
wins the controlled autoregression test (MAE0.075746kWh versus last-value0.090785);
a seasonal baseline wins the weekly dataset and last-value wins the constant tie.
This is actual model evaluation, not an independent real-world accuracy estimate.

The revised statistical cases reproduce3 controlled spikes/no benign weekly false
positives and one added weekly spike. Original16 benign weekly false positives of
the earlier method remain historical evidence. These design-informed cases do not
establish population sensitivity/specificity or appliance/fault identification.

Analysis preserves partial coverage and unknown missing days,42 consecutive-day
technical minimum, explicit forecast date/target and no household completeness or
savings promise. Histories are controlled operator aggregates, not70 actual acquired
days. Notifications are per-recipient, durable, scope-checked and mock-only; no FCM
execution is in this phase. Reports remain Today/7-Day/Monthly per-point observed
usage with non-posting estimated cost. No official TNB bill or unapproved export.

## Remaining decisions and recommendation

See [reserved decisions](DECISIONS_REQUIRED.md), [future hardware handoff](HARDWARE_INTERFACE_HANDOFF.md)
and [the software runbook](SOFTWARE_DEMONSTRATION_RUNBOOK.md). Hardware is deferred, not a reason to abandon remaining
software checks. Cloud/Billing/IAM/real users/FCM/real payments/physical operation and
merge are outside this phase. RM30 remains a planning target, not a cap.

**Current determination: PARTIAL.** Local regression and completed browser suites
pass; native Android session/verification-return/device behavior has not actually
been executed. User-confirmed Windows resources have a detailed command handoff,
not prefilled acceptance. Local Windows Flutter/runtime is also not executed.
All14 genuine SDK browser cases now pass on the final app; the core case also
checks visible loading while the real SDK is held/released and captures actual
ledger/binding state before cleanup. New-head CI is checked separately at
publication. Historical
Wallet/Binding risks remain OPEN despite bounded mitigation evidence. No software
result grants merge, hardware or cloud authorization; full FYP verification and
Staging/Production readiness are not claimed.

[Exact command and browser evidence](Validation_Evidence.json), [source manifest](Source_Manifest.json),
[preservation receipt](Preservation_Prepublication.json) and [original assertion checks](Original_Assertions.json).

## Evidence integrity and publication boundary

[Failure index](FAILURES_AND_LIMITS.md) includes all product regressions, observer/
fixture failures and blocked downloads. A failed immediate STALE check was caused
by genuinely fresh data, then a missing original quality-scenario setup was found;
both original assertions and natural elapsed-time checks remain. The account input
helper now confirms native focus/value privately after bounded real scrolling.
It never logs passwords or substitutes a synthetic form/SDK.

Fourteen critical hashes, all73 backend source files, eleven preservation worktrees
and PR9–18/main/Static Preview were checked unchanged. The original CORS binary
diff SHA256 is87d7fa2074af8751140cbad364ed2b67f966cbe6e9387e9fc2ad1963ebd6144a.
The repository remains PRIVATE. Additional lint of the old account script reports
exactly the same eight E501 findings as17002ae under the explicit backend config;
no suppression or unrelated rewrite hides them. Existing CI scope is clean.

The source manifest excludes itself to avoid a circular hash. The publication
receipt separately identifies its SHA256, exact commit, complete changed-file list,
Draft base/head, actual new-head CI and post-publication preservation. No wheel,
APK, Web bundle, evidence ZIP, logs, keys or private synthetic login enters Git.
This report is the reviewed local snapshot; external exact-head CI receipts update
its publication status without claiming that an older CI run validates new source.
