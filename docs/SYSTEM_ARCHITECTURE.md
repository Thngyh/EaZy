# System architecture

**V2.0 current architecture:** Flutter, FastAPI, Firebase Auth/Firestore/RTDB,
server-authoritative ledger and independent billing/onboarding workers are
integrated. See [V2 status](v2/CURRENT_STATUS.md) and
[Spark Staging and presentation](v2/SPARK_PRESENTATION_RUNBOOK.md) for the
PC-hosted HTTPS API and scoped gateway. The stage-specific architecture below
records the original baseline and proposals.

Stage 3 adds `backend/src/eazy/telemetry/`: strict models/API, independent
continuity validation, transactional ingestion/aggregation service, projection
port and RTDB emulator adapter. The operator-only `simulator/` invokes real
validation/storage; no application telemetry POST route exists. Firestore
acceptance/checkpoints/aggregates/intent commit together; RTDB CAS happens after
commit and has bounded recovery. Flutter reads scoped APIs only. See
[implemented telemetry architecture/policies](STAGE_3_TELEMETRY.md).
Stage 2 management boundaries below remain in use; financial/control/AI modules
remain future proposals.

Stage 2 status: `backend/src/eazy/management/api.py` owns transport/Pydantic
models (`models.py`); `service.py` owns domain rules, current scope and atomic
transitions; `ports.py` defines Repository/UnitOfWork protocols; `firestore.py`
implements the emulator-only SDK adapter and current ScopeRepository. Stage 1
identity/settings/logging remain shared. Flutter management calls authenticated
REST only; direct Firestore/RTDB rules stay deny-all. See
[actual schema](DATABASE_SCHEMA.md) and [report](STAGE_2_REPORT.md). Later modules
below remain architectural proposals, with no hidden background workers.

## APPROVED REQUIREMENTS

Flutter/Dart provides responsive Owner Web, planned Owner Android and Tenant
Android using shared widgets and design tokens. FastAPI/Pydantic exposes
`/api/v1/...` in a Python modular monolith with Service and Repository layers.
Firebase Authentication supplies identities; Firestore persists business records;
RTDB supplies live telemetry; FCM sends notifications; Emulator Suite supports
local development. Intended cloud targets are Firebase Hosting for Flutter Web
and Google Cloud Run for FastAPI, with Development, Staging and Production
configuration and identical application logic.

AI uses Python/scikit-learn. Hardware is ESP32 EaZy Core plus PZEM measurement,
with optional physical Control Module. No Node.js/React/SQLite backend or other
stack substitution is authorized. Firebase CLI dependencies, if needed later,
are tooling rather than business services. See [requirements](PRODUCT_REQUIREMENTS.md).

## IMPLEMENTATION PROPOSALS

### Trust and data flow

Flutter authenticates with Firebase Auth and calls FastAPI with a verified ID
token. FastAPI validates token issuer/audience/expiry, resolves current role and
resource membership, then invokes Services. Services own invariants; Repositories
encapsulate Firestore/RTDB/identity adapters and transaction contexts. Flutter
never writes balances, tariff assessments, command authority or tenancy directly.

Authenticated device ingestion enters a bounded ingestion API, is validated and
deduplicated, and writes durable accepted energy evidence before billing may use
it. A recoverable projection publishes latest readings to RTDB. RTDB is a live
view, not the financial source of truth. Separate accepted cumulative checkpoints
and assessment input snapshots survive the 90-day detailed-telemetry window.

An authenticated scheduler requests one-minute billing evaluations from the same
Services used locally. Durable Firestore outbox records decouple committed state
from FCM delivery, report jobs and device command delivery. Worker restarts,
duplicate scheduler invocations and retries are expected. There is no atomic
transaction across Firestore, RTDB, FCM and a physical device.

### Module boundaries and dependency order

| Module | Owns | Depends on / invariant |
| --- | --- | --- |
| Authentication | Identity verification and single application role | Firebase Auth; no Both role |
| Property and Tenancy Management | Properties, units, join requests, current membership | Authentication; Owner-scoped approval and immediate revocation |
| Monitoring Points and Devices | Stable point identity, coverage, bindings, prepaid capability | Property/Tenancy; physical topology and device epochs |
| Telemetry Ingestion | Device validation, sequence/epoch deduplication, quality flags | Device binding; accepted cumulative evidence only |
| Usage History and Aggregation | Hour/day/month materialized usage, disjoint report sets | Validated telemetry; no overlapping totals |
| Electricity Pricing | Immutable custom/TNB versions and policy selection | Point and time policy; verified tariff evidence |
| Monthly Billing | Cumulative assessments, closes, corrections and arrears | Pricing, energy checkpoints, Financial Ledger, Home Wallet |
| Personal Wallet | Tenant-private available funds | Auth, Financial Ledger; cannot be debited twice |
| Home Wallet | Per-point credit, arrears, refill cycles and thresholds | Point, Financial Ledger; prepaid-only charging |
| Financial Ledger | Immutable journal, balanced postings, operation keys | Transaction infrastructure; integer sen and audit links |
| Manual and Automatic Credit Transfers | Eligibility, all-or-nothing transfers, trigger results | Current tenancy, both wallets, Ledger; deterministic idempotency |
| Power Control | Locks, desired revisions, commands and confirmed state | Committed credit/transfer outcome, Owner scope, device binding |
| Notifications | In-app events, audience, FCM outbox/delivery attempts | Committed domain events and current permissions |
| Reports | Authorized usage/cost/contribution projections | Aggregates, assessments, shared-ledger view; no private source leakage |
| AI Analysis | Predictions, anomalies and energy-saving insight artifacts | Quality-controlled history, pricing, model version; no control authority |
| Audit and Security | Correlation, immutable audit events, redaction and operations policy | Cross-cutting; no credentials or unnecessary personal data in logs |

Dependency order is foundational identity/security → tenancy/point/device identity
→ telemetry/aggregation and ledger → pricing/billing/wallet services → transfers
→ control/notifications → reports/AI. Services call explicit interfaces, never
another module's database internals. Billing and transfers may participate in a
shared transaction coordinator without becoming mutually recursive services.

### Transaction boundaries

| Operation | Firestore atomic set | External work after commit |
| --- | --- | --- |
| Approve join | Request, current scope ownership, membership, audit | Notification outbox delivery |
| End tenancy | Membership/revocation version and audit; rules made effectively inactive by membership check | Bounded cleanup disables all associated rule records and subscriptions |
| Manual transfer | Current membership + rule/operation lease reads, Personal/Home balances, arrears settlement, journal, new cycle, result, outbox | Threshold/control reevaluation and notifications |
| Test top-up verify | Operational privilege, verification request state, unique evidence key, Personal balance, journal, audit | Receipt notification |
| Billing evaluation | Point/period policy, validated checkpoint, previous assessment, delta obligation, Home available/arrears, journal, trigger event, outbox | Transfer evaluation then control reconciliation |
| One automatic transfer | Event/rule attempt record, fresh membership and rule, both wallets, debt, journal, cycle, point financial version | Continue bounded processing for this root event |
| Final zero-credit decision | Financial version, eligible-rule processing status and current locks, desired revision, audit/outbox | Device command dispatch |
| Owner Stop/Restore | Ownership, locks, latest financial/version state, desired revision and audit | Dispatch latest command |
| Device acknowledgement | Device/command identity, expected revision, observed state/evidence | Projections/notifications |

Firestore may retry transaction callbacks; callbacks have no FCM sends, command
delivery, RTDB writes or non-deterministic identifiers. Use stable operation IDs
and immutable journal entries. Large tenancy-rule cleanup is not one unbounded
transaction: the changed membership is the immediate deny condition, and cleanup
is resumable. Rules are logically disabled at revocation even before each record
is updated. No transfer can pass without re-reading membership in its transaction.

Final cutoff intent must serialize against incoming credit and configuration
changes. A successful later refill invalidates older pending commands through a
new desired revision. Delivery/ack races cannot be eliminated at the physical
boundary; reconcile and show honest observed state rather than claiming global
instantaneous switching. See [power specification](POWER_CONTROL_SPECIFICATION.md).

### Environment parity and deployment topology

| Concern | Development proposal | Staging / Production direction |
| --- | --- | --- |
| API | Local FastAPI process, same service modules | Cloud Run with runtime service identity |
| Auth, Firestore, RTDB | Emulator Suite with `demo-eazy-local` project | Separate Firebase projects and restricted rules/IAM |
| Billing schedule | Local one-minute scheduler adapter | Authenticated durable scheduler/worker, exact platform unresolved |
| Notifications | Recorded fake-delivery adapter | FCM; validate web/Android support and delivery limits |
| Device | Software simulator after approval | Validated provisioned EaZy Core and optional Control Module |
| Flutter Web | Local development server | Firebase Hosting after explicit deployment stage approval |

Emulator and cloud selection is explicit; local mode must fail closed rather
than fall back to a production project. Production rejects emulator settings and
unverified tariff/control enablement. Instance-local timers alone are unsuitable
for Cloud Run scheduling because instances scale down and duplicate work.
Stages share calculations, state transitions and repository interfaces; only
configuration and infrastructure adapters differ.

### Errors, auditing and observability

Pydantic rejects malformed input before Services. Domain exceptions map to stable
API errors. Authorization failures never expose other tenants' records. Stale
versions cause explicit conflicts; retryable infrastructure failure is distinct
from a completed operation whose response was lost. Outbox retries use bounded
backoff and durable attempt state; exhausted deliveries are visible operational
failures, never rolled-back ledger entries. Log correlation IDs and opaque domain
IDs; redact tokens, credentials, raw payment evidence and sensitive personal data.

Monitor one-minute scheduler lag, validation rejections, stale telemetry,
unreconciled billing checkpoints, ledger reconciliation, transfer conflicts,
command age/expiry and notification delivery. Audit user identity, scope, action,
reason if supplied, result, policy version and time for sensitive mutations.

### AI isolation

Train and infer in Python/scikit-learn using authorized aggregates. Candidate
baselines: seasonal/recent-usage prediction and robust statistical anomaly
scores, then evaluated ML alternatives. These are proposals, not selected models.
Persist model/data-window version, metrics, generated-at time, uncertainty/data
quality and estimated tariff basis. Validate on temporal holdouts against simple
baselines. Cold-start or poor data yields an explicit unavailable/low-confidence
result. AI has no capability to write locks, commands or ledger postings.

## UNVERIFIED TECHNICAL ASSUMPTIONS

Firestore hot-document contention, transaction limits, telemetry volume/cost,
RTDB fan-out, emulator coverage, scheduler cadence under load and command transport
need measurement. PZEM counter precision/reset behavior, clock quality and physical
feedback sensor are not established. See [open issues](OPEN_ISSUES.md).

## FUTURE DEPLOYMENT VALIDATION

Validate Firebase deny rules and backend IAM, service-to-service authentication,
separate environment identities, Cloud Run scheduling/retry behavior, backup and
restore, tariff provenance, load tests and controlled-load hardware evidence.
Nothing is deployed or provisioned by this document.
