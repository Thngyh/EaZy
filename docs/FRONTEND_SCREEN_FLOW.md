# Frontend screen and interaction flows

**V2.0 current navigation:** Owner uses Home, Properties, Wallet, Tenants and
Account; Tenant uses Home, Property, Wallet and Account. Mobile uses the bottom
navigation; wider screens use the header menu. Property detail contains usage,
pricing/setting and Join Code/management actions as appropriate. Personal Wallet
transfers select a named Home Wallet, and successful transfers expose a PDF
receipt. Notifications include property attention notices. See
[approved V2 specification](v2/MASTER_SPECIFICATION.md) and
[billing/consumer UI continuation](v2/BILLING_WALLET_CONTINUATION.md).
Earlier stage flow diagrams below are retained for historical reference.

> Stage 4 adds [authenticated wallet screens and an isolated verifier route](STAGE_4_WALLETS.md#flutter-and-original-asset-provenance) to the existing Owner/Tenant workspace. Financial responses are backend-sourced and all credit is explicitly simulated.

Stage 3 extends the existing Property → Monitoring Point detail flow with
Live monitoring / usage. The responsive view polls scoped backend reads, shows
V/A/W/raw kWh, reporting freshness, simulation provenance and partial hour/day/month
usage. Denied refresh clears live/history data and stops polling. No direct RTDB
subscription, supply-state inference, financial or physical control flow is added.
See [Stage 3 policies](STAGE_3_TELEMETRY.md).

Stage 2 management is implemented as described in the final section: authenticated
Owner/Tenant property workspaces, units, requests/approval, tenancies, monitoring
point configuration and logical devices. Earlier financial/control/AI flows
remain future proposals. [Stage 2 results](STAGE_2_REPORT.md) distinguish runtime
evidence from unimplemented behavior; [Stage 1](STAGE_1_REPORT.md) remains historical.

## APPROVED REQUIREMENTS

Flutter/Dart supports Owner Web, planned Owner Android and Tenant Android with
shared reusable components, responsive layouts and the verified yellow/white
[design system](DESIGN_SYSTEM.md). Exactly Owner/Tenant roles, separate logins,
active-tenancy access, free Monitoring Point naming and truthful financial/control
status apply. Stage 0 creates no screens.

## IMPLEMENTATION PROPOSALS

### Entry and session

Sign in → resolve authenticated single role and current scopes → Owner shell or
Tenant shell. Registration/account provisioning details require review; no Both
option or role-switch button. To use the other role, sign out and use its separate
account. Token expiry leads to a controlled sign-in/retry flow, not local bypass.

Tenant with no active tenancy sees their own Personal Wallet and a join-code
request flow. Submission displays Pending Owner Approval and grants no monitoring
or Home Wallet access. Owner approval activates the agreed scope. Rejected or
expired requests expose a clear next action without leaking unrelated properties.

### Owner routes

| Area | Flow and behavior |
| --- | --- |
| Overview | Owned properties → units/points → scoped live status, estimate and credit |
| Property management | Create/edit property and units; manage join codes/requests and active tenancies |
| Monitoring Point setup | Enter free name, assign scope, review installation coverage; no mandatory circuit-type selector |
| Device configuration | Bind/replace device; explain history continuity, coverage verification and control capability |
| Point detail | Separate live metrics/freshness, usage, pricing estimate, Home credit where prepaid, device connectivity and supply confirmation |
| Pricing | Custom RM/kWh + effective date, or TNB estimate policy; show scheduled next-period mode change and historical versions |
| Home history | Incoming contributions, electricity deductions, outstanding charges and corrections; no private Personal balances |
| Power | Confirm Stop with optional reason; Restore shows any remaining credit/safety lock; desired/pending/actual separate |
| Tenancy end | Explain immediate access/rule revocation, retained evidence and Home credit retained for settlement |
| Reports / AI | Authorized disjoint usage totals, estimates, prediction horizons, anomaly/insight details and confidence |

Monitoring-only detail has estimated cost and live usage without a credit-empty
alarm, wallet deduction action or automatic credit-zero cutoff. Do not claim
unsupported physical control is active just because a control button exists.
Configuration transitions such as disabling prepaid with outstanding debt are
open issues, not arbitrary form behavior.

### Tenant routes

| Area | Flow and behavior |
| --- | --- |
| Home | Active tenancy/point selection → current usage, estimated cost and shared Home credit |
| Personal Wallet | Own balance/history → FYP test top-up request → pending/verified/rejected receipt |
| Manual contribution | Choose active Home Wallet and amount → review debt settlement/available credit → confirm → idempotent operation receipt |
| Shared Home history | Read incoming credits/deductions for authorized wallet; other Personal histories inaccessible |
| Auto Transfer | Enable/Disable → destination → 0–100% slider → RM10/20/50/100/Other → confirm/save |
| Usage / reports / AI | Authorized history, next-day and month-end usage/cost prediction, anomalies and energy-saving insights |
| Notifications | 30/10/0 credit warnings, scoped events and command outcome updates with accurate confirmation |
| Account / tenancy | Own account and join-request status; loss of scope returns to allowed own-account routes |

Auto Transfer confirmation explains all-or-nothing transfer and that insufficient
Personal funds can leave credit zero. Avoid promising supply restoration while
Owner Stop/safety locks remain. Explain new refill reference and displayed cap;
refunds retain the previous cycle. Do not let the client choose financial truth
from stale cached values.

### Interaction states and revocation

Every data screen has loading, empty, stale/offline, unauthorized, validation and
retry states as relevant. A timed-out transfer shows “Checking transaction” and
uses the same operation key; it does not invite blind duplicate submission.
An accepted Stop says “Stop requested”, followed by confirmed physical state only
when evidence arrives. Retry failure/expiry remains visible.

On tenancy termination, clear affected scoped caches/subscriptions, dismiss
unauthorized in-flight forms and navigate to the Tenant's remaining allowed
scopes/Personal Wallet. Server authorization remains decisive if the UI has not
yet received the update. Do not keep ended shared history accessible via a deep
link, browser back navigation or cached authorization flag.

Display all user-facing billing times in Asia/Kuala_Lumpur and format RM from
integer sen. Currency and energy charts have accessible text/table alternatives.
Use official-estimate disclaimers, honest data freshness and explicit FYP test
credit labels; do not claim real gateway settlement or AI-driven cutoff.

## UNVERIFIED TECHNICAL ASSUMPTIONS

Route names, state-management/router packages, responsive breakpoints, font
delivery, chart library, exact Owner-managed settlement UI and account onboarding
are not selected. No complete FYP1 screen/asset reuse is approved beyond the
verified theme reference.

## FUTURE DEPLOYMENT VALIDATION

Exercise Owner Web and Tenant Android end-to-end with slow/retried requests,
stale telemetry, failed commands, multiple active scopes and revocation while a
screen is open. Verify keyboard/screen-reader access, text scaling and no private
Personal data exposure in shared views. Owner Android remains a planned platform.

## Stage 2 implemented flow

**IMPLEMENTATION PROPOSALS, implemented for review:** the Foundation diagnostic
and Planned tabs remain from Stage 1. Identity signs in through Firebase Auth;
`/me` verifies current role before displaying management. No selectable role.

Owner: My properties → Create / property workspace → Edit property, Units
(create/edit/details and per-unit Tenant list), Monitoring points (free text,
optional unit, prepaid config only), Requests (approve explicit scopes/reject),
Tenancies (active/history/end with optional reason), Invitations (show secret once,
copy/revoke). Owner Devices lists/renames local logical identities provisioned
through the operator script. Point details show current device and preserved
assignment history; assign/replace/unassign operates through the API.

Tenant: Authorized properties → workspace with only approved Units/Points →
resource details/current associated logical device. Join property / requests
submits a private code and shows server status. Refresh properties after approval.
Pending/rejected requests never show property metadata or fabricated membership.

All forms use shared verified EaZy Material 3 yellow/white theme. Actions wrap on
narrow screens; tab bars and content scroll. Loading, empty, API failure and
access-denied views are real async states. A refresh discards prior content while
waiting or denied. Open workspace/details refresh every 30 seconds; every API
call authorizes independently, including before the next refresh. No resource data
is persisted locally. Requests carry Firebase ID tokens, not client role fields.

Server page size is 50. Current workspace selectors fetch bounded pages (at most
101 cursors / about 5,000 records); very large-property search/filter UX remains
future work. Owner Android reuses the app but remains a planned support target.
No balance cards, payments, fake usage, switch actions or hardware success states
are introduced. Physical coverage is labelled unverified and devices local-only.
