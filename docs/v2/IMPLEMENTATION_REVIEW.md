# EaZy V2 implementation and validation review

**V2.0 follow-up:** this review records the 13 December snapshot. The
subsequent V2 financial/UI changes, merged Staging and regression PRs, and
Spark presentation are indexed in [current status](CURRENT_STATUS.md).
The original counts, limitations and manifest below remain dated evidence.

13/12/2026, Malaysia. **Overall determination: PARTIAL.** This is a locally
implemented, emulator-only software candidate. It is not Staging, Production,
native Android or physical-hardware acceptance. No remote branch, PR, deployment,
cloud resource, real account, live payment or hardware operation was performed.

Worktree: `/workspace/EaZy-v2`. Branch: `feat/eazy-v2-implementation`.
Exact baseline: `ef62585bfbb4d84764c513372b72e8bbcdf121ad` (PR20).
The [Master Specification](MASTER_SPECIFICATION.md) and subsequent
[explicit implementation authorization](IMPLEMENTATION_AUTHORIZATION.md) govern
this work. Conflicting historical product and branch instructions are superseded;
nonconflicting security and financial protections remain mandatory.

The complete final file list and SHA-256 values are in `Source_Manifest.json`.
Executed command receipts, test counts, build digests and evidence locations are
recorded in `Validation_Evidence.json`. Private raw evidence remains under
`/tmp/eazy-v2-20261213`; it is deliberately excluded from Git. Local implementation
and documentation commits are authorized; publication remains separately gated.

## Final executed results

Backend: **997 passed**. Genuine Firebase Auth/Firestore/RTDB suite: **61 passed**.
Flutter: **237 passed**, analysis clean; Ruff and strict mypy passed. The genuine
release Web application passed Owner/Tenant registration, tenancy, verified Demo
payments, manual transfer, Owner simulated Stop/Restore, Tenant action denial,
Usage/AI/inbox, profile, password reset and ten responsive checks. The final
pre-cleanup state has exactly three reconciled balanced transactions: Personal
RM8.00, Home RM22.00. Physical supply remains Unknown. Firmware host:49 tests plus
the60-event backend schema contract passed. Native Android/Windows and actual
hardware acceptance remain BLOCKED. No current GitHub CI was triggered.

The final frontend also blocks legacy Tenant Usage when its V2 internal scope is
unavailable; it neither selects an arbitrary point nor attempts a null binding.
Permanent negative widget coverage validates that gate. Secondary alert copy uses
Property language while retaining the original APIs and rule engine.

## Requirement classification and implemented behavior

| Component | Classification | Result and retained boundary |
|---|---|---|
| Registration, verification, login/reset/profile | RETAIN / MODIFY UI | Existing account services, immutable role intent and independent claims writer retained. Profile and Security use the same forms in contextual Account routes. English-name validation remains as previously selected by the user. |
| Authentication, CORS, public API hardening | RETAIN | Configuration, A1 security middleware, Firebase rules and protected response policies unchanged from the baseline. No role or permission relaxation. |
| Property foundation | MODIFY / COMPLETE | Required name, optional address, usage and billing mode. Self-use cannot be Prepaid. One automatic internal point, idempotent atomic creation, versioned edits and current authorization. |
| Ordinary Room/Unit/Point/device catalogue actions | REMOVE from current consumer flow | New public Unit/Point creation is rejected. No normal scope picker or device catalogue. Trusted legacy fixture/import helpers remain internal; legacy records are preserved. |
| Legacy multi-point records | DEFER migration / RETAIN history | No silent collapse, ownership assignment or live migration. Legacy Property mutation/removal requiring V2 scope integrity is isolated for review. |
| Tenancy | MODIFY / COMPLETE | Direct Property approval resolves the internal point. A global UID membership guard plus existing grants and legacy membership checks enforce one active Property; multiple Tenants can share a Rental. Expiry, entropy, usage and revocation protections remain. |
| Meter and telemetry | RETAIN / adapt scope | Authorized contextual bind/replace/disconnect. Existing counter epochs, quality, provenance, replay and RTDB projection retained. Assignment is not connectivity or physical supply. |
| Custom pricing and electricity billing | MERGE / COMPLETE supported slice | The existing pricing engine and Wallet ledger now perform cumulative assessment differences, partial collection, Outstanding, simple arrears-first funding, month close and verified simple same-period surplus refunds. No second balance or billing engine. |
| TNB numeric pricing | DEFER / BLOCKED | All required tariff components remain product requirements. No fabricated tariff constants or Custom fallback. Official applicability, rates and rounding are not verified. |
| Wallet and Demo Payment | MODIFY / COMPLETE | Tenant Personal Wallet; shared Prepaid Home Wallet; Owner direct Home funding; manual Tenant transfer; recent-auth Owner adjustments. User confirmation creates intent only; independent authenticated verifier posts via the original approval boundary. |
| Historical Owner Personal Wallet | RETAIN read-only / DEFER disposal | No new funding or approval into legacy Owner Personal Wallets. Existing records are not erased or reassigned. New Owner Personal Wallet access remains unavailable. |
| Auto Transfer | REMOVE | No current navigation, execution, scheduled movement or balance-triggered Personal Wallet debit. Automatic Home electricity assessment is separate from manual transfers. |
| Prepaid control | MERGE / COMPLETE simulated slice | Persistent policy uses the actual Home Wallet ledger. Owner Stop, safety, overdue and zero-credit restrictions dominate. Restore requires positive credit and acceptable fresh source evidence; noRM10 minimum. Physical state remains Unknown. |
| Owner navigation and overview | MODIFY / MERGE | Exactly Home / Properties / Account. All-property overview with actual scoped status, requests and attention information; no unsupported cross-property sums or summed personal credit. One accessible Property entry and vertical contextual actions. |
| Tenant navigation and Home | MODIFY / MERGE | Exactly Home / Usage / Account. Current Property overview and canonical Usage presentation inline. Shared Prepaid balance and Add Credit link to the existing My Wallet/manual-transfer flow. My Wallet works without tenancy. |
| Usage and Reports | MERGE | Today / Week / Month, recorded kWh, valid power, available estimated cost, trend/history, AI Insights and Advanced Details. No independent Reports primary destination. Missing data remains Unknown. |
| AI | RETAIN / COMPLETE integration | Existing42–90-day forecast pipeline, median/MAD weekly checks and four deterministic alert rules. Three consumer sections, honest insufficient-history states, advisory only. No new model, paid API or lowered history gate. |
| Notifications | COMPLETE event wiring | Durable outbox and scoped inbox, read state and bounded fanout. Join decisions, funding, shared financial events, credit, bills, simulated supply, reporting/recovery and applicable anomalies. Mock delivery only; noFCM claim. |
| Safe removal | COMPLETE supported V2 slice | Owner confirmation, atomic dependency checks and soft deletion. Active tenancy/meter/funds/debt/pending/unknown evidence block removal. History/audit remains; retained Owner wallet history and receipts are read-only. |
| Android / Windows / physical integration | DEFER acceptance / BLOCKED environment | No native execution claimed. Firmware host logic tested separately; real actuator, wiring and safe electrical acceptance remain separately gated. |

## Financial correctness and conventions

The authoritative charge is the cumulative Decimal assessment rounded at the
whole-sen boundary with precision50 and ROUND_HALF_UP. The new charge is current
assessed minus previously assessed, never minus previously collected. Available
Home credit and unpaid liability are separate. Assessment, ledger entries,
progress and immutable evidence commit in the same original transaction boundary.

Partially unpaid assessment creates an internal receivable counter-entry, keeping
ledger sum zero and available credit nonnegative. A supported funding operation
settles the single unresolved bill first, then leaves any remainder as available
Home credit. Personal funds move only on an explicit authenticated transfer.
Insufficient Personal funds cannot clear Outstanding: all balance and ledger
validation precedes settlement updates.

Close settles supported remaining charges from Home credit and records one
immutable closure. A seven-day deadline is persisted once when unpaid amounts
remain. The documented convention is **overdue only when now is strictly later
than due_at**; equality is not yet overdue. Duplicate close does not create another
liability, refund or deadline. Simple same-period downward correction can cancel
unpaid assessed excess and refund verified collected excess; changed source/rate,
intervening adjustment, multi-bill/cross-period or ambiguous allocation is blocked.

Credit observation occurs inside every committed V2 Home Wallet revision, so a
low-credit dip followed by recharge between worker polls is not missed. Thresholds
are RM15/RM10/RM5. A fall crossing several thresholds emits one event for the lowest
crossed threshold, while recording all crossings. A threshold re-arms after credit
rises above it. Initial known low credit is reported honestly; RM0 emits the
exhaustion event instead of multiple low-credit events. No usage-history or AI
minimum gates these alerts.

Supply commands retain desired, queued, expired/superseded, last simulated
acknowledgement and physical Unknown distinctions. Acknowledgement rechecks current
credit, overdue, safety, binding and freshness. Expired commands can be reissued
without duplicate transition notifications. Quarantined or unaccepted pilot source
evidence cannot authorize restoration. No command endpoint reaches an actuator.

Demo confirmation never constructs a privileged actor from a configured UID.
The independent local worker verifies a real Emulator ID token, current role and
verifier whitelist. Its own identity is onboarded through the same serialized
claims writer. An ordinary caller cannot approve, mint credit or supply a verifier
identity. Rejection, repeated decisions, revoked scope and legacy Owner Personal
funding have permanent negative coverage.

## Data compatibility and privacy

No existing collection is erased and no live-data migration runs. V2 uses additive
Property fields and private operational/evidence collections: property request
idempotency, global memberships, billing periods/assessments/closures/settlements,
credit alert state, supply policy/actions, meter reporting state and durable
notification events. Stable internal points continue to serve existing telemetry,
pricing, ledger and authorization services. Existing legacy fixtures are imported
through trusted test helpers because their public creation contract is retired.

Immutable ledger/evidence protections cover the new assessment, closure and
settlement records. Current Property authorization remains on all operational
reads and mutations. Removal atomically contends with binding, approval and
funding through the same Property/point records. A removed Property disappears
from ordinary lists without a cascading delete or an Archive Management Centre.

Tenant Home history pages underlying records before privacy filtering, retaining
pagination even when a page becomes empty. Private contributor identity is never
added to the public projection. Shared history/bill payment evidence excludes other
Tenants' private funding, labels filtered views as incomplete and rechecks current
tenancy. Own Personal history remains independent of tenancy. Owner historical
Home Wallet reads after removal are separately read-only; normal scope and all
postings remain denied. Exceptional legacy fund disposal remains unapproved.

Notification intent commits with the domain event. Bounded post-commit
materialization is restart-safe; a new hash ID cannot be missed by a permanent
watermark. Fanout has a recipient cursor, does not assign old shared events to
future tenants, and inbox reads recheck current access. Delivery is explicitly
in-app/mock-only. Notification failure cannot undo a completed financial posting.

## Test changes and retained assertions

No existing Wallet P1 retry tests or the Firestore transaction runner were
rewritten. The original five-attempt budget is unchanged. Baseline hashes and a
function AST comparison are retained in the critical-preservation evidence.
A1 security tests, Firebase rules, account writer/services, forecast model and
backend/Flutter locks are unchanged.

Legacy management/pricing/wallet emulator setup now uses a clearly identified
trusted legacy import helper. It does not reopen retired public APIs. SDK doubles
were extended with query support required by the new global membership check.
The original concurrent approval `[200,200]`, balanced immutable ledger,
revocation, replay, recent-auth and failed-transfer assertions remain.

Only superseded product expectations changed: Owner no longer creates a Personal
Wallet; ordinary Room/Point creation is denied; navigation has three destinations;
Account is an expandable menu; normal entry starts at consumer login rather than
the technical foundation screen. Flutter revocation and sign-out tests still
require open dialogs and cached protected pages to disappear. New coverage also
requires the Property entry's semantics to expose a real tap action.

## Observed failures, fixes and evidence limits

All unsuccessful local attempts remain in the private evidence directory and
command index. They are not replaced with a successful rerun:

- Initial backend failures exposed obsolete legacy public-creation fixtures and
  incomplete SDK query doubles. Fixtures were isolated; public security and
  financial assertions were retained. A subsequent tool subprocess import failure
  was fixed using the repository-qualified test-helper import.
- New Flutter empty-state layout produced an unbounded-height error. The empty
  card is now bounded. Periodic refresh no longer supplies a Future-returning
  setState callback or resets a successful view during each pending refresh.
- A genuinely relevant UI regression left Meter dialogs on the root navigator
  after logout. New dialogs use the protected nested navigator; revocation polls
  continue under modals, and the unchanged clearing assertions pass.
- Self-review found the initial auto-verifier path lacked independent identity
  proof. It was replaced before delivery by intent-only confirmation and an
  authenticated verifier worker. Earlier pre-correction financial trials are
  retained but are not used as final evidence.
- Real Web exposed an Owner call to a Tenant-only global join-request route.
  Owner summaries now query only their own Property request lists.
- Browser harness assumptions about old navigation, merged semantics, first-field
  position, asynchronous code generation and input focus caused additional
  failures. The harness now follows the real controls and clipboard response,
  checks actual focused values, and retains all business assertions. An explicit
  accessible Property action was added. These selector/timing failures alone do
  not establish a financial or database defect.
- The first full61-test emulator run had56 passes and five failures in a new
  membership test setup, before its concurrent approvals: that new test mistakenly
  expected201 for the unchanged join-request endpoint, which correctly returns200.
  The setup assertion was corrected to the exact existing API contract; the
  `[200,409]` race and single-active-tenancy assertions were not weakened. All
  ten financial trials and the funding/removal race passed in that run.
- Additional negative tests reproduced mode conversion treating missing/invalid
  financial evidence as sufficiently clear, and allowing a pending request to lose
  its Rental management context. Conversion now rejects unknown wallet/orphaned
  ledger evidence and pending joins, without deleting funds or resolving requests
  on behalf of the user. The six negative cases are permanent regression tests.
- An initial preservation comparison used collapsed untracked directory status.
  Repeating with the baseline's `--untracked-files=all` scope verified identical
  original files and Git state; no source restoration was needed.
- A firmware command mistakenly targeted Python test discovery, which reported
  no tests. The actual portable C++ sanitizer runner was then executed; only its
  real results count as firmware host validation.

The genuine Web journey uses normal `main.dart`, Chromium, the real Firebase Web
SDK over verified HTTPS, local Auth/Firestore/RTDB, FastAPI and independent
onboarding/financial workers. It never supplies synthetic Firebase SDK responses.
Its Virtual Meter fixtures are explicitly simulated domain ingestion, not actual
PZEM measurement. The current-month UI correctly has no effective price or bill;
future-clock billing evidence is a separate genuine-emulator test, not a claim
of current measured charges.

## Remaining blockers and independently gated actions

1. **Current-month start:** newly created Properties cannot backdate the existing
   future-month Custom policy. Immediate/intra-month charging needs a separately
   reviewed allocation rule, or normal operation must wait for the scheduled month.
2. **TNB numerical verification:** normal HTTPS probes of the official MyTNB tariff
   site and ST site returned CONNECT403 under the enforced network policy. Energy,
   capacity, network, EEI, retail, AFA, KWTBB, SST, exemptions, applicable dates,
   submeter interpretation and rounding need authoritative evidence and golden
   tests. No prices or official-bill equivalence are invented.
3. **Complex financial cases:** multiple Outstanding bills, cross-period/late
   corrections, changed period source/rate, adjustment/refund interactions and
   exceptional legacy balances remain blocked for policy review.
4. **Native platforms:** Linux widget platform simulation is not Windows execution.
   No Android SDK/adb/device/emulator or genuine Windows machine was available.
   APK/native and Windows acceptance are BLOCKED, not passed by historical CI.
5. **Actual hardware:** official PlatformIO platform acquisition failed with
   HTTPClientError. No mirror/trust bypass was attempted. Host C++ validation is
   separate from ESP32 compilation or physical acceptance. Wiring, PZEM calibration,
   RTC/SD/offline recovery, actuator/interlocks and observed state need independent
   evidence and separate upload/switching authorization. Hardware flags stay safe.
6. **Known concurrency risks:** historical Device Binding concurrency remains OPEN.
   Passing bounded financial trials does not prove Wallet contention permanently
   resolved. Earlier account-onboarding contention reports are not closed merely
   by passing these new registration journeys.
7. **Cloud/public release:** project configuration, IAM/invocation, distributed abuse
   and cost decisions, email/password policy, legal/privacy review, Staging UAT and
   production/hardware acceptance remain independently gated. No live acceptance
   is implied by Local tests. Git publication itself is not authorized by this gate.

Use the [demonstration runbook](DEMO_RUNBOOK.md) to reproduce the authorized Local
slice. Review the final machine-readable evidence and source manifest before any
future publication request. No merge, deployment or physical operation follows
from this report.
