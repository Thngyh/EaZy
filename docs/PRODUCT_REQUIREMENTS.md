# Product requirements

**V2.0 current requirements:** see the
[approved Master Specification and amendments](v2/MASTER_SPECIFICATION.md) and
[current implementation status](v2/CURRENT_STATUS.md). This document preserves
the original Stage 0 baseline; conflicting earlier decisions are superseded.

Stages 0–2 are approved and merged; Stage 3 telemetry/simulation/aggregation is
explicitly authorized. Approved D01–D24 remain unchanged. The original Stage 0
statements below are historical context, not current authorization limits.
Current Stage 3 implementation proposals and their limits are recorded in
[telemetry policies](STAGE_3_TELEMETRY.md) and [report](STAGE_3_REPORT.md).

Historical Stage 2 status: Stage 0/1 were approved and Stage 2 explicitly authorized. The
Stage 0 scope statements below describe that historical baseline; current
implementation/check status is in [the Stage 2 report](STAGE_2_REPORT.md).
Approved business requirements D01–D24 are unchanged.

Status: authoritative initial FYP2 baseline, 25 October 2026, Asia/Kuala_Lumpur.
Read with the [decision register](DECISION_LOG.md). The approved requirements
below come from the Stage 0 brief; proposed designs live in the linked specs.

## APPROVED REQUIREMENTS

### Product and scope

EaZy FYP2 is a new IoT-Based Smart Prepaid Electricity Monitoring and Management
System, separate from FYP1. Stage 0 contains documentation and repository setup
only. Application logic, screens, collections and hardware code require Stage 1
approval. FYP1 may supply verified branding, UI references, assets and scenarios;
its backend architecture, Git history and known security/financial defects must
not be imported. Keep the new repository PRIVATE and preserve FYP1 unchanged.

### D01 — Roles

Exactly two application roles: Owner and Tenant. No Both role or in-session role
switching. A person who needs both uses separate account logins. Owner manages
properties, units, tenants, monitoring points and device configuration.

### D02 — Active tenancy and approval

Tenant permissions depend on active tenancy for the associated property or point.
Join-code requests require Owner approval. Ended tenancy immediately revokes
associated permissions. The backend enforces authorization; Flutter routing
alone is insufficient.

### D03 — Monitoring point identity

Owner freely enters a monitoring point name. No compulsory circuit type or Whole
House, Room, Socket or Aircond selection. Physical measurement coverage comes
from the actual electrical installation; names do not establish coverage.

### D04 — Coverage and continuity

Prevent double counting where meter coverage overlaps. Device replacement
preserves monitoring history. Disconnecting supply must never reset historical
cumulative kWh.

### D05 — Prepaid enablement

Each prepaid-enabled Monitoring Point has one independent Home Wallet, its
Electricity Account. Prepaid-disabled points support live monitoring and estimated
cost with neither credit deduction nor automatic credit-zero cutoff.

### D06 — Pricing mode and activation

Owner chooses `CUSTOM_FIXED_RATE` or `TNB_DOMESTIC_GENERAL`. Mode changes take
effect next billing period. Retain rate versions and the evidence used to assess
historical periods.

### D07 — Custom rates

Owner defines the RM/kWh rate and effective date. Preserve historical rate
versions. A rate's effective date and a change of pricing mode are distinct rules;
unresolved intra-month custom-rate details must be resolved before implementation.

### D08 — TNB-based estimates

Reproduce the applicable Domestic General structure as accurately as possible,
including verified EEI, AFA, applicable taxes, exemptions and rate versions.
Calculate independent estimates per Monitoring Point. Clearly label them
TNB-based estimates, never official TNB bills. Verify official tariff tables
before relying on production calculations; this baseline asserts no tariff rates.

### D09 — Billing period and arithmetic

Use Malaysian calendar months in `Asia/Kuala_Lumpur`. Evaluate billing every ONE
minute from validated cumulative kWh readings. Use high-precision Decimal
arithmetic and integer sen in the financial ledger.

### D10 — Assessments and outstanding charges

Use cumulative assessed-cost differences and idempotent deductions. Prevent
duplicate charging. Retain month-end assessments and adjustment history. Settle
outstanding charges before granting new available credit.

### D11 — Wallet ownership and visibility

A Personal Wallet belongs to one Tenant. A Home Wallet belongs to one prepaid
Monitoring Point. Allow manual Personal-to-Home transfers and contributions from
multiple active tenants. Shared members can see incoming-credit and electricity-
deduction history for that Home Wallet, but not other tenants' private Personal
Wallet data.

### D12 — FYP top-up verification

Initial FYP Personal Wallet top-ups use a protected test-administrator workflow.
This is an operational privilege, not a third application role. Do not claim a
real payment gateway integration.

### D13 — Refill reference and warnings

Every successful Home Wallet refill establishes a new reference cycle: the new
available balance after refill is 100%. Warning thresholds are 30%, 10%, 0%, once
per threshold per refill cycle. When one deduction crosses several, send only
the most severe threshold notification.

### D14 — Refund semantics

Billing refunds return to Home Wallet without resetting its reference cycle.
Keep exact balances if refunds exceed the prior reference; cap displayed credit
percentage at 100%. A refund is not a refill.

### D15 — Auto Transfer configuration

Auto Transfer is optional and configured independently by Tenant: Enable/Disable,
destination Home Wallet, a trigger slider from 0% to 100%, and RM10/RM20/RM50/
RM100/Other amount. No partial transfer when Personal Wallet funds are insufficient.

### D16 — Auto Transfer processing

Multiple active tenants may configure transfers to one Home Wallet. Use
transaction-safe deterministic processing to prevent duplicates. At 0%, attempt
eligible transfers before automatic cutoff. Prevent recursive/repeated transfers
from the same trigger event. A successful refill establishes a new reference
cycle. Processing order and threshold re-arm details remain proposals.

### D17 — Tenancy termination

Immediately revoke access to the ended scope and disable associated Auto Transfer
rules. Preserve billing and transaction history. Home Wallet credit stays in that
wallet for Owner-managed settlement; do not redistribute it automatically.

### D18 — Automatic supply control

Cut off automatically after credit is exhausted and eligible transfers cannot
restore it. Restore automatically when credit becomes positive if no other lock
blocks restoration. Monitoring-only points are exempt from credit-zero cutoff.

### D19 — Owner control and lock precedence

Support Owner Manual Stop and Owner Manual Restore. Manual Stop requires a
confirmation dialog; reason is optional. No Emergency Override in FYP2. Top-up
does not clear Owner Stop. Owner Restore cannot bypass Credit Zero or safety
restrictions.

### D20 — Command evidence and physical safety

Preserve desired, pending-command and physically confirmed actual states. Bound
retries and respect command expiration. Offline devices reconcile to the latest
valid desired state on reconnection. Do not report unconfirmed commands as
successful switching or assume offline equals supply off. Controller remains
powered and able to receive Restore while the managed load is disconnected.
Physical control requires appropriate hardware and safe controlled-load testing
before real rental-property deployment.

### D21 — AI scope and authority

Python/scikit-learn: next-day usage and cost prediction, month-end total usage
and cost prediction, anomaly detection and energy-saving insights. AI must not
directly trigger power cutoff. Validate model selection, datasets and evaluation
metrics subsequently.

### D22 — Retention

Detailed telemetry: 90 days. Hourly, daily and monthly aggregates: long-term.
Financial, billing and control evidence is retained separately from short-lived
telemetry; its exact retention duration is unresolved.

### D23 — Technology and environments

Flutter/Dart, Owner Web, planned Owner Android, Tenant Android, shared reusable
widgets and responsive layouts. Python/FastAPI/Pydantic modular monolith with
Service and Repository layers and `/api/v1/...`. Firebase Authentication,
Firestore for business persistence, RTDB for live telemetry, Emulator Suite for
local development and FCM notifications. Firebase Hosting for Flutter Web and
Cloud Run for FastAPI; Development, Staging and Production configurations use
the same application logic. ESP32 EaZy Core, PZEM measurement and optional
physical Control Module. Do not substitute an unapproved stack.

### D24 — Project and visual continuity

New `Thngyh/EaZy`, PRIVATE, default `main`, with no automatic public deployment.
Preserve the historical repository and its branches. Retain Flutter Material 3,
Arial and the verified yellow/white design language: Gold `#F4B400`, Gold Dark
`#DFA400`, Gold Soft `#FFF1BF`, Gold Pale `#FFF9E8`, Warm `#FFFDF7`, Ink `#1F2328`.
Verify additional assets/styles before reuse.

## IMPLEMENTATION PROPOSALS

Implement the approved requirements using the module/transaction boundaries in
[architecture](SYSTEM_ARCHITECTURE.md), logical records in
[schema](DATABASE_SCHEMA.md), and contracts in [API](API_CONTRACT.md). Proposals
such as collection names, rounding mode, command transport and scheduling
infrastructure require technical review; they are not new product approvals.

## UNVERIFIED TECHNICAL ASSUMPTIONS

Earlier FYP2 files and original 24-decision numbering were unavailable. The D01–D24
groups are a complete local index of the supplied brief, not evidence that an
unseen historical decision list was checked. Hardware measurement precision,
tariff interpretation, Firebase throughput and font availability need validation.

## FUTURE DEPLOYMENT VALIDATION

Meet the [test plan](TEST_PLAN.md), verify official tariffs, security rules,
operational identities and physical control hardware before deployment. No claim
of production correctness, real payment integration or certified installation is
made at Stage 0. Track unresolved details in [open issues](OPEN_ISSUES.md).

## Stage 2 clarification (implementation proposal for review)

The approved baseline and 24 decision groups remain unchanged. The authorized
management slice represents a tenancy as one active Tenant/property relationship
with multiple explicitly approved unit/point IDs; multiple tenants may share units.
A unit is a business entity and does not imply meter coverage or point permissions.
`prepaid_enabled` records approved configuration only; no financial accounts are
created yet. Local operator-provisioned logical devices have no control capability
and establish no real installation/authentication claim. Production signup, device
credentials and scope amendment UX remain open, as recorded in
[open issues](OPEN_ISSUES.md). See [Stage 2 report](STAGE_2_REPORT.md).
