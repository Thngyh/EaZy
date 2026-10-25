# Stage 3 report — electricity telemetry, simulator and usage

## Authority and verified baseline

The user explicitly authorized Stage 3 on 25 October 2026 (Asia/Kuala_Lumpur).
Repository Thngyh/EaZy was confirmed PRIVATE; PR #2 is merged and latest fetched
main exactly matched `16780d19539ddf06d35a5fdc826ed7042ff5cadd`. No unexpected main
changes or dirty files existed. Work is on `feat/stage-3-telemetry` only. FYP1
Thngyh/eazy-local, main and historical Stage 0–2 reports are unchanged. No merge,
deployment or Stage 4 is authorized.

## Implemented features and exact policies

**IMPLEMENTATION PROPOSALS, implemented for review:**

- Python simulator with deterministic normal/increasing/reduced/zero/stops,
  duplicate/order/reset/replacement/invalid/network-retry/boundary scenarios.
  Configurable sampling is a simulator choice; no hardware timing claim.
- Controlled ingestion through a LOCAL_TEST_ONLY emulator operator CLI. There is
  no public/application/device telemetry POST route. A user token is never a
  physical-device credential. Same Owner, point, device, active assignment and
  expected binding/energy epoch are checked in the backend transaction.
- Strict decimal-string models and dedicated timestamp/counter validation;
  exact Decimal deltas; no NaN/infinity, negative counters or silent zeros.
- First reading is a raw baseline with null usage delta. Identical replay changes
  no usage; conflicting replay is quarantined. Decrease blocks the epoch until
  a separately approved reconciliation policy; no automatic reset/rollover fix.
- Atomic Firestore accepted readings/checkpoints, epoch cursor, per-point
  hour/day/month aggregates and recoverable latest-projection intent. Concurrent
  retries retain one accepted device/epoch/sequence and cannot double-count.
- RTDB binding-partitioned latest telemetry uses CAS sequence guards after
  Firestore commit. Bounded operator recovery survives write failure/restart;
  old workers cannot overwrite replacement live state. Firestore remains truth.
- Scoped live/history GET APIs, current Owner/ACTIVE explicit Tenant point grants,
  measured/received timestamps, freshness, quality and simulation provenance.
- Flutter yellow/white Material 3 live V/A/W/raw kWh, local last-update labels,
  simulation/freshness, partial history cards, Hourly/Daily/Monthly and bounded
  foreground polling. Failed/denied refresh clears protected values/history.

[Telemetry policies and simulator instructions](STAGE_3_TELEMETRY.md) specify
commands for Bash/PowerShell, validated reading schema/quality statuses, exact
Firestore collection fields, RTDB structure, typed API contracts, counter rules,
retention and concurrency/recovery boundaries. [Local setup](LOCAL_DEVELOPMENT.md)
includes provision/assign/sign-in workflow. Generated OpenAPI is the precise
transport schema. No Node business backend or in-memory production store exists.

Collections: acceptedReadings, energyCheckpoints, energyEpochs, usageAggregates,
telemetryIssues and telemetryProjections. RTDB `/live/{point_id}/{binding_id}`.
Long-term checkpoints retain raw counters, previous evidence, exact deltas,
allocation decisions and replay digests independently of detailed measurement TTL.

## Aggregation, coverage and retention

UTC event ordering; Asia/Kuala_Lumpur calendar bins. A positive cumulative delta
is allocated at each resolution only when its whole observed interval fits the
bin. Exact boundary endpoints can close the previous bin; straddling deltas remain
UNALLOCATED in retained checkpoints. No prorating or complete-period claim.
Missing intervals are UNKNOWN, never fabricated zeros. All aggregate rows are
PARTIAL with revision/policy/checkpoint provenance. Device replacement preserves
stable point history and begins a separate baseline. No automatic Property or
multi-point total exists because physical coverage is UNVERIFIED/nonadditive.

Detailed readings have 90-day retention-eligibility metadata. Deletion and TTL
are disabled. Replay/checkpoint/aggregate/recovery evidence has separate retention;
exact long-term durations and production TTL/backup validation remain open.

## Actual validation evidence

Local execution so far:

| Check | Actual result |
| --- | --- |
| Frozen Python install | PASS, Python 3.12.14 and existing uv lock |
| Python Ruff formatting/lint | PASS |
| Strict mypy backend + simulator | PASS, 27 source files |
| Python unit/API | PASS, 71 tests; 8 emulator tests deselected, not counted as passed |
| Local full Firebase emulator attempt | BLOCKED downloading Firestore 1.22.0 from storage.googleapis.com |
| Local Flutter analysis/tests/Web/Android | UNAVAILABLE, no local Flutter/Dart SDK |
| Real emulator + Flutter validation-only CI | PENDING; actual run evidence will be recorded before completion |

The local failure is an execution-environment download restriction, not evidence
that integration tests passed. No skipped check is counted as a pass. Genuine
runner validation is required before reporting Stage 3 complete. Historical
Stage 1/2 tests remain in the suite. Repository links/secrets/diff and final
inspection results will be recorded with the final source identity.

First runner attempt [40208646569](https://github.com/Thngyh/EaZy/actions/runs/40208646569),
source `2acf83f5ec029fb91edfb06e9c469910dff1a28f`: Python 70 passed;
real emulators 7 passed/1 failed on a concurrent projection acknowledgement retry
exhaustion after acceptance. Acceptance is now preserved as PENDING if the
post-commit acknowledgement fails, and already-synced intents avoid redundant
writes. A targeted synthetic acknowledgement-failure regression was added.
Flutter analyze and Web build passed; widgets 17 passed/1 failed because the
loading test advanced 30 s past the API 10 s timeout. The loading test now observes
before that timeout; denial assertions remain unchanged. Committed formatting
failed and genuine canonical output was adopted from artifact 12604597390,
SHA-256 `9c91fc166e00b71880d5d09f53f6e35f70d2d3b0ba20a81972ba771ec4a30260`.
Native Android files and pubspec.lock were verified unchanged. Android build was
SKIPPED due to the failing widgets, not counted as passed. The retry run is pending.

## Security evidence and limits

Unit/API tests exercise Owner isolation, pending/scoped/ended access, reuse of the
same token after termination, no telemetry-injection route and no safely-additive
Property total. Real Auth/Firestore/RTDB tests exercise current Firebase identity,
scoped monitoring revocation and deny-all direct database access, including the
actual telemetry path. Their runtime results are pending above, not assumed.

Numerical bounds/tolerance, 120-second freshness/gap and monotonic-only late-data
handling are implementation proposals, not hardware calibration facts. Software
observations never establish physical supply state; zero W/offline/stale reporting
leave supply UNKNOWN. Production device credentials and proof of possession,
trusted clocks, reset/rollover correction, allocation, verified coverage and
retention/scaling/IAM remain unresolved. See [open issues](OPEN_ISSUES.md), OI-23–29.

Flutter widgets use an injected HTTP test adapter; Python integration tests use
real emulators. Full browser-to-emulator E2E, physical Android UI/hardware,
Windows desktop, accessibility/keyboard/text-scaling, fonts and production-load/
backup/expiry operational checks remain unexecuted. CI compiles do not imply them.

## Stage 4 dependencies and stop boundary

Stage 4 requires its own authorization, reviewed account mapping/ledger and
protected verifier policy. Future Billing needs allocation/correction/coverage/
calibration decisions and evidence retention. None of those policies is finalized
here. No wallets, money/top-ups, tariffs, billing, transfers, physical switching,
firmware, production enrollment, AI or cloud deployment is implemented. Stop at
Stage 3 and leave the PR Draft and unmerged.

## Complete changed-file manifest against approved Stage 2 main

The manifest below includes this report and all implementation/config/test/docs
changes. Historical reports and Firebase client deny rules are unchanged.

38 files (A added, M modified), no deletions.

```text
M	.github/workflows/validate.yml
M	AGENTS.md
M	README.md
M	apps/flutter/lib/app.dart
M	apps/flutter/lib/management/management.dart
A	apps/flutter/lib/monitoring/monitoring.dart
A	apps/flutter/test/monitoring_test.dart
M	backend/pyproject.toml
M	backend/src/eazy/main.py
A	backend/src/eazy/telemetry/__init__.py
A	backend/src/eazy/telemetry/aggregation.py
A	backend/src/eazy/telemetry/api.py
A	backend/src/eazy/telemetry/models.py
A	backend/src/eazy/telemetry/ports.py
A	backend/src/eazy/telemetry/rtdb.py
A	backend/src/eazy/telemetry/service.py
A	backend/src/eazy/telemetry/validation.py
A	backend/tests/telemetry_support.py
M	backend/tests/test_management_emulators.py
A	backend/tests/test_telemetry.py
A	backend/tests/test_telemetry_emulators.py
M	docs/API_CONTRACT.md
M	docs/DATABASE_SCHEMA.md
M	docs/DESIGN_SYSTEM.md
M	docs/DEVELOPMENT_PLAN.md
M	docs/FRONTEND_SCREEN_FLOW.md
M	docs/LOCAL_DEVELOPMENT.md
M	docs/OPEN_ISSUES.md
M	docs/PERMISSIONS_AND_TENANCY.md
M	docs/PRODUCT_REQUIREMENTS.md
A	docs/STAGE_3_REPORT.md
A	docs/STAGE_3_TELEMETRY.md
M	docs/SYSTEM_ARCHITECTURE.md
M	docs/TEST_PLAN.md
A	simulator/__init__.py
A	simulator/fixtures.py
A	simulator/run.py
A	simulator/scenarios.py
```
