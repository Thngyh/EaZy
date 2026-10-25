# Versioned REST API contract

Stage 1 implementation status: `GET /api/v1/health` (liveness), `GET /api/v1/me`
and `POST /api/v1/auth/verify` exist. The last route accepts diagnostic platform
context only and returns the same verified identity; it creates no session,
role or business access. Errors use the envelope below. All other listed routes
remain proposals. See [local development](LOCAL_DEVELOPMENT.md).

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
