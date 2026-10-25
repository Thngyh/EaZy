# Stage 2 implementation report

## Scope and provenance

Stage 0/1 approved; PR #1 merged. Main verified at
`2a24c787071e4e01cc7033a82177d5ac61b35651`; repository Thngyh/EaZy is PRIVATE.
Stage 2 uses `feat/stage-2-property-tenancy` and a Draft PR to main; no merge,
visibility change, FYP1 modification or Stage 3 authorization is implied.

## Implemented for review

- Persistent Firestore emulator property/unit/point create/read/edit/list, strict
  schemas, immutable ownership/parents, optimistic versions and bounded pagination.
- Current Firebase identity/role; transaction-scoped ownership/ACTIVE tenancy;
  exact independent unit/point grants, multi-tenant units and immediate termination.
- Hashed random expiring/revocable invitations, rate-limited pending requests,
  correct-Owner approval/rejection and duplicate/concurrent membership guards.
- Local operator-only logical device provisioning, own catalog/rename,
  assign/unassign/replace and preserved history. No physical control capability.
- Owner/Tenant Flutter forms connected to authenticated APIs, responsive shared
  theme, loading/empty/error/denial states and refresh without stale-content fallback.
- Transactional scoped audit and user references. All direct client database
  access stays denied; RTDB is reserved for later telemetry.

## Partial / unimplemented

Production signup/role provisioning, hardware registration/credentials, scope
amendment UI, broad search, cloud adapter and operational deployment validation
remain open. Android support is compile/widget validation unless device evidence
is explicitly recorded. No wallet/ledger/tariff/Auto Transfer/credit percentage,
telemetry/firmware/physical control/AI/deployment code is implemented. Existing
24 approved decision groups and financial/control requirements remain intact.

## Contracts and security

See [API contract](API_CONTRACT.md), [actual collections](DATABASE_SCHEMA.md),
[authorization](PERMISSIONS_AND_TENANCY.md), [flows](FRONTEND_SCREEN_FLOW.md) and
[Windows/Bash local exercise](LOCAL_DEVELOPMENT.md). One active tenancy per
Tenant/property can contain multiple explicitly approved units and points;
multiple tenants can share units. No property-to-unit-to-point implicit grant.
Revocation reads actual records per operation, not cached membership/token claims.
Device fixtures are local identities, not production enrollment shortcuts.

## Test evidence at initial implementation checkpoint

Local Python: 38 passed, 5 real-emulator tests deselected in the explicit unit
command; formatting/lint and strict typing passed for 15 source files. Stage 1
26 unit tests remain included. Local real Auth emulator check: 1 passed. Starlette emits an upstream httpx deprecation
warning. Genuine local Flutter and full data-emulator execution remain blocked
by this environment's storage.googleapis.com access. PR Actions will execute
those checks; results must be recorded here before completion. This checkpoint
is not a runtime pass or merge-ready claim.

## Review gate and Stage 3 dependencies

Wait for review; never auto-merge. Stage 3 requires fresh authorization and
validated counter epochs/baselines, physical coverage/overlap rules, device
credentials, late/invalid reading policies and aggregation invariants. The current
binding epoch is an identity boundary only and does not supply a fictitious kWh
reading. Production validation and unresolved policy choices remain listed in
[open issues](OPEN_ISSUES.md).

## Execution evidence in progress

First PR run [40198975959](https://github.com/Thngyh/EaZy/actions/runs/40198975959)
at source `687bbc5d7d037f3f5a446cff14a0e6ee619483ed` passed Python validation,
4 real-emulator tests (the fifth operator-CLI integration case was added later), both genuine Flutter bootstrap scripts and Web build.
Its Dart formatting and static analysis failed (missing braces, async-context
guard, null-aware collection style and two untyped empty test lists). Flutter
tests reported 8 passed / 5 failed: refresh setState callbacks returned assigned
Futures, triggering framework assertions. Fixed those callbacks to return void,
including inherited identity/health retry paths. Android debug APK also built
successfully. Corrections require a fresh run; initial failures remain recorded. Generated source artifact SHA-256
`113258070906ccfaa8b43049049490cf3e6e3636646c4b566d9b16e1c13d7aaf` verified;
reviewed genuine lock and native files are unchanged. These are interim results.
Local full-suite attempt failed downloading Firestore emulator 1.22.0 from
storage.googleapis.com; no local database-security pass is claimed. No Flutter
SDK is installed locally. CI is the authorized alternative runtime environment.

Second run [40199961734](https://github.com/Thngyh/EaZy/actions/runs/40199961734)
at `74b459fae620b1cb330a3fccf6bc3a51ca92d166`: 38 Python unit/API tests,
5 real-emulator tests, genuine SDK bootstraps, formatting, analysis, Web and
Android debug builds passed. Flutter widgets: 11 passed / 2 failed. Both failures
were immediate denial responses arriving before the next frame attached the new
FutureBuilder. The shared request observer now attaches an early error listener
without changing the original future/error delivered to the UI. Existing denied-
refresh tests at 390/1100px remain unchanged and must pass in the next run.
Android build is now gated on widget success to avoid repeating lengthy SDK/Gradle
work for a known failed UI run. No paid runner or deployment is introduced.

## File manifest (against approved main)

`A` = created; `M` = changed. No files deleted. Baseline is the approved main
commit above; this manifest includes the report itself.

```text
M	.github/workflows/validate.yml
M	AGENTS.md
M	README.md
M	apps/flutter/lib/app.dart
M	apps/flutter/lib/auth/identity_boundary.dart
M	apps/flutter/lib/core/api_client.dart
A	apps/flutter/lib/management/management.dart
A	apps/flutter/test/management_test.dart
A	backend/scripts/seed_devices.py
M	backend/src/eazy/main.py
A	backend/src/eazy/management/__init__.py
A	backend/src/eazy/management/api.py
A	backend/src/eazy/management/firestore.py
A	backend/src/eazy/management/models.py
A	backend/src/eazy/management/ports.py
A	backend/src/eazy/management/service.py
A	backend/tests/management_support.py
A	backend/tests/test_management.py
A	backend/tests/test_management_emulators.py
M	docs/API_CONTRACT.md
M	docs/DATABASE_SCHEMA.md
M	docs/DEVELOPMENT_PLAN.md
M	docs/FRONTEND_SCREEN_FLOW.md
M	docs/LOCAL_DEVELOPMENT.md
M	docs/OPEN_ISSUES.md
M	docs/PERMISSIONS_AND_TENANCY.md
M	docs/PRODUCT_REQUIREMENTS.md
A	docs/STAGE_2_REPORT.md
M	docs/SYSTEM_ARCHITECTURE.md
M	docs/TEST_PLAN.md
M	firebase/firebase.json
A	firebase/firestore.indexes.json
```
