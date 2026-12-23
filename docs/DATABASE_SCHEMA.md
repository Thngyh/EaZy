# Logical database schema

**V2.0 current data ownership:** Firestore holds durable property, tenancy,
binding, accepted telemetry, pricing, monthly assessment, immutable wallet
ledger, outstanding and notification records; RTDB holds the recoverable live
projection. The one-to-one Property/internal-point rule and current membership
guard apply. Archived Property credit, bills and postings remain readable under
Owner access; no new charges or funding post to the archive. See
[V2 status](v2/CURRENT_STATUS.md) and [billing and wallets](v2/BILLING_WALLET_CONTINUATION.md);
the earlier stage schemas and candidate fields below retain their dated context.

> Stage 4 now implements the financial collections described in [wallet schema and invariants](STAGE_4_WALLETS.md). Those snake_case records supersede the older financial collection proposals below; existing Stage 2–3 collections are preserved.

Stage 3 implements acceptedReadings, energyCheckpoints, energyEpochs,
usageAggregates, telemetryIssues and telemetryProjections with existing snake_case
fields and deviceBindings.energy_epoch. RTDB uses `/live/{point}/{binding}`.
The [actual Stage 3 schema and atomic invariants](STAGE_3_TELEMETRY.md) supersede
Stage 0 candidate telemetry names below. No financial entities or TTL deletion
policy is introduced. [Stage 2 records](#stage-2-implemented-local-schema) remain.

## APPROVED REQUIREMENTS

Firestore stores persistent business records; RTDB stores live telemetry.
Financial records use integer sen, calculations use Decimal, and historical
financial/billing/control evidence outlives detailed telemetry. Detailed telemetry
retention is 90 days; hourly/daily/monthly aggregates are long-term. Each prepaid
Monitoring Point owns one Home Wallet. Device replacement preserves point history.

## IMPLEMENTATION PROPOSALS

The following Stage 0 logical schema is a proposal for future modules. The
Stage 2 implemented local schema at the end records actual current collections,
indexes and invariants; that section takes precedence for the management slice. Use opaque IDs,
server timestamps in UTC, explicit `Asia/Kuala_Lumpur` period derivation, integer
versions for concurrency, decimal strings for energy/rates and integer sen for
ledger values. Never store money as binary floating point. Bound integer fields
to safe API/SDK ranges and reject overflow.

### Firestore records

| Proposed record | Essential fields / relationships | Constraints |
| --- | --- | --- |
| `users/{uid}` | `role: OWNER|TENANT`, status, createdAt | One immutable role per login; role-change workflow unresolved |
| `properties/{id}` | ownerUid, name, timezone | Owner-only mutation, timezone fixed to approved billing zone |
| `units/{id}` | propertyId, name | Must belong to same Owner scope |
| `joinCodes/{id}` | hashedCode, propertyId, optional scope, expiry, revoked | Server-only lookup; rate limiting and expiry |
| `joinRequests/{id}` | tenantUid, propertyId, requestedScope, status, decidedBy/At | Approval only by current scoped Owner |
| `tenancies/{id}` | tenantUid, propertyId, allowedPointIds/scope, status, startAt, endedAt, authVersion | Current membership authority; no stale client role decisions |
| `monitoringPoints/{id}` | propertyId, optional unitId, name, prepaidEnabled, coverageSetId, activeBindingId, configVersion | Stable identity; no required circuit classification |
| `coverageSets/{id}` | pointIds, contains/overlaps relations, verification, report inclusion set/version | Reject ambiguous overlapping totals; do not blindly sum parent and child |
| `devices/{id}` | owner/scope, hardware revision, credential reference, capability, provision status | No raw device credentials in client-readable records |
| `deviceBindings/{id}` | deviceId, pointId, validFrom/To, energyEpoch, rawBaselineKwh, normalizedOffsetKwh | Non-overlapping active binding intervals; prior bindings retained |
| `acceptedReadings/{id}` | pointId, bindingId, epoch, sequence, measuredAt, receivedAt, cumulativeKwh, quality, payloadDigest | Deterministic device/epoch/sequence key; reject conflicting replay |
| `energyCheckpoints/{id}` | pointId, epoch, normalized cumulativeKwh, source identifiers, quality, time | Durable inputs for billing; not subject to raw telemetry TTL |
| `usageAggregates/{id}` | pointId, interval type/start/end, kWh, quality, coverage version, revision | Deterministic point+interval key; corrections create traceable revisions |
| `pricingPolicies/{id}` | pointId, activeMode, pendingMode, effectivePeriod, version | Mode changes next Malaysian month; no history rewrite |
| `rateVersions/{id}` | mode, effective dates, custom rate or tariff components, source citations, verification, rounding policy | Immutable once used; complete EEI/AFA/tax/exemption provenance |
| `billingPeriods/{id}` | pointId, periodKey, UTC bounds, policy version, status, close revision | One point+month identity; mode policy frozen with explicit versioned adjustments |
| `assessments/{id}` | periodId, revision, input checkpoint IDs, cost Decimal, assessedSen, deltaSen, rate version IDs, operationId | Append-only; monotonic revision, correction reason retained |
| `personalWallets/{tenantUid}` | currency MYR, availableSen, version | Tenant-private, nonnegative available funds |
| `homeWallets/{pointId}` | availableSen, outstandingSen, referenceSen, cycleId, emitted/suppressed thresholds, version | Exactly one for prepaid-enabled point; available and arrears reconciled |
| `ledgerJournals/{operationId}` | type, immutable postings, period/assessment/transfer refs, actor, timestamp, digest | Unique deterministic operation key; signed postings sum to zero |
| `walletViews/{id}` | walletId, operationId, authorized display fields | Projection only; never authoritative for balance or leak other Personal data |
| `topupRequests/{id}` | tenantUid, amountSen, evidenceRef/digest, status, verifier, verifiedAt | Protected operational approval, unique verification evidence |
| `transferRules/{id}` | tenantUid, tenancyId, homeWalletId, enabled, triggerPercent, amountSen, version | 0–100 inclusive, positive amount; active membership always checked |
| `transferEvents/{id}` | rootEventId, pointId, source revision/cycle, ordered rule candidates, status, cutoff financialVersion | Stable event; durable completion before zero-credit decision |
| `transferAttempts/{id}` | rootEventId, ruleId/version, result, operationId | Unique event+rule; no partial transfer or recursive new root |
| `powerPolicies/{pointId}` | ownerStop, safetyLocks, creditZero, desiredState, desiredRevision, financialVersion | Restore requires no active lock; credit-zero irrelevant when prepaid disabled |
| `deviceCommands/{id}` | pointId, bindingId, desiredRevision, action, issuedAt, expiresAt, attemptCount, status | Bounded retries, latest revision only; expiration immutable |
| `deviceObservations/{id}` | commandId, device/binding, observedRevision, actualState, observedAt/receivedAt, evidence | Authenticated physical evidence; stale ack cannot confirm latest intent |
| `notifications/{id}` | eventId, audience scope, severity, cycle/threshold, message, read state | Unique domain-event/audience key; no unnecessary private payloads |
| `outbox/{id}` | eventId, kind, target, payloadRef, status, attempts, nextAttemptAt | Created with business transaction; claim/retry outside it |
| `aiArtifacts/{id}` | pointId, horizon, model/data version, prediction/anomaly/insight, metrics, quality, generatedAt | Read-only advisory output; no lock/command mutation |
| `auditEvents/{id}` | actor type/id, action, scope, correlationId, before/after version, result, reason | Sensitive actions retained; no credentials/raw personal evidence |
| `operationResults/{id}` | actor/scope/key, request digest, resultRef, committedAt | Same key+payload replay; conflicting payload rejected |

Internal ledger counteraccounts (test funding, assessed energy and other approved
accounting categories) are accounting records, not new application wallet types
or user roles. The exact chart of accounts requires review.

### RTDB projections

Proposed live paths: `/live/{pointId}` for voltage/current/power/frequency/power
factor, accepted cumulative kWh, measurement time, reception time and freshness;
`/presence/{deviceId}` for last-seen connectivity; `/controlViews/{pointId}` for
desired/pending/confirmed summary. These are projections of validated evidence,
not ledger, authorization or command truth. Device and client direct-write/read
policies need Emulator proof; default deny until approved scoped access exists.
Protected reads must honor current membership, not only token claims.

### Cross-record invariants

- Point ownership, device binding, wallet and tenancy references must agree on
  scope. Services enforce foreign-key-like constraints; Firestore does not.
- Deterministic wallet IDs and transactional creation enforce per-point uniqueness.
  Stable point IDs retain readings, rates and history across device replacement.
- Normalize new device counters through explicit epochs/baselines. A reset or
  decreasing counter is quarantined until reconciled; never silently subtract
  negative usage or reset lifetime history. Measurement gaps remain explicit.
- Overlap metadata is independent of point naming. Reports use verified disjoint
  sets. Charging overlapping measured energy twice across prepaid points must be
  blocked until a validated allocation/exclusion policy is selected.
- Assessment, Home balance/arrears, ledger and operation result commit together.
  Personal/Home transfer postings and both balances commit together.
- Tenancy termination changes authoritative membership immediately. Rule cleanup
  may be asynchronous, but every transfer/read checks that authority first.
- Authoritative writes use backend-only credentials; Firebase Admin bypasses
  client rules, so backend authorization is mandatory even with strict rules.

### Query/index and growth plan

Expected queries: Owner properties; property points; active tenant scopes; pending
join requests; point/time history; wallet transaction pagination; due transfer
events/outbox; unresolved commands; tariff validity. Plan composite indexes from
actual query contracts rather than speculative index files. Bound page sizes,
retained payload sizes and transaction write counts. Avoid unbounded arrays for
tenants, readings, postings or command attempts; large sets require bounded
subrecords with an explicit consistency design.

### Retention and corrections

Raw detailed telemetry expires after 90 days through proposed TTL plus monitored
cleanup; deletion timing/TTL guarantees require verification. Accepted evidence
needed for financial replay is copied into separately retained checkpoints and
assessment input snapshots before detail deletion. Hourly/daily/monthly aggregates
remain long-term with quality flags and correction provenance. Financial journals,
period closes, adjustments, control observations and audit evidence have separate
policies; do not inherit telemetry TTL. Exact financial/control retention and
personal-data minimization periods remain open.

Revised aggregates/assessments preserve prior versions rather than overwrite
evidence. Backups and restores must include operation keys, current balances,
outbox state and checkpoint continuity to prevent replayed deductions.

## UNVERIFIED TECHNICAL ASSUMPTIONS

Firestore ingestion cost, write contention, record limits, required indexes, TTL
support and RTDB rules-based immediate revocation have not been tested. Numeric
precision/scaling and energy-reset behavior require hardware evidence. Stage 2/3 local collections are implemented as described in their current sections.
Direct client rules remain deny-all; production positive grants stay unimplemented.

## FUTURE DEPLOYMENT VALIDATION

Emulator authorization/concurrency tests, production deny-rule review, retention
dry run, backup/restore replay tests and expected-load sizing are required before
cloud release. See [test plan](TEST_PLAN.md) and [open issues](OPEN_ISSUES.md).

## Stage 2 implemented local schema

**IMPLEMENTATION PROPOSALS, implemented for review:** the following supersedes
Stage 0 candidate names for Stage 2 only. Domain JSON fields use `snake_case`,
including approved `prepaidEnabled` as `prepaid_enabled`. Later financial
entities above remain unimplemented; Stage 3 telemetry is specified separately. Firestore is the source of truth. SDK
transactions use explicit anonymous emulator credentials, loopback validation and
no cloud fallback. Direct client rules remain deny-all.

All business entities have stable 32-character random hex `id`, `owner_uid`,
`version` (starts 1), `created_at`, `updated_at` (server UTC ISO-8601 strings).
Invitation IDs are 64-character SHA-256 hashes. Timestamps are application-clock
values allocated before retry, never client inputs; production time source and
index deployment need later validation. No financial ordering relies on these
Stage 2 timestamps.

| Collection | Actual additional fields / invariant |
| --- | --- |
| `users/{sha256(uid)}` | uid, current role reference, source, created/updated timestamps; written on first mutation or role change; Firebase Auth remains authority |
| `properties/{id}` | name, address, description, immutable timezone Asia/Kuala_Lumpur; immutable Owner |
| `units/{id}` | property_id, name, description; parent immutable, same Owner |
| `monitoringPoints/{id}` | property_id, optional unit_id, free name, description, prepaid_enabled, coverage_status UNVERIFIED, nullable active_binding_id; no wallet/balance/circuit classification |
| `joinCodes/{hash}` | property_id, status ACTIVE/REVOKED, expires_at; raw code returned once and never stored |
| `joinRequests/{id}` | property_id, tenant_uid, invitation_id hash, PENDING/APPROVED/REJECTED, nullable tenancy_id; immutable ancestry |
| `tenancies/{id}` | property_id, tenant_uid, unit_ids[], monitoring_point_ids[], ACTIVE/ENDED, auth_version, join_request_id, ended_at, optional ended_reason |
| `tenancyAccess/{sha256(property:uid)}` | property_id, tenant_uid, nullable active_tenancy_id and pending_request_id; transaction guard, not a cached permission grant |
| `joinAttempts/{sha256(uid)}` | count and window_at; transactional per-account five attempts per ten minutes, including invalid codes |
| `devices/{id}` | name, LOCAL_TEST_ONLY provisioning_status, control_capable=false, nullable active_binding_id; immutable Owner, local operator fixture only |
| `deviceBindings/{id}` | property_id, monitoring_point_id, device_id, ACTIVE/ENDED, valid_from/to, energy_epoch=binding ID; no kWh reset/baseline invented |
| `auditEvents/{operationId}` | actor_uid/role, action, target_id, property_id where applicable, request_id, created_at; server-written in the same mutation transaction |

`users`, guards, attempts and audit have their own field sets rather than the
common business-entity response schema. Account references are not login records.
Audit endpoints are not exposed. Backend transaction writes use replacement of
server-composed documents only; API input forbids unknown/server-controlled fields.

One active tenancy per Tenant/property contains up to 50 explicit units and 50
explicit points; multiple tenants may share any unit. This is an implementation
choice, not a new product restriction on the number of tenants. Multiple units
are represented inside that one tenancy. Scope changes currently require ending
and re-approving a new request. Point access does not derive from unit association.

Atomic boundaries: approval writes request+tenancy+guard+audit; termination writes
ended tenancy+cleared guard+audit; replacement closes old binding, clears old
device, writes new binding/device and point pointers+audit together. Every
protected read/mutation rechecks property/current tenancy inside the transaction.
Read buffering permits all Firestore reads before queued writes. Transaction
retries have no external side effects; exhaustion gives sanitized retryable 503.

[Indexes](../firebase/firestore.indexes.json) cover active Tenant/property listing
and per-unit tenancy lookup; the Firestore emulator does not prove production
index requirements/performance. Owner lists use scoped equality plus document-ID
order. Query pagination returns at most 50 and a last-document cursor. Financial,
control and billing evidence retention requirements stay unchanged; no Stage 2
record deletion/TTL is introduced. Detailed telemetry's 90-day retention does not
apply to tenancy/assignment/audit history.
