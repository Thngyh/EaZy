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
