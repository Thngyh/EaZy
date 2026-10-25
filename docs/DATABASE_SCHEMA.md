# Logical database schema

## APPROVED REQUIREMENTS

Firestore stores persistent business records; RTDB stores live telemetry.
Financial records use integer sen, calculations use Decimal, and historical
financial/billing/control evidence outlives detailed telemetry. Detailed telemetry
retention is 90 days; hourly/daily/monthly aggregates are long-term. Each prepaid
Monitoring Point owns one Home Wallet. Device replacement preserves point history.

## IMPLEMENTATION PROPOSALS

This is a logical schema, not created Firebase collections, indexes or rules.
Collection names and fields below require implementation review. Use opaque IDs,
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
precision/scaling and energy-reset behavior require hardware evidence. No
business collections have been created. Stage 1 adds deny-all Firestore/RTDB
client rules; positive grants and business persistence remain unimplemented.

## FUTURE DEPLOYMENT VALIDATION

Emulator authorization/concurrency tests, production deny-rule review, retention
dry run, backup/restore replay tests and expected-load sizing are required before
cloud release. See [test plan](TEST_PLAN.md) and [open issues](OPEN_ISSUES.md).
