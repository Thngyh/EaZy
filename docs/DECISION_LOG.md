# Decision register and source reconciliation

## APPROVED REQUIREMENTS

Source of authority: the user's Stage 0 FYP2 brief, recorded on 25 October 2026
(Asia/Kuala_Lumpur). No independent earlier FYP2 specification or original numbered
decision register was available in the inspected local references. The following
24 **local traceability groups** index every supplied business rule without
claiming to recover historical decision numbering. Full wording is in
[requirements](PRODUCT_REQUIREMENTS.md).

| ID | Approved decision group | Primary specification | Acceptance evidence planned |
| --- | --- | --- | --- |
| D01 | Owner/Tenant only; separate logins; Owner management scope | [Permissions](PERMISSIONS_AND_TENANCY.md) | Role and ownership denial tests |
| D02 | Active tenancy; join approval; immediate backend revocation | [Permissions](PERMISSIONS_AND_TENANCY.md) | Termination races and direct-request denial |
| D03 | Free monitoring name; no compulsory circuit classification | [Flows](FRONTEND_SCREEN_FLOW.md) | Create point without type; physical coverage disclosure |
| D04 | Overlap protection; device continuity; persistent kWh | [Schema](DATABASE_SCHEMA.md) | Parent/child totals and replacement epoch fixtures |
| D05 | Independent prepaid wallet; monitoring-only exemption | [Billing](BILLING_SPECIFICATION.md) | No debit/cutoff on prepaid-disabled point |
| D06 | Custom/TNB pricing; next-period mode changes | [Billing](BILLING_SPECIFICATION.md) | Immutable period policy selection |
| D07 | Owner custom rate/date and historical versions | [Billing](BILLING_SPECIFICATION.md) | Effective-date history tests |
| D08 | Verified TNB structure, EEI/AFA/taxes/exemptions; estimate label | [Billing](BILLING_SPECIFICATION.md) | Official-source tariff vectors and UI labels |
| D09 | Malaysian months, one-minute cadence, cumulative kWh, Decimal/sen | [Billing](BILLING_SPECIFICATION.md) | UTC boundary and precision vectors |
| D10 | Cumulative differences, idempotency, close/adjustments, arrears first | [Billing](BILLING_SPECIFICATION.md) | Replay, refund and debt reconciliation |
| D11 | Personal/Home scope; manual/shared credit; private Personal data | [Wallets](WALLET_AND_AUTO_TRANSFER_SPECIFICATION.md) | Atomic transfer and privacy tests |
| D12 | Protected test top-ups; no third role/payment gateway claim | [Permissions](PERMISSIONS_AND_TENANCY.md) | Privileged workflow replay/denial tests |
| D13 | Refill reference; once/cycle 30/10/0; most severe crossing | [Wallets](WALLET_AND_AUTO_TRANSFER_SPECIFICATION.md) | Multi-crossing and notification replay tests |
| D14 | Refund to Home; no reference reset; display cap | [Wallets](WALLET_AND_AUTO_TRANSFER_SPECIFICATION.md) | Exact balance and capped percentage vectors |
| D15 | Optional Tenant Auto Transfer destination/slider/amount; no partial | [Wallets](WALLET_AND_AUTO_TRANSFER_SPECIFICATION.md) | Configuration limits and insufficient funds |
| D16 | Independent multi-tenant rules; deterministic safety; transfer before cutoff | [Wallets](WALLET_AND_AUTO_TRANSFER_SPECIFICATION.md) | Concurrent trigger and no-recursion tests |
| D17 | Ended tenancy revocation, disable rules, keep history/credit | [Permissions](PERMISSIONS_AND_TENANCY.md) | Atomic end-tenancy and settlement visibility |
| D18 | Zero-credit cutoff; positive-credit restore subject to locks | [Power](POWER_CONTROL_SPECIFICATION.md) | Policy transition tests |
| D19 | Owner Stop/Restore; confirmation; optional reason; no override | [Power](POWER_CONTROL_SPECIFICATION.md) | Lock precedence and UI confirmation |
| D20 | Desired/pending/actual, retry/expiry/reconnect, controller power, safety | [Power](POWER_CONTROL_SPECIFICATION.md) | Delayed acknowledgment and controlled-load evidence |
| D21 | Four AI outcomes; no cutoff authority; model/data/metric validation | [Architecture](SYSTEM_ARCHITECTURE.md) | Temporal holdout and authority-isolation tests |
| D22 | 90-day detail; long-term aggregates; separate durable evidence | [Schema](DATABASE_SCHEMA.md) | Retention without loss of financial evidence |
| D23 | Approved frontend/backend/Firebase/cloud/AI/hardware stack | [Architecture](SYSTEM_ARCHITECTURE.md) | Architecture review and environment parity |
| D24 | Private fresh repo; FYP1 preserved; verified yellow/white theme | [Design](DESIGN_SYSTEM.md) | Remote privacy and design provenance checks |

## Historical source reconciliation

Read-only local references inspected: `/workspace/eazy-local/README.md`, `prd.md`,
`architecture.md`, `design.md`; available introductory sections establish FYP1
prototype scope. These are not earlier FYP2 approvals. The named historical
branch was not present as a local ref; the GitHub connector successfully fetched
`mobile/lib/src/theme.dart` from `codex/property-tenant-management`, blob
`1e66bc1871d4f93e27d959d156121473a610eb0c`.

| FYP1 behavior/reference | FYP2 disposition |
| --- | --- |
| One account can add Both and switch roles | Rejected: separate Owner/Tenant logins only |
| Property equals one meter, shared property credit | Replaced: independent Monitoring Points and per-point Home Wallets |
| Node.js/React/SQLite persistent local service | Excluded: new FastAPI/Firebase architecture |
| Flutter mock repositories/no authentication/live backend | UI reference only: real Auth and backend authorization required |
| Simulated payments and mock AI | Protected test top-ups only; evaluated Python AI planned; truthful status labels |
| Earlier tariff, thresholds or override behavior | Never authoritative; use supplied FYP2 rules |
| Gold/white Material 3 theme, Arial | Verified from named Flutter source; retained |
| Other images, logos, screens or test fixtures | Not imported; verify provenance and defects before future reuse |

No full historical audit/bug inventory was available. Avoiding old source import
does not prove new code secure; future tests must enforce the explicit FYP2
financial, authorization and control invariants.

## IMPLEMENTATION PROPOSALS

28 October 2026: Stage 5A PR #8 merged at
`15037f05be3bf746e841bfebe6fafb9a3f7cad0f`. The user subsequently authorized
continuing the Stage 5B specification/readiness documentation after reviewing the
implementation prerequisites. This authorizes documents and a Draft PR only;
it does not approve a financial implementation or any new business policy.
The [Stage 5B proposal](STAGE_5B_SPECIFICATION.md) labels decisions S5B-P01–P11
explicitly, with their unresolved status in [open issues](OPEN_ISSUES.md).
In particular, synthetic-evidence eligibility, oldest-first debt allocation,
refund netting across periods, zero-reference funding cycles, restricted effective
dates and operator capability remain proposals until separately approved.

25 October 2026: user approved Stage 0 and explicitly authorized Stage 1 Foundation
on `feat/stage-1-foundation`, based on `253dafd847d948024a9d169af6db7769354cd920`.
This authorizes engineering bootstrap only, with no Stage 2 work, merge or cloud
deployment. Technical choices: Python 3.12/uv lock, pinned Firebase CLI tooling,
Flutter 3.38.5/direct dependencies, native-template bootstrap where SDK execution
is unavailable, Firebase emulator Auth roles as local fixtures, and deny-all
resource access pending real tenancy persistence. No financial/control policy
or production provisioning decision is promoted to approved by this implementation.

Proposal register: Firestore transactions with durable outbox; deterministic
operation keys; decimal strings over API; server-controlled point and membership
versions; device epochs; disjoint coverage report sets; proposed tariff rounding
and command state machine. Details remain subject to the [open issues](OPEN_ISSUES.md)
and must not be called approved merely because they appear in a design document.

When a later decision is approved, append its date, source, rationale, affected
specs and superseded proposal. Never silently rewrite retained financial policy.

## UNVERIFIED TECHNICAL ASSUMPTIONS

Original D01–D24 correspondence to an external register cannot be checked without
that register. Tariff constants, hardware model/revision, production Firebase
projects, scheduling infrastructure and deployment credentials are not established.

## FUTURE DEPLOYMENT VALIDATION

Before implementation release, review unresolved financial rules, demonstrate
authorization and idempotency under concurrency, and collect tariff/hardware
evidence. Repository privacy must be verified directly after any authorized
creation or push; never change it from Private.

## 2 December2026 — APPROVED software-only stabilization phase

Source: the user's [Software-Only Stabilization and Completion instruction](software-stabilization/AUTHORIZATION_2026-12-02.md),
with [uploaded-source provenance](software-stabilization/AUTHORIZATION_PROVENANCE.json).
Continue existing PR18 software under v2.0; physical ESP32/PZEM integration is
expressly deferred to a future stage. Use the existing architecture and genuine
local emulators/Flutter, correct reproducible software defects without changing
approved financial/security/binding semantics, and preserve historical evidence,
refs/worktrees and firmware. Authorized reviewed development commits/pushes/Draft
PRs do not authorize merge, real cloud/accounts/Billing/IAM/deployment, real payments
or physical actions. This is a workflow/scope update, not approval of P01–P11,
financial policy, FCM, actual wiring or deployment. No earlier decision is rewritten.

The [reserved decision register](software-stabilization/DECISIONS_REQUIRED.md)
keeps genuine policy/resource requirements separate from routine already-authorized
software checks. [Software acceptance](software-stabilization/SOFTWARE_INTERNAL_ACCEPTANCE_REPORT.md)
and [future hardware interface handoff](software-stabilization/HARDWARE_INTERFACE_HANDOFF.md)
record evidence and limits without promoting assumptions into approved policy.

## 7 December 2026 — approved UI consistency, separate lifecycle/redesign gates

The user authorized seven bounded Flutter UI corrections and one separate Draft
stacked on PR19: [request](uiux-consistency/AUTHORIZATION_2026-12-07.md).
Current display language is English only. Malaysian presentation uses24-hour
HH:mm DD/MM/YYYY, calendar dates DD/MM/YYYY, without changing UTC storage, API
period keys or financial timing. Existing branding and business modules remain.

Property removal has no approved lifecycle/retention contract. A named Owner-only
confirmation and read-only dependency review may explain restrictions; it cannot
invent deletion/archive policy or remove tenant/device/financial/audit evidence.
See [lifecycle gap](uiux-consistency/PROPERTY_DELETION_POLICY_GAP.md).
The separate [clutter assessment](uiux-consistency/CLUTTER_ASSESSMENT_PROPOSAL.md)
is proposal only. No broad redesign, merge, real cloud or physical operation is
approved by the UI task. Original Wallet/Binding risks remain OPEN.
