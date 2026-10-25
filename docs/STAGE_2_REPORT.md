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

Local Python: 34 passed, 4 real-emulator tests deselected in the explicit unit
command; formatting/lint and strict typing passed for 15 source files. Stage 1
26 unit tests remain included. Starlette emits an upstream httpx deprecation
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
