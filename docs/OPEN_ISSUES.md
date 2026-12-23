# Open issues and validation register

## Current Stage 5B documentation review — 28 October 2026

Stage 4 and Stage 5A are now merged; the earlier stage-status text below remains
historical context. The user authorized Stage 5B specification/readiness documents,
not financial implementation. The [specification](STAGE_5B_SPECIFICATION.md) and
[readiness review](STAGE_5B_READINESS.md) propose a bounded Custom simulation slice.
Every decision below is **PROPOSED / UNAPPROVED**; the table does not close the
underlying general product or production issues. Stage 5A arithmetic/effective-date
approvals remain limited to their original scope until explicitly extended.

| Proposal | Open decision / recommended direction | Related issues |
| --- | --- | --- |
| S5B-P01 | Isolated synthetic emulator evidence with immutable manifests and a binding/ingestion exclusion guard; normal PARTIAL telemetry remains preview-only. Alternative: separately approve reconciliation/coverage eligibility first. | OI-04/11/25/26/27 |
| S5B-P02 | Extend Decimal(50), bounded fixed-point values and cumulative HALF_UP sen to Custom simulated assessment; no TNB rounding claim. | OI-02/22 |
| S5B-P03 | Future-month-only rates for this first 5B slice; retain general Owner-selected effective dates as deferred segmentation work. | OI-03 |
| S5B-P04 | Per-period net assessed/collected/debt state; settle oldest period first using explicit allocation evidence. | OI-05 |
| S5B-P05 | Debt-first processing for transfer, approved direct Home top-up and Owner credit; no reinterpretation of finalized legacy operation replays. | OI-05/16 |
| S5B-P06 | Reject discretionary Home debit while debt exists and prepaid disable while credit/debt remains; preserve history and require explicit requalification. | OI-15 |
| S5B-P07 | Positive Home funding starts a cycle; debt-only funding stores zero reference and unavailable percentage, with no warning delivery in this slice. | OI-07/10 |
| S5B-P08 | Correct unpaid original debt first, then gross refund of collected excess; refund settles other debt before spendable credit, without resetting cycle. | OI-05/06 |
| S5B-P09 | Independent local operator allowlist plus current scoped Owner role and simulation guards; no public evaluator POST or automatic verifier privilege. | OI-19/21 |
| S5B-P10 | Bounded one-minute-target local due sweep/catch-up with retained evidence; no hosted scheduler, fabricated samples or final close. | OI-04/21 |
| S5B-P11 | Account signs, immutable billing collections, 12-open-period allocator cap and bounded numeric projections as specified; prove transaction bounds/indexes after implementation approval. | OI-05/18/22/28/29 |

General intra-month segmentation, late/reset telemetry reconciliation, coverage/overlap,
month close/correction deadlines, official TNB rules, production IAM/scheduler/retention
and real charging remain open. Approval of a synthetic simulation would not resolve them.

Stage 3 is explicitly authorized following merged Stages 0–2. Local simulator
telemetry, durable evidence, RTDB recovery and per-point observed usage are
implemented; production credentials/calibration, reset reconciliation, complete
period allocation, verified coverage and scaling remain open. Stage 4 and all
financial/control/deployment implementation require separate approval. See
[Stage 3 policies](STAGE_3_TELEMETRY.md) and [actual results](STAGE_3_REPORT.md).

## APPROVED REQUIREMENTS

The Stage 0 prompt is the authoritative initial baseline. Unknown details must
remain explicit; none permits changing the approved stack, roles, privacy,
financial safeguards or power-control limits. No application implementation or
physical deployment is authorized by this register.

## IMPLEMENTATION PROPOSALS — decisions to resolve

| ID | Unresolved detail / proposed direction | Needed before |
| --- | --- | --- |
| OI-01 | Obtain earlier FYP2 specs/original 24-decision register if they exist; reconcile without displacing this prompt's explicit rules | Historical numbering equivalence claim |
| OI-02 | Decimal precision/range, sen quantization and component rounding; candidate precision ≥28 and HALF_UP only if verified rules permit | Pricing/ledger implementation |
| OI-03 | Custom rate effective-date semantics, intra-month segmentation and retroactive edits; mode changes remain next period | Rate-change implementation |
| OI-04 | Midnight allocation, missing/late readings, provisional month close, grace/correction window and data-quality acceptance | Billing close implementation |
| OI-05 | Chart of ledger accounts, outstanding allocation across periods, permitted adjustments and reconciliation process | Wallet/billing implementation |
| OI-06 | Correction of unpaid assessment vs paid refund; proposal cancels unpaid obligation first and returns collected excess to Home without cycle reset | Refund implementation |
| OI-07 | Refill fully absorbed by debt leaves reference zero; define cycle/display behavior without claiming positive credit or dividing by zero | Credit-cycle implementation |
| OI-08 | Protected test-verifier identity, evidence uniqueness, self-verification/separation-of-duty, environment controls and audit workflow | Any test-credit minting |
| OI-09 | Auto Transfer equality, slider precision, rule ordering/fairness, eligibility snapshot vs fresh evaluation, re-arm after refill/insufficient funds, 100% behavior | Auto Transfer implementation |
| OI-10 | Warning timing relative to successful Auto Transfer; preserve once/cycle and most-severe crossing semantics | Notification implementation |
| OI-11 | Point coverage verification and overlap exclusion/allocation, including prevention of duplicate prepaid charging across overlapping points | Multi-point reports/billing |
| OI-12 | Device provisioning/authentication, command transport, revision persistence, trusted time, retry/backoff/expiry and reconnect handshake | Device/control implementation |
| OI-13 | Actual-state feedback hardware and safety-lock sources/release authority; define receipt vs physical confirmation | Physical-success claims |
| OI-14 | Optional Control Module vs required prepaid cutoff: capability gate/commissioning policy; monitoring-only device limitations | Enabling prepaid control |
| OI-15 | Prepaid enable/disable transition with credit, arrears and pending commands; no silent debt deletion | Configuration transitions |
| OI-16 | Tenant scope granularity, own receipt redaction/export after tenancy, Owner-managed settlement process and account lifecycle | Tenancy/history implementation |
| OI-17 | AI dataset consent/provenance, horizons, models, temporal validation, error/false-alert targets and cold-start policy | AI implementation/accuracy claims |
| OI-18 | Exact long-term aggregate and financial/billing/control/audit retention, privacy erasure obligations and backup lifetime | Retention deployment |
| OI-19 | Auth provisioning/role immutability, account recovery, current-tenancy lookup, immediate RTDB/stream revocation without stale caches | Identity/direct-live access |
| OI-20 | Tooling/package versions, Flutter state/router/chart libraries, Arial delivery/licensing and responsive breakpoints | Stage 1 implementation |
| OI-21 | Durable one-minute scheduler/worker platform, catch-up/failure policy, Cloud Run authentication and contention budget | Cloud billing integration |
| OI-22 | Validated numeric/name/amount bounds, API limits, operation-key retention and safe serialization across Python/Dart/Firestore | API/ledger implementation |

Defaults in proposal sections are candidates for review, not approvals. Resolve
the issues relevant to a stage before implementing affected behavior; Stage 1 can
start an approved skeleton without prematurely choosing financial policies.

## UNVERIFIED TECHNICAL ASSUMPTIONS — evidence to collect

| Area | Missing evidence |
| --- | --- |
| Official TNB tariff | Current Domestic General publications and applicability, EEI/AFA/taxes/exemptions, rounding and independent-point estimate interpretation; no tariff constants verified yet |
| Hardware | Exact PZEM/ESP32 revisions, counter precision/reset/overflow, sample quality, isolation/switching/feedback and persistent controller power |
| Firebase | Emulator parity, Firestore transaction/record limits and hot-wallet contention, RTDB revocation, throughput/cost and TTL lag |
| Cloud | Development/Staging/Production projects, IAM/secrets, Hosting/Cloud Run configuration, scheduler delivery and budget |
| Notifications | FCM web/Android permissions/background delivery and duplicate-display handling; no exactly-once transport guarantee |
| Design/assets | Only named Flutter theme verified; logos/images/other widgets not reviewed, Arial availability/licensing not proven |
| FYP1 audit | Original security/financial bug inventory unavailable; source import excluded and new invariant tests still required |
| Git transport | CLI API request blocked with Forbidden and HTTPS Git lacks credentials; connector is usable for authorized repository reads/writes |

## FUTURE DEPLOYMENT VALIDATION

Validate default-deny rules/IAM and current-tenancy security under concurrency;
official tariff golden vectors and audited journal reconciliation; backup/restore
without duplicate charges; one-minute scheduling and outbox recovery; telemetry
retention without evidence loss; environment isolation; accessible Flutter UI;
evaluated AI outputs; and safe controlled-load switching with appropriate hardware.

Real rental-property deployment requires separate safety/installation validation
and authorization. Stage 0 asserts no payment integration, validated tariff,
trained model, production security certification or physically commissioned device.

## Stage 2 review and deployment dependencies

- **IMPLEMENTATION PROPOSAL:** one active Tenant/property tenancy with up to 50
  units and 50 points, explicit independent grants. Scope amendments currently
  require end + new request/approval. Review larger scopes/amendment UX before
  broad deployment; multi-tenant units are supported now.
- **UNVERIFIED TECHNICAL ASSUMPTION:** production signup/account recovery,
  server-controlled role assignment and device proof-of-possession/credentials/
  ownership transfer remain unresolved. Only emulator operator fixtures exist.
- **FUTURE DEPLOYMENT VALIDATION:** Firestore indexes and transaction contention,
  source-of-time guarantees, quotas, scoped auditing/retention, join-code abuse
  across accounts/IPs, availability/backup and cloud adapter isolation.
- **IMPLEMENTATION PROPOSAL:** invitations default 24h (1–168h API range), 5 attempts
  per account per ten minutes; security limits are implementation choices for
  review, not newly approved product decisions. Codes are hashed and revocable.
- **FUTURE DEPLOYMENT VALIDATION:** query-heavy large properties need server-side
  search/filter UX. Current Flutter selectors cap auto-pagination near 5,000 rows.
  UID labels are deliberate minimal identity references; production display-name
  and tenant invitation consent rules need review.
- **IMPLEMENTATION PROPOSAL:** Stage 3 uses first-observation baselines, latches
  decreasing counters as quarantined, rejects out-of-order data and keeps boundary
  deltas unallocated. Physical reset/rollover and correction policy remain open.
- **FUTURE DEPLOYMENT VALIDATION:** Windows desktop execution, Android device UI
  runtime, font licensing/availability and human usability/accessibility review
  remain separate from CI compile/widget evidence. Owner Android stays planned.

## Stage 3 remaining decisions

| ID | Remaining decision / implemented safe subset | Needed before |
| --- | --- | --- |
| OI-23 | Production device credentials, proof of possession, enrollment/rotation/revocation and ownership transfer. Only local emulator operator ingestion exists; HTTP device routes absent | Physical/public ingestion |
| OI-24 | Actual sensor revisions, calibration/reference evidence, numerical precision/ranges, counter persistence/rollover, reverse energy and trusted time. Local bounds are software proposals only | Physical measurement claims |
| OI-25 | Reset/late-data reconciliation and immutable correction revision policy. Epoch is blocked on decrease; no automatic rebaseline/backfill | Complete usage and later Billing |
| OI-26 | Allocation across calendar/installation boundaries and outages. Exact retained deltas stay unallocated where crossing bins; all periods partial | Period assessments and close |
| OI-27 | Verified physical coverage topology and overlap exclusion. Per-point only; no Property total or additivity claim | Multi-point reporting/charging |
| OI-28 | Durable production projection worker, contention/cost/load sizing, batching, IAM and index review. Local bounded operator recovery and RTDB CAS only | Cloud scaling |
| OI-29 | 90-day detail TTL rollout, exact long-term checkpoints/replay/aggregate/issue retention, backups, privacy and correction evidence. Eligibility metadata only; deletion disabled | Irreversible expiry/deployment |

OI-12/19 remain unresolved for direct RTDB streams: deny-all clients and per-request
backend authorization are the Stage 3 solution; no claim of a revocable production
stream exists. Polling/UI evidence is separate from physical Android/browser E2E,
accessibility and human calibration checks. Historical Git transport limitations
above describe Stage 0/2, not a newly verified current authorization failure.

## Stage 4 review follow-up (27 October 2026)

Stage 4 implementation scope is now explicitly authorized. See
[wallet decisions and limits](STAGE_4_WALLETS.md) and [validation](STAGE_4_REPORT.md).
Remaining items: full Friendly Smart Home v2 screen-reference parity; federated
provider/device re-authentication validation; production IAM, retention, backup,
indexes, rate limiting and load sizing; future manual settlement/reversal policy.
Outstanding settlement, reference thresholds, automatic transfer and hardware
control remain deferred and are not enabled by wallet funding.


## Account registration candidate — 24 November 2026

OI-19 remains **PARTIAL / not cloud-accepted**. The local candidate adds Firebase
Email/Password registration/recovery and a separately privileged, coordinated
once-only role writer; see [account authentication](accounts/ACCOUNT_AUTHENTICATION.md).
Legal/provider policy, legacy eligibility migration, actual worker IAM/header
validation, delivery/Android UAT and the existing A1 exposure/cost gates remain
open. An isolated onboarding concurrency sample returned `[503,503]`; later
instrumented samples passed, which does not resolve that unclassified anomaly.
The historical Device Binding concurrency regression also remains OPEN and was
observed in the unchanged emulator test. No Wallet/Device logic or assertion was
changed to address either result. All implementation is local/unpublished.

24 November 2026 account follow-up: the user approved durable, self-only initial
registration intent before email verification (no role/eligibility grant), and
English Display names with common name punctuation. Missing unrecoverable signup
intent now blocks an implicit permanent-role default. Generic legacy approval is
preserved; the two disposable Staging users are for manual deletion, not migration.
A fixed ten-trial diagnostic retained Auth/Firestore/lock state before cleanup but
did not reproduce the historical onboarding double503; its original cause remains
OPEN. An explicitly injected post-claims finish failure reproduces double503 with
an uncertain intent and held lock, demonstrating one known path and safe recovery,
not proving the historical cause. Full local RTDB acceptance is possible using the
original jar and unchanged deny-all rules, with proxy/TLS settings preserved.
Device Binding concurrency remains OPEN despite a later passing integration run.
No Staging/Production acceptance or publication is asserted.

The follow-up ten-trial sample subsequently reproduced same-role double503 in
trials4 and5 with retained pre-cleanup state and transaction events: ten total
Aborted commits (five per caller), then DATABASE_UNAVAILABLE; zero claims writes,
no onboarding/lock record, original server signup intent retained. This classifies
a real pre-claims reservation retry-exhaustion path. Account-only replay backoff
now preserves the existing five-attempt budget; no Wallet/Device/shared-repository
change is included. The original uncaptured incident cannot be assigned this exact
cause retrospectively. All failing and passing validation rounds remain evidence;
public release still requires the revised report's complete acceptance gates.

25 November 2026 Web completion: signed-in release reload requires early, public
Firebase Web SDK emulator initialization before FlutterFire waits for restored
Auth. Responsive identity stream stability, initial protected deep-link routing,
navigation semantics and bounded email-send UX are covered in the focused
candidate; see [Web/session/environment contracts](accounts/WEB_SESSION_AND_ENVIRONMENTS.md).
The dated local completion report must distinguish executed Web checks from
Android/Windows, live hosted mail/action, actual cloud IAM, legal and public
abuse/cost prerequisites. Browser session restoration settings are not a universal
logout guarantee. No Staging/Production readiness or Device Binding closure is
implied by local passing runs; all original concurrency evidence remains retained.

25 November strict registration remediation: the user approved mandatory F-01
server-side durable intent and F-08 pre-verification timing. The local candidate
uses a pending/confirmed proof around an authoritative post-commit Auth read,
retains the first role on uncertain ordering and denies unsupported timing with
409. The worker independently verifies fresh-user proof; API legacy/cutover
configuration cannot override it. Initial verification email now follows backend
confirmation. Final exact-source tests and publication artifacts must be reviewed;
this entry is not cloud acceptance or Git-publication authorization. Older pending
or unattested roleless drafts need controlled review; do not automatically grant
roles or discard historical claims locks. Android/Windows execution, cloud IAM,
provider delivery/legal and distributed abuse/cost gates remain open. Device
Binding concurrency remains OPEN.


## 30 November 2026 — continuation and user-confirmed external action

The user supplied [autonomous software authorization v2.0](fyp-continuation/AUTHORIZATION_2026-11-30.md).
The new canonical candidate starts from PR #17 and remains **UNVERIFIED DEVELOPMENT
BASELINE — NOT MERGE READY**. Existing Wallet/Device Binding risks are not closed
by inherited CI conclusions. See [current execution checkpoint](fyp-continuation/CURRENT_STATE.md).

**USER-CONFIRMED COMPLETE — STAGING AUTH TEST USER CLEANUP**: the user reports
manually deleting the two disposable Staging Authentication accounts. This is not
independently verified, not a migration, and not authorization for another deletion,
real Auth/database inspection or cloud changes. Other accounts, Firestore/RTDB
records and deployment status remain unverified. Earlier dated entries above are
retained as historical evidence. Stage 5B P01–P11 and physical/cloud/human acceptance
remain separately gated; continue independent authorized software work.

## 30 November 2026 — bounded concurrency correction and Local telemetry integration

Wallet and Device Binding remain **OPEN, locally mitigated**. The new isolated
canonical branch preserves original PRs/worktrees and the approved Wallet P1
repository implementation. A fixed400-trial matrix reproduced natural read aborts
and commit-budget exhaustion; the separate correction sample retains one blocked
observer trial and99 complete passing trials. See the dated
[concurrency review](fyp-continuation/CONCURRENCY_REVIEW.md) and its evidence limits.
No successful rerun or CI result closes either historical risk.

PR11 telemetry is reconciled as Local opt-in only, with a dedicated verified-TLS
listener, immutable synthetic origin, scoped user reads and pilot financial
isolation. Genuine emulator/backend and Flutter desktop/mobile browser checks are
recorded in the continuation checkpoint. Staging ingress, real posting, external
notifications, AI execution and physical control remain disabled. Actual cloud,
ESP32 hardware, native runtime and human acceptance are independent gates.


## 30 November 2026 — additional transaction contention remains OPEN

Original join-approval, pricing-CAS, property-edit and alert-evaluation concurrency
checks exposed visible503 outcomes. Narrow opt-in pre-read pacing preserves the
five-attempt budget and all original scope/CAS/event/financial semantics. Final
bounded checks pass, but the failures remain historical evidence and are not
closed by green samples/CI. See the [extended review](fyp-continuation/EXTENDED_CONCURRENCY_REVIEW.md)
and its explicit pre-cleanup evidence gaps. Wallet and Device Binding remain OPEN.
No unsafe financial state was observed; Staging/Production readiness is not claimed.

## 2 December2026 — software-only stabilization evidence and limits

Hardware integration is deferred by the user, not an obstacle to independent
software stabilization. See the [current software checkpoint](software-stabilization/CURRENT_STATE.md).
Fifty new genuine Wallet and fifty Binding trials all met existing assertions with
complete pre-cleanup capture and unchanged five-attempt budget. Natural read/commit
aborts were observed; no new unsafe invariant occurred. Both historical risks
remain **OPEN / locally mitigated**, not permanently resolved. Additional synthetic
ambiguous-commit regressions retain visible503 and safe explicit replay/CAS behavior.

Original Android NDK archive error remains recorded; exactly one controlled
same-head recheck built an actual APK without toolchain changes. Raw original logs
remain inaccessible, so the precise corrupt-archive cause is not established.
Native Android execution is still resource-BLOCKED here, distinct from CI build.

Actual browser testing reproduced a workspace-tab reset and missing pending-startup
feedback. Narrow Flutter fixes and permanent tests are on the isolated new branch;
all intermediate failures, including a subsequently found initial-deep-link
regression in the new loading shell, remain preserved. The final software report
must use actual current-source results and continue to separate native/human/cloud/
financial-policy and hardware acceptance. No merge or deployment is authorized.

## 7 December 2026 — UI correction follow-up

- Property deletion/archive remains blocked in all current states pending the
  approved lifecycle/retention policy (OI-18). The new Owner-scoped review is
  read-only and never establishes absence of historical finance from absence of
  a current Wallet. [Exact boundary](uiux-consistency/PROPERTY_DELETION_POLICY_GAP.md).
- Android native visual verification requires actual Windows/device execution;
  Web touch and platform widget tests do not establish it.
- Larger UI density/navigation recommendations await approval and are not part of
  the seven fixes: [proposal](uiux-consistency/CLUTTER_ASSESSMENT_PROPOSAL.md).
- Historical Wallet and Device Binding concurrency risks remain OPEN; this patch
  does not alter retry/ledger/binding semantics or close them from green CI.

## V2 billing and wallet update — 21 December 2026

[Billing and wallet continuation](v2/BILLING_WALLET_CONTINUATION.md) records
verified Domestic General RP4 calculation evidence and the approved manual
outstanding-payment workflow. The following V2 validation items remain open.

- Verify and record each future applicable monthly AFA notice before finalizing
  that month's affected bills, and validate any new tariff or protection rules.
- Complete full Firebase emulator contention, native application and eventual
  deployment validation before release.

Property archiving with remaining Home Wallet credit is approved and implemented.
The Owner retains access to balance and history and independently arranges any refund.
