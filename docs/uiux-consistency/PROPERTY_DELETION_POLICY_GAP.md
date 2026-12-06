# Property deletion — supported review and blocked lifecycle

7 December 2026, Asia/Kuala_Lumpur. Approved UI work; **no deletion/archive policy
is inferred**. The base is PR19 at3deb6295b8d5ecfc0240938e16d64f792b6a2971.

The existing repository exposes create/read/edit, immutable audit events and
transactional relationships. It has no Property DELETE/archive contract and no
UnitOfWork.delete operation. Property creation already records an audit event.
OI-18 keeps retention/erasure/backup lifetime unresolved. Even an otherwise empty
Property is therefore not an approved history-free erasure case.

The Owner Edit Property dialog now has a destructive-colour Delete property entry,
a named confirmation and Cancel. Confirm performs only the new protected
`GET /api/v1/properties/{id}/deletion-status`. It checks current Owner role and
ownership in the same transaction as bounded existence queries:

| Evidence | Inspection |
| --- | --- |
| Rooms / monitoring points | Property-scoped units / monitoringPoints |
| Device binding history | Property-scoped deviceBindings, including ended history |
| Tenant history / active tenants | Property-scoped tenancies, plus ACTIVE filter |
| Join requests / invitations | Property-scoped joinRequests / joinCodes |
| Wallet links | Property-scoped Home Wallet records; no Personal Wallet disclosure |
| Audit history | Property-scoped auditEvents |
| Complete financial history clearance | Unknown unless a linked Wallet record establishes presence; absence of a current wallet is not absence of historical ledger evidence |

`can_delete` is always false and response validation requires false. The UI explains
which dependencies exist, flags changed versions and reports unknown financial
clearance. It does not clear, cascade, tombstone or archive any record. There is
no success notification, list removal, fake200 deletion or DELETE fallback.
Unsupported responses fail closed. Retry reissues only a read; denial/loading never
retain an earlier dependency list. Financial and all other historical records stay.

Permanent service/API tests cover Owner/other Owner/Tenant, missing authentication,
missing records, repeated checks, related evidence and the absent DELETE route.
A genuine-emulator case checks actual identities, complete scoped historical rows
and financial fingerprints before/after inspection. Cancellation does not request
delete status. No Wallet/ledger semantics, retry budget or scope policy is changed.

Actual removal and post-removal navigation are **BLOCKED for all current states**.
A future independent lifecycle decision must define archive versus erasure, audit/
financial/device/tenant retention, access and invitation handling, concurrency,
recoverability and backup obligations. This document does not select that policy.
