# Stage 3 implemented local telemetry policies

**APPROVED REQUIREMENTS:** Stage 3 is explicitly authorized. Flutter/FastAPI/
Firestore/RTDB, stable Monitoring Points, binding epochs, cumulative-difference
usage, current tenancy, Malaysian calendar grouping and 90-day detailed telemetry
with separately retained evidence apply. No financial or physical switching work
is authorized. Stages 0–2 reports remain historical evidence.

**IMPLEMENTATION PROPOSALS, implemented for review:** all bounds, quality policy,
allocation rules and local trust mechanics below are conservative Stage 3 choices.
They are not calibrated hardware facts, production credentials or billing policy.

## Local trust boundary and simulator

There is no `POST /device/telemetry`, versioned equivalent, or HTTP simulator
injection route. Route absence fails closed for ordinary users, including Owners.
The local operator runs `python -m simulator.run` with administrative access to
the loopback demo Firebase emulators. This is equivalent to trusted local backend
administration, not physical-device authentication. A Firebase current OWNER role
is resolved for the operator's target account; it is never used as a device token.
The service transaction verifies point/property ownership, LOCAL_TEST_ONLY device,
all active device/point/binding pointers, same property/Owner, device identity and
exact binding/energy epoch. Unassignment denies new telemetry even on retry of an
old observation. Production settings fail closed through existing Settings.

Only the CLI and tests compose `TelemetryService.ingest_local`. Fixture JSONL is
untrusted measurement input and passes the same schema/validation/storage path.
Local administrators can alter emulator data; this boundary is intentionally not
an isolation guarantee against a hostile local operator. Never expose emulator or
operator access to an untrusted network. Observations always say LOCAL_SIMULATOR.
No physical device, calibration, proof of possession or authenticated physical
measurement is asserted. There is no production enrollment protocol.

With emulators and seeded Owner running, use Flutter to create a Property/point,
then [provision a logical device](LOCAL_DEVELOPMENT.md) and assign it in the point
workspace. From repository root (Bash or PowerShell):

```text
uv run --project backend python -m simulator.run --owner-uid local-owner --point-id POINT_ID --scenario normal --interval-seconds 10 --count 6
uv run --project backend python -m simulator.run --owner-uid local-owner --point-id POINT_ID --scenario zero --interval-seconds 5 --count 3
uv run --project backend python -m simulator.run --owner-uid local-owner --point-id POINT_ID --scenario network-retry --interval-seconds 1 --count 2
uv run --project backend python -m simulator.run --owner-uid local-owner --recover
```

Intervals 1–86400 seconds and batches 1–1000 are simulator settings; default 10 s
is a demo choice, not an ESP32/PZEM sampling specification. Stop with Ctrl+C.
`stops` sends one observation and exits; after 120 s reporting becomes stale while
supply remains UNKNOWN. `network-retry` explicitly fails one RTDB delivery after
Firestore acceptance and retries the identical reading before continuing. Recovery
processes at most 50 intents; use its next_cursor with `--cursor` on the next batch.
Run recovery after a failure or backend restart; no hidden deployed worker exists.

Scenarios: normal, increasing, reduced, zero, stops, duplicate, out-of-order,
counter-reset, replacement, invalid, network-retry, boundaries. Replacement requires
`--replacement-device-id DEVICE_ID` for an existing owned, unassigned logical
device: it explicitly closes the current binding before new baseline observations.
No old history is deleted. A counter-reset demonstration blocks that epoch; use
an explicit new binding to continue testing, never silently rebaseline it.

Generate deterministic fixture JSONL without a database:

```text
uv run --project backend python -m simulator.fixtures --scenario boundaries --start 2026-10-31T 15:59:55+00:00 --interval-seconds 10 --count 4
```

This fixed synthetic example crosses Malaysian hour/day/month boundaries. IDs
are placeholders unless supplied via --device-id/--point-id/--binding-id. Optional
replacement fixtures use explicit distinct placeholder device/epoch identities.
`--file PATH` on simulator.run replays JSONL without rewriting time/identity.
Historical fixtures cannot bypass valid_from/future/age checks on a new binding;
clock-injected unit tests create bindings at the fixture time. Live `boundaries`
uses the actual clock and selected interval; automated fixtures prove transitions
without waiting until month end. Nothing claims measured electricity consumption.

## Validation, precision and quality

Observation fields: device_id, monitoring_point_id, binding_id, energy_epoch,
strict integer sequence 0..2^53−1, timezone-aware ISO measured_at, voltage_v,
current_a, power_w, cumulative_kwh, units=V,A,W,kWh and connectivity=ONLINE.
Unknown fields are rejected. Decimal inputs must be nonnegative fixed-point
strings, at most 12 integer digits and 9 decimal places. NaN, infinities, signs,
exponents, missing values, floats and booleans are rejected. Measurement output uses fixed-point
strings; checkpoint/aggregate decimal text may use exact exponent notation; authoritative deltas/aggregation use Decimal with precision 50.

Local sanity limits: V≤300, A≤200, W≤60000, kWh≤999999999999; active W must not
exceed V×A + 1 W (synthetic consistency tolerance). These are software rejection
limits, not official measurement ranges/precision/calibration. Reverse/export
energy, alternate units and OFFLINE-as-a-measurement are unsupported. Zero W
online is accepted; it never proves disconnected supply.

Server UTC received_at is allocated once before transaction retries. Device time
is evidence, not a trusted clock. Future readings, pre-binding time and age > 90 days
are rejected. Within an epoch sequence and measured time must both advance.
Delayed monotonic readings can be accepted with STALE; late/out-of-order readings
are rejected without backfill or historical correction. Missing sequences or
sample gaps>120 s add GAP. Freshness uses measured_at age≤120 s and is separate
from acceptance; network-received time is also returned. All times are UTC ISO
for ordering; only calendar grouping uses Asia/Kuala_Lumpur.

| Internal quality | Meaning |
| --- | --- |
| ACCEPTED | Passed schema, binding, time and counter checks; synthetic provenance retained |
| DUPLICATE | Same normalized payload digest and retained epoch/sequence receipt; no new evidence or usage |
| REJECTED | Invalid active relationship, time, order or unsupported values; no accepted consumption |
| QUARANTINED | Conflicting replay or unreconciled counter decrease; cannot contribute consumption |
| STALE / GAP flags | Accepted observation is delayed / continuity of reporting is partial |
| BASELINE flag | First accepted counter of epoch; consumption delta is null |
| UNKNOWN | No current accepted observation, missing period or unverified supply/coverage |
| PARTIAL | Aggregate is observed usage only; never a certified complete period |

Schema-invalid inputs fail before any storage; CLI prints a sanitized format
rejection (JSONL malformed input exits nonzero). Valid-schema processing failures
produce stable telemetryIssues keyed by observation identity+digest+reason without
storing arbitrary input bodies. Identical rejection retries do not add evidence.
Current scope failure returns scoped 404 rather than writing into another Owner's
point. Conflicting replay preserves original evidence; counter decrease latches
energyEpochs.blocked. All later novel readings in that epoch are quarantined,
even if the counter rises past the old value. No reset/rollover reconciliation
or correction API exists. A new explicitly assigned binding is a distinct epoch,
not an assertion that the old reset was reconciled.

## Durable records and atomic processing

| Firestore collection | Implemented purpose |
| --- | --- |
| acceptedReadings/{sha256(device:epoch:sequence)} | Detailed validated V/A/W/counter, timestamps, flags, units/provenance, payload digest and retention eligibility |
| energyCheckpoints/{same reading ID} | Immutable retained epoch/sequence receipt, raw cumulative counter, prior checkpoint, null baseline or exact nonnegative delta, allocation decisions, quality/provenance/digest |
| energyEpochs/{energy_epoch} | Baseline and last checkpoint IDs, point identity and latched blocked/reset metadata |
| usageAggregates/{point_interval_UTCstart} | Per-point partial observed kWh, UTC bounds, local label, baseline/delta counts, gaps/unallocated flags, policy version, revision and last checkpoint |
| telemetryIssues/{stable digest} | Rejection/quarantine reason, identities, timestamps and payload digest |
| telemetryProjections/{binding_id} | Full recoverable latest accepted reading and PENDING/SYNCED/OBSOLETE delivery state |

Accepted reading + immutable checkpoint + epoch cursor + up to 6 aggregate updates
+ projection intent commit in ONE Firestore transaction. Receipt/cursor reads
serialize concurrent submissions and retries. First raw counter is a baseline,
not installation consumption. Positive differences alone create deltas; identical
counter with a new advancing sequence creates an observed zero delta. Duplicate
replay writes no new aggregate revision. Checkpoints are immutable contributions
with enough inputs to rebuild aggregates and investigate later corrections; no
correction mutations or retroactive assignment rewrites exist in Stage 3.

RTDB writes never run inside Firestore transaction callbacks. After commit, the
adapter uses RTDB ETag/if-match compare-and-set to advance a binding's latest
sequence only. Projection path `/live/{point_id}/{binding_id}` prevents old-worker
replacement races from overwriting the current partition. An obsolete in-flight
worker can finish its historical partition; it cannot replace the current live
view. API authorization re-reads current point binding and Firestore intent;
ended assignments never supply current live values. Recovery ignores/marks
obsolete intents, compares the delivered reading ID before acknowledgement, and
leaves newer pending readings pending. Retrying/restarting cannot count usage twice.
The scoped live API verifies RTDB's reading ID against Firestore; validated
Firestore evidence supplies the values and falls back during RTDB failure. It
reports PENDING/UNAVAILABLE instead of discarding accepted evidence. RTDB is never
a financial or permission authority. Client RTDB/Firestore rules remain deny-all.

## Aggregation, ranges and coverage

Bins are Malaysian calendar hours/days/months with UTC start/end and stable IDs.
A delta represents `(previous.measured_at, current.measured_at]`. For EACH
resolution independently, allocate only if the whole segment lies within one bin;
a reading ending exactly at the bin end can close a segment in the prior bin.
If a segment straddles a boundary, keep the exact delta UNALLOCATED in its
checkpoint, flag the touched endpoint bins and assign no part to either period.
No proportional estimate is made. A delta crossing an hour but staying in a day
can therefore be allocated to that day/month while remaining hourly-unallocated.
This is explicit policy_version observed-contained-v1, not finalized billing policy.

Long gaps do not create synthetic readings. A nondecreasing pair can preserve its
observed cumulative difference; reporting GAP remains explicit. Intervening
missing bins are absent/UNKNOWN, never invented zeros. All aggregate rows remain
PARTIAL/complete=false even at period end. A baseline-only row contains observed 0
and a baseline_count, not evidence of a zero whole-period total. No multi-point
or Property total exists: coverage_status=UNVERIFIED and safely_additive=false.
Names and unit associations never establish disjoint measurement coverage.

Usage queries use start/end timezone-aware ISO timestamps, interval hour/day/month,
limit 1..50 and a timestamp cursor. Start rounds down to its calendar bin; rows are
full intersecting bins (not a prorated exact subrange). End is exclusive for bin
selection. Defaults: prior 1 day/30 days/365 days through the current bin. Calendar years 1970–9998 are supported. Range cap
3660 days; at most 50 deterministic document lookups per page, including unknown
bins. A page may be empty and still have next_cursor; it means continue scanning
unknown bins, not end of history. Cursor must be a calendar start inside range.
Query inputs grant no permissions. Keep the same interval/range for continuation.

Each aggregate increments revision and retains policy_version/last_checkpoint_id;
immutable checkpoint links preserve the contribution provenance. Future correction
policy must retain prior revision evidence before changing historical totals.
No financial assessment may consume PARTIAL/UNALLOCATED/reset evidence as a
complete period without an approved reconciliation/allocation policy.

## Scoped APIs and Flutter

`GET /api/v1/monitoring-points/{id}/live` returns point name/current binding,
permitted device label, latest validated reading (or null), freshness FRESH/STALE/
UNKNOWN, age_seconds, current epoch quality, server_at, projection status,
simulation=true, supply_state=UNKNOWN and unverified/nonadditive coverage.
ReadingView exposes exact V/A/W/kWh strings, observation/receive time, sequence,
current device/binding/epoch, flags, units and LOCAL_SIMULATOR provenance.

`GET .../{id}/usage` returns point, interval, timezone, unit=kWh, aggregate items,
next_cursor, has_quarantined_epochs (point history), quality=PARTIAL_OR_UNKNOWN,
empty_intervals=UNKNOWN_NOT_ZERO and unverified/nonadditive/simulation metadata.
Generated OpenAPI defines the typed response. No amount/cost/balance is returned.

Both APIs reuse Stage 2 current ownership/explicit ACTIVE point-grant authorization
inside the same Firestore read transaction. No positive authorization cache or
membership token claim is trusted. Pending/rejected/ended/unrelated users receive
scoped 404; the same Firebase token fails the next protected request after tenancy
termination commits. An already-authorized in-flight snapshot is not retroactively
erased. No unrevoked direct Tenant stream is enabled.

Flutter navigation remains Property → Monitoring Point details → Live monitoring /
usage. The existing Material 3 yellow/white tokens are unchanged. One pair of
requests at a time, ten-second foreground polling, explicit refresh, current live
values, readable usage history table, Hourly/Daily/Monthly selection and bounded
More intervals are implemented. Failed refresh clears all protected values/history;
401/403/404 cancels automatic polling and shows the denial. No persistent resource
cache or direct database listener exists. Offscreen/background device runtime,
accessibility, browser-to-emulator E2E and physical Android UI still need validation.

## Retention and later-stage dependencies

Detailed telemetry has detail_retention_eligible_at=received_at + 90 days. No TTL
field policy, deletion worker or irreversible deletion is enabled. energyCheckpoints,
epoch identities, replay guards, issues, aggregate/projection recovery evidence
have separate retention and are not subject to detail expiration. Raw deletion
simulation tests prove retained receipt replay does not duplicate usage; production
TTL lag, backups, replay after real 90-day expiry and exact long-term retention
remain open. No claim of a deployed 90-day cleanup exists.

Stage 4 needs reviewed ledger/account mapping and verifier policy, and later Billing
needs approved energy allocation, late/reset correction, coverage, calibration and
retention/reconciliation decisions. These are dependencies, not authorization to
implement money, tariffs, switching, firmware, AI or deployment. See
[open issues](OPEN_ISSUES.md) and [actual Stage 3 evidence](STAGE_3_REPORT.md).
