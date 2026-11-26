# EaZy FYP II — Non-AI Local Completion Report

**2026-11-26T09:35:13+08:00, Asia/Kuala_Lumpur. Overall: PARTIAL. Critical local Owner/Tenant → Monitoring → Cost → Alert demo: PASS. Staging/Production/hardware release readiness: BLOCKED.**

## Authority, baseline and preservation

APPROVED REQUIREMENTS: user's complete remaining non-AI application instruction dated26 November2026.
No commit, push, PR mutation, merge, deployment, cloud/Billing/IAM/real-user operation was authorized
or performed. Work is a reviewable **uncommitted** patch in `/workspace/EaZy-fyp-local`, detached at
PR16 **3d4cf1c1ec9489032a1359088b42eec8ab4a0e6d**, with verified ancestry.

Eight original worktrees have identical tracked/nonignored-untracked source/status/index snapshots.
Original CORS diff SHA-256 remains `87d7fa2074af8751140cbad364ed2b67f966cbe6e9387e9fc2ad1963ebd6144a`. PR13–16 remain open Draft
with their original exact heads/bases. Candidate index is empty. Common Git worktree registration
is the authorized isolation operation; preservation does not claim ignored SDK/build caches never
changed during tool execution. All original backend/Flutter test files and assertions are unchanged.

Code/test manifest digest: **`932109db4534ead2489cfd830b7fe24d6dd95c26110b53a5973ac1e409c26ef3`**; 18 executable/test files. Exact path/byte hashes:
[Changed code manifest](Changed_Code_Manifest.md). Complete patch/artifact hashes and commands are in
the external review manifest. No dependency/lockfile, Firebase rule, Wallet P1, shared transaction
retry, account security, management service, telemetry acceptance/accounting or pricing-service change.
`main.py` only composes the new router; existing A1 middleware/CORS/authorization remain intact.

## Existing versus newly completed features

| Workflow | Inspected baseline | Final local classification / change |
| --- | --- | --- |
| Registration, verification, intent, worker, login/logout/reset/profile | Complete locally | Complete; preserved F01/F08/F09, claims boundary and account-only contention backoff |
| Property/room/point create/edit | Complete | Complete; reused existing API/services/Flutter forms, no duplicate domain implementation |
| Hashed invitation/expiry/limits, request and explicit approve/reject | Complete | Complete; same implementation, no automatic point access |
| Tenant termination/current scope/cross-property denial | Complete | Complete; actual same-token browser denial clears report/routes |
| LOCAL_TEST_ONLY provisioning/binding/history | Complete locally with OPEN concurrency risk | Reused operator boundary; no public ingress or production credentials |
| Original Python virtual meter scenarios | Complete | Reused; one opt-in `--evaluate-alerts` hook, defaults unchanged |
| Accepted readings/epochs/checkpoints/RTDB recovery | Complete | Unchanged exact source; actual projection recovery, rejects/quarantine and zero observations tested |
| Hour/day/month partial aggregates | Complete | Unchanged exact accounting; no overlap totals or fabricated missing bins |
| Custom fixed-rate monthly non-posting preview | Complete; future-month policy | Connected to reports; preserved Decimal/revision/future-month semantics |
| TNB calculations | Blocked / unverified | Still Blocked; no TNB number or official-bill claim |
| Rules, detections and scoped history | UI Only / Future | Complete for local demonstration: four deterministic rules, current scope, cooldown/dedup and immutable policy/event evidence |
| Reports | Partial, delegated to Monitoring | Complete focused local page: Today/7 days/month trend, monthly preview evidence, loaded point-alert history |
| Owner/Tenant Home | Partial actual property summary | Existing scoped summary retained; useful report/alert navigation added without invented totals |
| Notifications | Future | Local in-app point detection history only; no FCM or external delivery |
| Wallet/ledger/local simulated payments | Existing local implementation | Preserved byte-for-byte; finance disabled in this demo; no actual payment processing |
| Supply/relay/Auto Transfer | Future | Remain Future/disabled, physical state UNKNOWN |
| AI/ML/prediction | Future/excluded | Not implemented/enabled |
| Android/Windows, real hardware and cloud UAT | Blocked without resources/acceptance | Still Blocked for this candidate |

Detailed pre-change audit: [Feature audit](Feature_Audit_and_Plan.md).

## Exact implementation scope and safety

New `alerts` module uses the existing service/repository/serializable transaction pattern. Current
Owner can configure at most four unique bounded rules, with CAS revision checks. Current authorized
Owner/Tenant may read/evaluate only their point. High power and sudden increase use accepted W;
sustained high requires sufficient consecutive accepted samples in the current binding, no gap/
stale/quarantine bridge; missing reporting is a separate CONNECTIVITY condition in seconds.
Evaluation reads at most128 samples, produces immutable create-only events and policy versions,
retains thresholds/duration/cooldown/event time/point/binding/provenance, and suppresses duplicate
anchors/repeated polls inside cooldown. Historical DETECTED is not a current fault or supply claim.
There are no external side effects inside retried callbacks, financial writes or relay commands.

Local/Staging OpenAPI contracts remain identical, preserving the old A1 assertion; Staging alert
operations explicitly return403 before repository work and UI remains unavailable there. This is
not an authorization to expose or enable new cloud endpoints.

Reports reuses only scoped usage/monthly preview APIs and point alert history. Consumption baselines
without a measured delta display Unknown. Integer sen and exact server Decimal text are displayed;
charts use doubles only for decorative bar proportions, never money or energy authority. Monthly
cost is labelled separately from day/week trends, with rate/aggregate revision and partial coverage.
Two real browser accessibility defects were corrected with isolated semantics containers around the
existing property dropdown and point tiles, retaining original control types and all old tests.
A decorative arrow that triggered an unavailable external symbol font was replaced with `to`.
No TLS, font trust, proxy or network allowlist change was made.

## Actual validation and failures

| Check | Actual result / qualification |
| --- | --- |
| Backend full non-emulator regression | **697 passed**,38 emulator cases deselected; actual JUnit `backend-final.xml` |
| New permanent alert coverage |31 unit cases plus1 genuine emulator case; negative/malicious input, role/current scope, Staging denial, quality, bounds, cooldown, concurrency and immutable history |
| Ruff / format / mypy |PASS;89 formatted Python files checked; mypy51 source files |
| Real Auth/Firestore/RTDB source suite |**37 passed / 1 failed**; original hardcoded8081 denial URL refused connection; all preceding Wallet200/200/idempotency/ledger assertions passed |
| Same Wallet case, temporary one-URL port copy |**1 passed**, all original assertions preserved, actual modified application source on18081; not an untouched full-suite pass |
| Original simulator/main demo |PASS; seven actual increasing observations, plus8 additional original scenarios on a separate point |
| Flutter analysis / complete tests |No issues / **142 passed**, including14 new report/alert/semantics/baseline regressions; original128 unchanged |
| Actual Web release build |PASS, real `lib/main.dart`; served JS SHA-256 **`9d954c207ac2013ca4ba61d338eaaf67dcfb76939ff4d315ced4998eb7e4f21f`** |
| Genuine Firebase Web SDK |HTTPS200, original trusted proxy/trust configuration, actual namespace/seccomp Chrome sandbox; no unsafe flags or SDK fixture |
| Genuine fresh Owner/Tenant account Web regressions |PASS; actual signup/verification/private worker/dashboard/relogin/reset/profile; all three repeated against the final source-matched release; transient503 is an explicit test fault, not closure of the historical double503 |
| Final actual FYP browser |**OWNER1440px PASS (7 steps); TENANT390px PASS (7 steps)**; native roles/screens, no unexpected page errors or extra external hosts |
| Actual stale/quarantine |Elapsed-time STALE and QUARANTINED shown in real browser; supply UNKNOWN; no fake zero/off inference |
| Same-token revocation |Actual Owner termination, Tenant report refresh denied, protected subtree cleared; no stale cost/history retained |
| Android / Windows |**BLOCKED**: no SDK/adb or Windows runner; no APK/device/Windows execution claimed |
| Repository safeguards / patch reconstruction / original preservation |Recorded in final review manifest; no staging/publication |

Tests ran against the candidate using the existing locked environment; Flutter application/test
bytes match the temporary SDK workspace. Complete command/exit ledger, JUnit, safe logs, ARIA trees,
network proof, screenshots and pre-cleanup state are retained. Existing deprecated SDK warnings and
Wasm dry-run/font-family build notices do not mean Wasm/native acceptance; no warnings were bypassed.

Failed attempts remain explicit: new-test wrong403 code expectation; old A1 route-parity regression;
new error-layout defect; browser semantics/scroll/role-driver failures; unwanted symbol-font request;
original Wallet fixed-port failure; routine lint/format/working-directory authoring errors. Later
passes do not erase these records. [Failures and limitations](Failures_and_Limitations.md) explains
what was corrected and what remains blocked. No test assertion was weakened, no503 concealed and
no rerun is presented as permanent closure of a financial concurrency defect.

## Reconciled local demonstration evidence

The new synthetic Owner/Tenant/outsider register through real emulator password APIs, persist intent
before verification, apply genuine emulator verification actions and use the independent privileged
worker. Owner creates a property, Room A, shared/private points, and approves only explicit tenant
scopes. Unapproved, outsider, hidden-point and Tenant configuration requests are denied.

The original virtual meter records **0.027000000 kWh** observed partial consumption. The explicit
synthetic historical fixed rate is RM0.50/kWh: **RM0.0135 unrounded → 1 sen rounded**. No obligation,
Wallet deduction or ledger posting follows; all six financial collections compare identical before/
after the demo. Rule detections include HIGH_POWER/POWER_INCREASE/SUSTAINED_HIGH, then actual stale
CONNECTIVITY events. Duplicate evaluation creates no repeat under the same anchor/revision. Policy
edits during UI validation retain old event thresholds and immutable rule versions.

Synthetic pre-cleanup snapshot: 7 accepted readings,
7 checkpoints,3 aggregates,
6 immutable policy revisions and11
point events. The tested tenancy is **ENDED** after deliberate
revocation acceptance. Auth verification/claims/lock/profile evidence is sanitized; passwords, OOB
codes, tokens, private logins and raw emulator exports are excluded from the review archive.

Reproduce with [Local demo runbook](Local_Demo_Runbook.md). Increasing plus normal/reduced/zero/
network-retry/stops/out-of-order/invalid/counter-reset scenarios use the original simulator. Actual
screenshots cover both role views, report/cost, rule edit/history, stale/quarantine and revoked scope.

## Remaining release blockers and FYP status

The practical local critical chain is demonstrable and regression-tested. Overall **PARTIAL** retains
unexecuted native/hardware/cloud acceptance and conservative product limits; it does not describe a
failed local critical chain or authorize publication.

- Historical **Device Binding concurrency OPEN**. Uncaptured historical onboarding double503 remains
  retrospectively unattributed; current passing samples do not close it. Wallet P1 and original
  five-attempt retry/error semantics are unchanged.
- Current fixed-rate scheduling is future-month-only; the numeric current-month demo requires the
  explicitly recorded historical synthetic fixture. No TNB tariff verification or complete bill.
- 128-sample explicit/operator-driven detection, stable-ID history pagination, first-page report
  history and no advanced delivery/acknowledgement/export remain transparent limits. No continuous
  electrical fault guarantee or predictive AI accuracy.
- Real hardware needs secure authenticated provisioning/ingress, calibration, counter/reset/epoch
  reconciliation, offline buffering/timing and coverage/installation acceptance. Physical control
  remains disabled and requires an independent safety/authorization/confirmed-state design.
- Android SDK/device, Windows and future Staging UAT remain independently required. Existing public
  API abuse/cost decisions, IAM/private-worker invocation, real project/password/email/legal settings
  and approval gates remain open. No prices or hard RM30 cap are invented.

**Stop at local review. No commit/push/PR update/merge/cloud resource or deployment has occurred.**
