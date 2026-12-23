# Permissions, tenancy and protected operations

**V2.0 current access:** a Tenant may have multiple properties, including
across Owners, with at most one active tenancy per Tenant per Property.
Current access and revocation are checked by the backend for each resource;
private wallet details are actor-scoped. The Owner can archive a Property with
retained credit after dependency checks. Read-only history remains protected.
See [approved V2 requirements](v2/MASTER_SPECIFICATION.md) and
[current status](v2/CURRENT_STATUS.md); earlier scope proposals follow.

Stage 3 live and usage APIs reuse Stage 2 transactional current point grants.
No client RTDB/Firestore subscription is enabled. Local simulator ingestion is an
emulator operator process with administrative access, never an Owner/Tenant token
accepted as a physical-device credential. Current binding/Owner/epoch checks still
apply. See [trust boundary and revocation details](STAGE_3_TELEMETRY.md).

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

Production identity provisioning, role immutability process, RTDB/Web stream
revocation, account deletion and financial-verifier trust policy require review.
Stage 2 implements local explicit tenancy grants and current transactional lookup
as described below. Direct client rules remain deny-all; live streams and the
financial-verifier workflow are unimplemented. See [report](STAGE_2_REPORT.md).

## FUTURE DEPLOYMENT VALIDATION

Prove API and Firebase denial behavior independently, including direct REST calls,
guessed IDs, stale tokens, active streams, multi-property users and termination
concurrent with transfers. Review IAM, token revocation/account-disable behavior,
join-code abuse resistance, privacy exports and cross-environment isolation.

## Stage 2 implemented authorization

**APPROVED REQUIREMENTS:** exactly Owner/Tenant; a join code grants no access;
current ownership and ACTIVE tenancy govern every backend operation. Termination
revokes all associated resource access immediately. Other tenants' private data
is never made readable by sharing a unit.

**IMPLEMENTATION PROPOSALS, implemented for review:** Firebase verification reads
the current server-controlled role on every request. No role switch, Both role,
public role assignment or production signup is added. Business Services re-read
ownership and `tenancyAccess` plus the referenced ACTIVE tenancy within the same
Firestore transaction as reads/writes. The Stage 1 ScopeRepository is backed by
this same service. No positive permission cache or token membership claim exists.
Unknown/non-owned resources return scoped 404; wrong-role mutations return 403.

Owner can create/edit own property/unit/point, manage own invitations/requests,
view property/unit tenant histories, end tenancy, rename owned local devices and
assign/unassign/replace them. Tenant sees property metadata, exact approved units
and points, and the current logical device attached to an approved point. Tenant
cannot enumerate devices, other members, invitations, Owner history or audit.
One active tenancy per property/Tenant may hold multiple units/points; many
Tenants can share a unit. Empty explicit scopes grant property metadata only.

Tenant can list own join-request status, including rejected/approved status after
termination. This receipt contains only identifiers/status/timestamps, no property
name/address/device information; it is not an active tenancy or property grant.
Tenant tenancy APIs expose current ACTIVE records only. Ended records stay Owner-
readable for evidence. Existing tokens become insufficient immediately when a
termination transaction commits; an in-flight authorized snapshot that preceded
that commit is not retroactively erased. UI refresh is convenience, never authority.

Invitation policy: 256-bit random URL-safe secret, SHA-256 only at rest, default
24h lifetime (API 1–168h), explicit revoke, five submitted attempts per account per
10-minute fixed window including invalid attempts. Account creation/abuse policy
and network-level rate limiting remain future deployment validation. Approval
validates all exact parent relations. Pending/active deterministic guard prevents
duplicate membership. Same approved request+scope returns the same active tenancy;
conflicting/already-ended replays return 409. Rejections are replay-safe.

Device enrollment is local operator-only pending reviewed production credentials.
No Tenant can self-register or claim another Owner's identity. Device capability
is a separate immutable false flag; a name does not establish physical coverage
or control. Historical assignments are Owner-only; Tenant sees current binding.

Future Auto Transfer processing must re-read ACTIVE tenancy in the same financial
transaction; cleanup alone is insufficient. Stage 2 has no rules to disable and
implements no financial/background worker. Ending tenancy preserves all history;
remaining Home credit settlement requirements remain reserved for that later stage.

Invitation expiry/revocation blocks new submissions. Already-PENDING requests
remain separately decidable by the correct Owner; reject them separately when
withdrawing an invitation. Submitted attempts with a syntactically valid code
count toward the per-account limit; malformed bodies fail validation first.
