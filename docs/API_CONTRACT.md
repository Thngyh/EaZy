# Versioned REST API contract

**V2.0 current contract:** use the approved
[Master Specification](v2/MASTER_SPECIFICATION.md), current
[billing and wallet contract](v2/BILLING_WALLET_CONTINUATION.md),
and FastAPI route definitions in [backend](../backend/src/eazy/main.py).
V2 adds Property-scoped onboarding, billing, simulated supply, notifications,
and `POST /api/v1/properties/{id}/bills/pay` with selected bill IDs, expected
total and idempotency key. The [Spark gateway](v2/SPARK_PRESENTATION_RUNBOOK.md)
forwards eligible authenticated routes only. The earlier stage contracts
below remain historical where superseded.

> Stage 4 now implements the authenticated [wallet, receipt and verifier API](STAGE_4_WALLETS.md#api). Those endpoint contracts supersede the older future financial proposals below.

Stage 3 now implements scoped `GET /api/v1/monitoring-points/{id}/live` and
`GET .../{id}/usage`. See [precise inputs, responses, quality and pagination](STAGE_3_TELEMETRY.md)
and generated OpenAPI. Device/HTTP simulator POST routes remain absent/fail closed.
This supersedes earlier statements that all live/usage endpoints are future
proposals. Stage 2 management contracts below remain implemented.

Stage 2 management routes are implemented as listed in the **Stage 2 actual API
contract** section below. Stage 1 health/me/auth verification remain. Earlier
candidate financial/live/control routes are future proposals, not live endpoints.
See [local development](LOCAL_DEVELOPMENT.md) and [actual results](STAGE_2_REPORT.md).

## APPROVED REQUIREMENTS

Python FastAPI and Pydantic expose `/api/v1/...`; Services and Repositories enforce
business rules and authorization. Exactly Owner/Tenant app roles, active-tenancy
access, transaction-safe idempotency, integer-sen ledger and Decimal calculations
apply. No API is implemented in Stage 0.

## IMPLEMENTATION PROPOSALS

### Common contract

HTTPS in cloud; local emulator-only HTTP during development. User requests carry
`Authorization: Bearer <Firebase-ID-token>`. Internal scheduler/verifier/device
routes use distinct restricted authentication mechanisms to be chosen; they are
not publicly privileged by path naming. Enforce token audience/project, current
user status and resource scope. Clients cannot choose an authoritative role or
submit balances, assessed charges, locks or physical success as ordinary fields.

Proposed Pydantic policies: forbid unknown mutation fields, strict integer sen
(`true`, floats and numeric strings rejected), finite decimal strings for kWh and
RM/kWh, bounded names/IDs, positive transfer amounts, range-checked 0–100 slider,
ISO-8601 timestamps, explicit enums and pagination limits. Exact numeric bounds
and whether slider supports fractions remain review items. Use server timestamps
for financial commits; device times are untrusted input evidence.

`Idempotency-Key` is required for financial/control mutations and other operations
where a retry could duplicate effects. Bind actor+scope+route+key to a canonical
request digest; same key/payload returns the recorded operation, same key with
different payload returns 409. Store journal-derived keys long enough to prevent
financial replay even if non-financial API response caches expire. `If-Match`
or explicit version guards proposed for configuration and rules.

Proposed error envelope:

```json
{
  "error": {
    "code": "INSUFFICIENT_PERSONAL_FUNDS",
    "message": "Personal Wallet balance is insufficient for this transfer.",
    "request_id": "opaque-correlation-id",
    "retryable": false,
    "details": {}
  }
}
```

| HTTP | Meaning / sample codes |
| --- | --- |
| 400 / 422 | Malformed/domain input; `INVALID_AMOUNT`, `INVALID_READING` |
| 401 | Missing/invalid identity; `AUTH_REQUIRED` |
| 403 / scoped 404 | Unauthorized/hidden scope; `TENANCY_INACTIVE`, `FORBIDDEN` |
| 409 | Version, duplicate-payload or state conflict; `IDEMPOTENCY_CONFLICT`, `STALE_VERSION`, `INSUFFICIENT_PERSONAL_FUNDS` |
| 429 | Rate/attempt limit; retry information without private data |
| 503 | Retryable dependency/transaction exhaustion; never claim uncommitted success |

Provide request ID on all results; list routes use opaque cursors and bounded page
sizes. A 202 means queued/accepted work, not physical switching or settled external
payment. After an ambiguous timeout, query/replay the same operation key.

### Proposed public endpoints

All paths below are relative to `/api/v1`; every resource lookup resolves current
ownership or tenancy scope. Endpoint names are design proposals.

| Endpoint | Caller and purpose | Important conditions |
| --- | --- | --- |
| `GET /me` | Authenticated account, single role and active scopes | No Both role |
| `GET, POST /properties` | Owner list/create owned properties | Tenant cannot enumerate properties |
| `GET, PATCH /properties/{id}` | Scoped Owner manage; allowed Tenant display view | Response fields depend on permission |
| `POST /properties/{id}/units` | Owner create unit | Same property ancestry |
| `PATCH /units/{id}` | Owner update unit | Version guard |
| `POST /properties/{id}/join-codes` | Owner create scoped join code | Rate limit, expiry/revocation policy |
| `POST /join-requests` | Tenant submits code | No membership until approval |
| `GET /join-requests` | Own requests or Owner's scoped pending queue | Scope-filtered results |
| `POST /join-requests/{id}/approve` | Owner approve allowed scope | Transaction rechecks authority/state |
| `POST /join-requests/{id}/reject` | Owner reject | Audit decision |
| `GET /properties/{id}/tenancies` | Owner membership list | Minimized private data |
| `POST /tenancies/{id}/end` | Owner ends tenancy | Immediate authorization revocation; disable rules |
| `GET, POST /properties/{id}/monitoring-points` | Read allowed points / Owner creates | Name free; no compulsory circuit type |
| `GET, PATCH /monitoring-points/{id}` | Read allowed details / Owner configuration | Prepaid/coverage changes need safe policy checks |
| `POST /monitoring-points/{id}/device-bindings` | Owner device assignment/replacement | Preserve history and explicit energy epoch |
| `GET /monitoring-points/{id}/live` | Scoped latest validated telemetry | Include freshness, not billing authority |
| `GET /monitoring-points/{id}/usage` | Scoped aggregate/history query | Interval, time range, quality and coverage metadata |
| `GET /monitoring-points/{id}/pricing` | Scoped pricing/estimate policy | Immutable version references and labels |
| `POST /monitoring-points/{id}/pricing-changes` | Owner custom rate/date or scheduled mode | Next-period mode switch; unresolved segmentation rejected |
| `GET /monitoring-points/{id}/billing-periods` | Scoped assessed estimates and adjustments | No Tenant cost writes |
| `GET /wallets/personal` | Tenant's own wallet | No arbitrary other-uid selector |
| `GET /wallets/personal/transactions` | Own private history | Cursor pagination |
| `POST /wallets/personal/test-topup-requests` | Tenant request FYP test credit | Request only; does not credit balance |
| `GET /home-wallets/{pointId}` | Owner/active scoped Tenant shared account | No Personal source balance exposure |
| `GET /home-wallets/{pointId}/transactions` | Shared incoming/debit history | Projection excludes private unrelated data |
| `POST /transfers` | Tenant Personal-to-Home | Idempotent, arrears-first, all-or-nothing |
| `GET, POST /auto-transfer-rules` | Tenant's own rules | Active destination, slider/amount limits |
| `PATCH /auto-transfer-rules/{id}` | Owning Tenant enable/disable/change | Version + membership recheck |
| `GET /monitoring-points/{id}/power` | Scoped control state | Desired, pending, actual, locks, connectivity separate |
| `POST /monitoring-points/{id}/power/stop` | Owner Stop | Idempotency; confirmation; optional reason |
| `POST /monitoring-points/{id}/power/restore` | Owner clears Owner Stop | Cannot bypass remaining locks; no Emergency Override |
| `GET /operations/{id}` | Original authorized caller's operation result | No cross-user enumeration; revocation-safe receipt fields |
| `GET /notifications` | Current account notifications | Recheck scope/minimize payload |
| `PATCH /notifications/{id}` | Mark own notification read | No event forgery |
| `GET /reports` | Authorized aggregate/cost/contribution views | No overlapping sums or private-wallet leakage |
| `GET /monitoring-points/{id}/ai` | Scoped predictions/anomalies/insights | Advisory, versioned, may be unavailable |

### Restricted endpoint proposals

| Endpoint | Principal / boundary |
| --- | --- |
| `POST /internal/test-topups/{id}/verify` | Protected operational verifier; role alone insufficient; unique evidence and audit |
| `POST /internal/billing/evaluate` | Authenticated scheduler; deterministic per-point operations |
| `POST /internal/outbox/process` | Restricted worker; durable claim, bounded retry |
| `POST /device/telemetry` | Provisioned device; own active binding; validated sequence/epoch |
| `GET /device/desired-state` | Provisioned device; latest valid desired revision only |
| `POST /device/observations` | Provisioned device physical evidence; stale ack handling |

Transport may later use a different validated device adapter, but business APIs
and control evidence remain versioned. No unrestricted client endpoint may set
an “actualState” field and declare physical success.

### Transfer and control result examples

Proposed transfer request/result (synthetic data):

```json
{"destination_home_wallet_id":"point_opaque","amount_sen":2000}
```

```json
{
  "operation_id":"op_opaque",
  "status":"COMMITTED",
  "amount_sen":2000,
  "settled_outstanding_sen":1200,
  "home_available_sen":800,
  "refill_cycle_id":"cycle_opaque"
}
```

Proposed accepted Stop result:

```json
{
  "operation_id":"op_stop_opaque",
  "desired_state":"OFF",
  "desired_revision":7,
  "active_locks":["OWNER_STOP"],
  "pending_command":{"status":"QUEUED","command_id":"cmd_opaque"},
  "actual":{"state":"ON","confirmation":"LAST_CONFIRMED","observed_at":"2026-10-25T05:00:00Z"}
}
```

### Dependencies and contract gates

Identity/current membership precedes scoped endpoints. Point identity/device
binding precedes telemetry. Ledger/idempotency precedes transfer and billing;
transfer completion and locks precede command dispatch. Generate OpenAPI only
after Stage 1 approval; test request/response validation against actual service
behavior, not a second copy of guessed business rules.

## UNVERIFIED TECHNICAL ASSUMPTIONS

Paths, precise response schemas/statuses, pagination limits, idempotency retention,
device authentication/transport and internal service identity are proposals.
No public payment callback, Both role or Emergency Override endpoint is authorized.

## FUTURE DEPLOYMENT VALIDATION

Run negative authorization, strict numeric validation, version conflicts, financial
replay, cross-environment token and resource-enumeration tests. Verify generated
OpenAPI and SDK clients preserve integer sen and decimal strings without float
round trips or secret exposure.

## Stage 2 actual API contract

**IMPLEMENTATION PROPOSALS, implemented for review:** this section supersedes the
Stage 0 candidate routes for the management slice; later wallet/control/AI
routes above remain unimplemented. Generated `/openapi.json` is the precise typed
contract. Every route below requires Firebase Bearer identity/current role and
transactional current scope. All paths relative to `/api/v1`.

| Method and path | Response / caller |
| --- | --- |
| GET /properties | Page<Property>, Owner own / Tenant ACTIVE permitted properties |
| POST /properties | 201 Property, Owner only |
| GET, PATCH /properties/{id} | Property, scoped read / Owner edit |
| GET, POST /properties/{id}/units | Page<Unit> / 201 Unit |
| GET, PATCH /units/{id} | Unit |
| GET /units/{id}/tenancies | Page<Tenancy>, Owner only incl. history |
| GET, POST /properties/{id}/monitoring-points | Page<Point> / 201 Point |
| GET, PATCH /monitoring-points/{id} | Point |
| GET, POST /properties/{id}/join-codes | Page<Invite metadata> / 201 Invite + one-time code, Owner |
| POST /properties/{id}/join-codes/{id}/revoke | Invite metadata, Owner |
| GET, POST /join-requests | Page<own JoinRequest> / 200 PENDING request, Tenant |
| GET /join-requests/{id} | Own request status or scoped Owner view |
| GET /properties/{id}/join-requests | Page<JoinRequest>, Owner |
| POST /join-requests/{id}/approve | 200 Tenancy, correct Owner |
| POST /join-requests/{id}/reject | 200 JoinRequest, correct Owner |
| GET /properties/{id}/tenancies | Page<Tenancy>, Owner history |
| GET /tenancies | Page<own ACTIVE Tenancy>, Tenant |
| GET /tenancies/{id} | Tenancy, Owner or own active Tenant |
| POST /tenancies/{id}/end | 200 ended Tenancy, correct Owner |
| GET /devices | Page<Device>, Owner catalog only |
| GET, PATCH /devices/{id} | Device, scoped read / Owner rename |
| GET, POST /monitoring-points/{id}/device-bindings | Page<Binding> / updated Point, Owner mutation |
| POST /monitoring-points/{id}/device-bindings/end | Updated Point, Owner |

No DELETE, user role assignment, public device registration, telemetry POST,
wallet or power endpoint is implemented. Stage 3 scoped live/usage reads are
described above. Logical device creation is a documented local
operator script only. Tenant binding list returns current assignment only; Owner
gets history. Parent list routes return only current authorized children.

### Mutation inputs

Unknown fields are forbidden, control characters rejected, name trimmed 1–120,
address/description/reason trimmed up to 500. IDs are 32 lowercase hex (64 allowed
for hashes); malformed paths/cursors are 422. Bools are strict. Critical owner,
parent, status, capability and version/timestamps are server-controlled.

```json
{"name":"Example property","address":"Optional","description":"Optional"}
```

Unit create: `name`, optional `description`. Point create adds optional `unit_id`
(null allowed) and strict boolean `prepaid_enabled` (default false). Names are
always free text. PATCH requires `name` and `expected_version` (strict integer≥1);
other editable fields are optional and omitted values are preserved. Device PATCH
accepts only `name` and `expected_version`. No Owner/parent/balance patch exists.

Invitation create `{}` or `{"valid_hours":24}` (1–168); revoke
`{"expected_version":1}`. Join create `{"code":"private-once-shared-code"}` (32–64
characters). Submit rate limit is 5 per account/10 minutes including invalid codes.
Approve `{"unit_ids":[],"monitoring_point_ids":[]}` (unique arrays up to 50 each);
reject `{}`. End `{"expected_version":1,"reason":"optional"}`. Bind
`{"device_id":"32-lowercase-hex","expected_version":1}`; unbind
`{"expected_version":1}`. Assignment/replacement is logical only.

### Responses, versions and pagination

Entity responses contain id, owner_uid, version, created_at/updated_at UTC ISO
strings. Property adds name/address/description/timezone. Unit adds property_id,
name/description. Point adds unit_id, prepaid_enabled, coverage_status=UNVERIFIED,
active_binding_id. Device adds name, provisioning_status=LOCAL_TEST_ONLY,
control_capable=false, active_binding_id. Binding adds property_id,
monitoring_point_id/device_id, ACTIVE/ENDED, valid_from/to and energy_epoch.
JoinRequest adds property_id, tenant_uid, PENDING/APPROVED/REJECTED and tenancy_id;
no invitation secret/hash response. Tenancy adds property_id, tenant_uid,
unit_ids/monitoring_point_ids, ACTIVE/ENDED, auth_version, ended_at. Invite metadata
adds property_id, ACTIVE/REVOKED, expires_at; only create returns `code`.

GET list inputs: limit default20, 1–50, cursor nullable document-ID string. Response
`{"items":[],"next_cursor":null}`. Owner lists order document IDs; Tenant property
cursor references its tenancy ID. Cursors grant no authority. Null means end.

All results include X-Request-ID; errors use implemented `{error:{code,message,
request_id,retryable}}` (no `details` field yet). 401 missing/invalid identity;
403 wrong role; scoped 404 absent/unauthorized/inactive; 409 stale version or
membership/assignment conflict; 422 invalid input/parent/invitation; 429 excessive
join attempts; 503 retryable local database failure. No raw secrets/SDK error is
returned. Version guards are transactional. Approval replay with same scopes
returns the existing ACTIVE tenancy; different scope/ended request returns 409.
Ordinary create retries can create duplicates after ambiguous network failures;
financial idempotency is not implemented or implied. Refresh before retrying an
uncertain create. No external side effect runs inside a transaction retry.

Invitation expiry/revocation blocks new submissions. Already-PENDING requests
remain separately decidable by the correct Owner; reject them separately when
withdrawing an invitation. Submitted attempts with a syntactically valid code
count toward the per-account limit; malformed bodies fail validation first.
