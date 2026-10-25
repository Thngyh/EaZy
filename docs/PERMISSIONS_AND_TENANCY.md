# Permissions, tenancy and protected operations

## APPROVED REQUIREMENTS

Only Owner and Tenant are application roles. Users requiring both use separate
logins. Owner manages properties, units, tenants, monitoring points and device
configuration. Tenant access depends on active tenancy; join codes require Owner
approval. Ending tenancy immediately revokes its scope, disables associated Auto
Transfer rules, preserves history and leaves Home credit for Owner-managed
settlement. No automatic redistribution is allowed.

Backend authorization is mandatory. Shared Home members may view its contribution
and electricity-deduction history; other tenants' Personal Wallets remain private.
Test top-up verification is a protected operational workflow, not a third role.

## IMPLEMENTATION PROPOSALS

### Identity and scope

Firebase ID tokens establish authenticated identity. FastAPI validates them using
the correct environment/project and resolves a server-controlled single role.
Never accept role, Owner ID or tenancy status from a request body as authority.
Record/service identities and devices are technical principals, not extra app
roles. Role creation/change rules, account recovery and verifier identities need
review before implementation.

Owner authorization traverses ownership from resource to property; Tenant
authorization traverses an active tenancy to its explicit allowed scope and
Monitoring Points. Do not assume one tenancy authorizes every point in a property
unless that scope was explicitly granted. Owner cannot read a Tenant's unrelated
Personal Wallet simply because the Tenant rents their property.

### Access matrix

| Resource/action | Scoped Owner | Active scoped Tenant | Ended/unrelated Tenant |
| --- | --- | --- | --- |
| Own properties/units and point configuration | Manage | Read granted display scope | Deny |
| Join request | Approve/reject own property | Create/read own request | No property access; request policy scoped |
| Tenancy | Manage own property membership | Read own active membership | Own account/history policy only; ended property denied |
| Live telemetry, usage, estimates, reports/AI | Read own property | Read granted point scope | Deny |
| Own Personal Wallet | Not via Owner scope | Read own, initiate allowed transfers | Own Personal Wallet remains accessible |
| Another Tenant's Personal Wallet | Deny | Deny | Deny |
| Shared Home contribution/deduction history | Read own point | Read granted Home scope | Deny ended property scope |
| Manual Personal-to-Home transfer | No Tenant impersonation | Own funds to active granted destination | Deny |
| Auto Transfer rules | No Tenant funds impersonation | Manage own rule to active destination | Disabled for ended scope |
| Pricing/device configuration | Manage own scope | Read permitted results only | Deny |
| Owner Stop/Restore | Manage own controllable point | View only | Deny |
| Test top-up approval | Role alone insufficient | Role alone insufficient | Role alone insufficient |
| Ledger/assessment direct mutation | Deny; Services only | Deny; Services only | Deny |

Protected verifier workflow requires a separately allowlisted operational identity
and audited authentication. Exact mechanism, environment enablement and whether
self-verification is forbidden remain open; it must never become a public
`role=admin` signup option. Clients cannot approve their own request by changing
status or calling an unprotected operational endpoint.

### Join and end-tenancy lifecycle

Proposed lifecycle: request `PENDING → APPROVED|REJECTED|CANCELLED|EXPIRED`, active
tenancy `ACTIVE → ENDED`. Owner approval transaction rechecks request state,
ownership and desired scope, then creates membership/audit/outbox. Possessing a
join code creates a request, not live access. Hash codes at rest, enforce expiry,
revocation and attempt limits; exact policies are proposals.

End-tenancy transaction writes `ENDED`, ended time and a new authorization version.
All protected reads, mutations, Auto Transfer checks and new subscriptions resolve
current membership; stale ID-token role claims never preserve ended access.
Associated rules become effectively disabled immediately because their membership
is no longer active. Resumable cleanup then marks each persisted rule disabled,
removes live subscriptions and invalidates scoped projections/tokens. This avoids
an impossible unbounded Firestore transaction for many rules.

Use no positive tenancy authorization cache initially unless immediate invalidation
is proven. A transfer transaction reads membership so its serialization order with
termination is explicit. Already completed authorized transfers remain history;
revocation does not rewrite them. Server endpoints deny all new access after the
authoritative end transition. Long-lived streams and any direct RTDB read paths
need a current-membership revocation mechanism, not just a cache TTL.

### History, privacy and settlement

Retain audit, billing and transaction evidence after termination, but retention
does not grant continuing read access to ended property or Home Wallet. Tenant's
own Personal transaction receipts can retain a minimal historical destination
reference without reopening shared Home history; exact redaction/export policy
is open (OI-16). Owner-managed settlement policy is unresolved: no automatic
Personal refund, redistribution or new Owner cash-out function is approved.

Home history is a tailored response/projection, not a join to full Personal
records. Notifications use minimal payloads; recheck current tenancy before
delivery/stream updates where feasible. Already received device caches/messages
cannot be remotely erased with certainty; clear scoped app caches on revocation
and do not conflate server permission revocation with deletion of prior knowledge.

### Security and error contracts

Default deny. Validate resource ancestry and environment on every sensitive API
and transaction. Client rules must deny direct financial/control authority writes;
backend service accounts still require authorization checks because Admin SDKs
bypass rules. Use request limits and stable deny errors without revealing other
users' existence. Privileged operations create audit evidence and idempotent
results; secrets, tokens and full private evidence are redacted from logs.

Prefer 401 for invalid authentication, 403 for denied known scope, and policy-
consistent 404 where resource enumeration must be hidden. Stale membership or
configuration yields a fresh authorization decision rather than trusting a prior
screen. See [API contract](API_CONTRACT.md) for consistent envelopes.

## UNVERIFIED TECHNICAL ASSUMPTIONS

Identity provisioning, role immutability process, detailed scope granularity,
RTDB/Web stream revocation, account deletion and verifier trust policy require
review. Stage 1 adds emulator-only Firebase identity verification, current-role
lookup and deny-all client rules/resource repository. No tenancy grants, streams
or financial-verifier workflow are implemented. See [report](STAGE_1_REPORT.md).

## FUTURE DEPLOYMENT VALIDATION

Prove API and Firebase denial behavior independently, including direct REST calls,
guessed IDs, stale tokens, active streams, multi-property users and termination
concurrent with transfers. Review IAM, token revocation/account-disable behavior,
join-code abuse resistance, privacy exports and cross-environment isolation.
