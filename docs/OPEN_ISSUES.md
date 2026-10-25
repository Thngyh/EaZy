# Open issues and validation register

Stage 1 update: local tooling versions, module layout and emulator ports are
implemented and recorded in [local development](LOCAL_DEVELOPMENT.md). OI-20 is
partially addressed; review follow-up obtains a genuine Flutter package lock and
native Android sources from an authorized GitHub runner. Arial validation and
Windows desktop execution remain unverified; exact SDK/database runtime outcomes
are in the Stage 1 report. OI-19 has real emulator identity and
current-role verification, but no tenancy/stream/provisioning policy is resolved.
All financial, control, tariff and AI issues remain open. Stage 1 authorization
does not authorize these later implementations.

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
- **UNVERIFIED TECHNICAL ASSUMPTION:** a binding's energy_epoch isolates replacement
  identity, but no telemetry baseline/counter validation exists yet. Stage 3 must
  resolve reset/overlap/late-reading policies without resetting point history.
- **FUTURE DEPLOYMENT VALIDATION:** Windows desktop execution, Android device UI
  runtime, font licensing/availability and human usability/accessibility review
  remain separate from CI compile/widget evidence. Owner Android stays planned.
