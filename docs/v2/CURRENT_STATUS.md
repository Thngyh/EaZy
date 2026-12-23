# V2 implementation and validation status

23 December 2026 (Malaysia). This is the current V2 technical index for the
integrated source release. Earlier stage reports and the December 13 and 21
manifests remain evidence of their dated snapshots.

## Implemented system

| Domain | Implementation and scope |
| --- | --- |
| Identity | Firebase Auth email verification with immutable onboarding role intent and independent claims writer; Owner and Tenant only |
| Property / tenancy | One system-managed monitoring point per Property, one active meter per point, multiple active memberships per Tenant across Owners, current-tenancy checks, archive with retained Home Wallet credit and read-only history |
| Meter / usage | Validated cumulative observations, checkpoint/epoch continuity, accepted readings and recoverable RTDB live projection, Malaysian period aggregates, observed versus billable usage, explicit gaps/unknown data |
| Billing | Custom fixed rate and versioned applicable TNB Domestic General tariff; first rate may activate in current month from first eligible reading; changes at future month start; verified wholly allocated usage only; final differential creates outstanding debt with a seven-day deadline |
| Finance | Server-authoritative integer-sen ledger, immutable postings, atomic idempotent per-operation transfers, current Home Wallet debit, no automatic Personal Wallet debit, manual selected-bill payment and receipt history |
| Supply | Rental Prepaid simulation of zero-credit and overdue cutoff, explicit Owner Stop, conditional recovery, desired/pending/simulated acknowledgement distinct from physical state |
| Analysis | Rule-based alerts, statistical analysis and learned forecast with 42-day minimum evidence; advisory only |
| Notifications | Durable scoped inbox and threshold crossings at RM15, RM10 and RM5; explicit Android FCM preference/device registration and bounded operator sending in Spark |
| Consumer app | Owner Home/Properties/Wallet/Tenants/Account; Tenant Home/Property/Wallet/Account; desktop header menu, bottom mobile navigation, profile, receipts and contextual reports |
| Spark Staging | Real dedicated Firebase Auth/Firestore/RTDB; private PC-hosted HTTPS API and independent local claims worker; simulated financial, meter and supply operation |
| Presentation | Flutter Web same-origin temporary HTTPS profile; loopback gateway with two explicit verified identity roles, exact host/origin, scoped join codes and upstream authorization |

The primary implementation entry points are
[backend source](../../backend/src/eazy/main.py),
[Flutter app](../../apps/flutter/lib/main.dart),
[Spark runtime](../../backend/src/eazy/spark_runtime.py), and
[Presentation gateway](../../backend/tools/spark_presentation_gateway.py).
The detailed [V2 requirements](MASTER_SPECIFICATION.md) and
[billing continuation](BILLING_WALLET_CONTINUATION.md) govern business behavior.

### Financial / temporal invariants

Current eligible assessed electricity is deducted from the Home Wallet to the
extent of available credit. Top-ups and manual transfers fund the selected
wallet; they leave closed debt unchanged. Month close records remaining
outstanding liability without another automatic debit. Closed monthly bills
can be selected and paid in full as an atomic transaction; Tenant funds come
from the actor's Personal Wallet, Owner funds from the affected Home Wallet.
Insufficient funds, authorization change, amount mismatch and concurrent
settlement are rejected or safely replayed with immutable evidence. Repeated
requests reuse their idempotency key. Verified excess collection can be credited
under the existing same-period correction rule. Unassigned usage is shown
and excluded from billing.

### Data and API boundaries

Firebase Auth provides identity and role claims. Firestore owns persistent
Property, tenancy, binding, telemetry checkpoint/aggregate, wallet ledger,
billing, notification and audit records. RTDB is the recoverable live projection,
not the financial source of truth. Direct database clients have deny-all
rules; Flutter calls scoped /api/v1 endpoints. Owner/Tenant resource access
is checked against current records inside sensitive transactions. The
[API contract](../API_CONTRACT.md) and [database schema](../DATABASE_SCHEMA.md)
retain earlier implementation detail; the live backend definitions are the
source of truth for exact routes, fields and validation.

## Integrated validation

| Check | Evidence |
| --- | --- |
| V2 product, UI, TNB and manual financial flow | [PR #21](https://github.com/Thngyh/EaZy/pull/21), [billing continuation](BILLING_WALLET_CONTINUATION.md) |
| Spark staging, Android push and stability fixes | [PR #22](https://github.com/Thngyh/EaZy/pull/22), merged f4ca21a |
| TNB month rollover, outstanding payments and wallet concurrency | [PR #23](https://github.com/Thngyh/EaZy/pull/23), merged 9afe7f5 |
| Latest pre-presentation integrated CI | [Run 51243349460](https://github.com/Thngyh/EaZy/actions/runs/51243349460): 3 jobs passed, 1,022 Linux backend tests, 1,022 Windows backend tests, 66 Firebase emulator tests, 271 Flutter tests, Web, Android debug and ESP32 builds |
| HTTPS presentation rehearsal | Local and public HTTPS Web sign-in with actual dedicated Firebase identities; scoped API/negative access checks, RM1 simulated transfer, stable replay, 1.8 kW synthetic readings and wallet debit verified; 66 targeted Python and 41 targeted Flutter tests passed during presentation implementation |
| Native Android | Physical phone Staging and isolated V2 test sessions exercised registration/email verification, Owner/Tenant property flows, monitoring, wallet, payment/receipt and notification surfaces. The complete current native regression matrix remains open. |

The presentation source and release documentation undergo the normal repository
CI on their own PR and on main. See [Actions](https://github.com/Thngyh/EaZy/actions)
for the exact latest run and commit. Prior rehearsal evidence is dated and does
not imply that a temporary URL stays reachable. No account credentials,
private configuration, recording or test identity data are bundled.

## Remaining validation and delivery

- Maintain a repeatable Spark presentation session, verify the current link on
  the moderator's handset, and check available free-plan usage before the event.
- Complete the full native platform matrix, including receipt saving and
  background notifications on supported Android versions and real devices.
- Complete real ESP32/PZEM calibration, binding, authenticated telemetry,
  clock/offline replay, hardware feedback and independent verification of safe
  actuator behavior. Firmware build and the earlier low-voltage model
  demonstration are separate from production end-to-end hardware validation.
- Validate production identity/rules, infrastructure, monitoring, recovery,
  real-payment compliance, utility tariff evidence/changes, signing and
  distribution before commercial use. Spark and temporary tunneling provide
  a bounded FYP Staging route; no production or paid deployment is included.

See [Spark runbook](SPARK_PRESENTATION_RUNBOOK.md), [open issues](../OPEN_ISSUES.md)
and [release notes](RELEASE_NOTES.md).
