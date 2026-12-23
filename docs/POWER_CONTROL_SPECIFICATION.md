# Power control and device command evidence

**V2.0 policy precedence:** the approved
[Master Specification](v2/MASTER_SPECIFICATION.md#9-low-balance-and-supply-control)
removes Auto Transfer and the RM10 restoration minimum. Only Rental Prepaid
supports cutoff or owner control in the simulated profile. Zero credit,
overdue debt, safety locks and explicit Owner Stop govern restoration; credit
must be positive and applicable restrictions cleared. Requested and simulated
acknowledged states remain distinct from physical confirmation.
See [current status](v2/CURRENT_STATUS.md). Earlier control proposals follow.

## APPROVED REQUIREMENTS

Automatic cutoff follows exhausted available credit after eligible Auto Transfers
fail to restore it. Positive credit restores automatically only if no active lock
blocks it. Owner Manual Stop requires confirmation and an optional reason;
Owner Manual Restore cannot bypass Credit Zero or safety restrictions. Tenant
top-up does not clear Owner Stop. No Emergency Override exists in FYP2.

Preserve desired, pending-command and physically confirmed actual states. Retry
is limited and honors expiry. Offline devices reconcile to the latest valid
desired state on reconnection. Never report unconfirmed switching as physical
success or equate offline with supply off. Keep controller power/communication
available while the managed load is off. Do not reset historical kWh. Appropriate
hardware and safe controlled-load tests are required before real installation.
Prepaid-disabled points have no automatic credit-zero cutoff.

## IMPLEMENTATION PROPOSALS

### Lock-based policy

Store independent lock causes: `OWNER_STOP`, `CREDIT_ZERO` and validated
`SAFETY_RESTRICTION` instances. Proposed desired-state derivation is:

```text
credit_zero = prepaid_enabled AND availableSen <= 0
              AND eligible_transfer_processing_completed
desired = OFF if owner_stop OR credit_zero OR any_safety_lock else ON
```

`eligible_transfer_processing_completed` cannot be a stale boolean detached from
the current financial/configuration version. Before OFF intent, serialize a final
eligibility/credit check. Durable events process after billing commits, allowing
eligible transfers before automatic cutoff. A failed worker is an operational
failure to recover, not proof that a physically delivered cutoff happened.

| Event | Lock effect | Restoration behavior |
| --- | --- | --- |
| Available credit reaches zero | After eligible transfer attempts, set Credit Zero | Blocks ON while exhausted |
| Transfer/refund makes available positive | Clear Credit Zero after fresh state check | ON only if Owner/safety locks absent |
| Owner Stop confirmed | Set Owner Stop, optional reason audited | Remains across top-ups and restarts |
| Owner Restore requested | Clear Owner Stop with scoped authorization | Cannot clear Credit Zero or safety locks |
| Safety restriction raised | Set validated safety lock | Release requires defined safety procedure |
| Prepaid-disabled point | Credit Zero inapplicable | Other locks and hardware capability still apply |

Owner Restore acceptance and resulting desired state are separate. If another
lock remains, report its cause and no physical ON claim. The API may clear Owner
Stop while returning “restoration blocked”; this exact response policy requires
review. It cannot report that a lock was bypassed.

### State and command model

- **Desired:** policy result `ON|OFF`, monotonically increasing revision, active
  locks and financial/configuration versions.
- **Pending command:** command ID, bound device/binding, action, desired revision,
  issued time, expiry, attempt count, delivery/ack status.
- **Actual:** latest authenticated physical observation `ON|OFF|UNKNOWN`, observed
  and received times, device/binding identity and evidence source. Retain last
  confirmed observation even when it becomes stale.
- **Connectivity:** online/offline/stale and last-seen, independent of actual state.

Proposed command lifecycle: `QUEUED → SENT → CONFIRMED`, with `FAILED`, `EXPIRED`
and `SUPERSEDED` outcomes. A transport acknowledgment means receipt only; it is
not `CONFIRMED` without required physical feedback. Same command ID is retried
idempotently. Retry limit, backoff, expiry duration, device clock trust and
feedback hardware remain unresolved (OI-12/OI-13).

Dispatch only the latest unexpired desired revision for the current binding.
Recheck locks/credit and version before delivery. New policy invalidates older
pending commands. Authenticated observations record what physically happened,
including delayed old actions, but an old acknowledgment cannot mark a newer
desired command confirmed. If stale OFF arrives after a refill, the backend must
record OFF honestly and reconcile to the latest valid ON intent; distributed
transport cannot promise that all in-flight physical actions vanish instantly.

### Reconnect and offline behavior

On reconnect, authenticate device identity and binding, obtain observed state
and last applied revision, and compare against current server policy. Do not
replay every queued command. Supersede stale/expired commands and issue only a
fresh command for the latest valid desired revision if reconciliation requires
it. A previous failed command is not silently revived past expiry.

Offline UI example: “Device offline. Last confirmed supply ON at 14:00. Desired
OFF; command awaiting confirmation.” A device can be offline with load ON, OFF
or unknown. Missing telemetry is not proof of disconnection or zero consumption.
Billing uses validated energy continuity when data returns, without resetting
kWh. Offline local behavior and safety failure mode require hardware/operational
validation; do not invent an autonomous cutoff policy.

### Capability and safe physical boundary

EaZy Core provides ESP32/PZEM monitoring. Physical switching needs an appropriate
Control Module/capability. The product requires cutoff/restore, but a
monitoring-only device cannot truthfully deliver it. Proposed enablement gate:
allow prepaid enforcement only where a validated control path exists, otherwise
expose a clear unsupported/not-commissioned state pending policy confirmation
(OI-14). This is unresolved, not a waiver of required control behavior.

Controller supply must remain independent of the disconnected managed-load path
so Restore can still be received. This specification is not wiring guidance.
Select isolation, switching components, protective devices and physical feedback
with appropriate electrical expertise. Test with a safe controlled load and
appropriate hardware before any rental-property installation. Software AI never
creates locks or sends switch commands.

### Authorization, audit and failure handling

Only current scoped Owner may Stop/Restore. Tenant can view authorized control
status but cannot issue commands; top-up only changes credit. Service identity
may reconcile derived credit locks, not impersonate an Owner Stop. Device identity
can report its own telemetry/observations only. Log actor, lock changes, desired
revision, command attempts, expiry, binding and physical evidence separately.

Command timeout results in pending/failed/unknown evidence, never successful
physical switching. FCM failure does not change locks. Database conflicts retry
policy reads; transport errors have bounded retry and alerting. Owner actions,
refills and acknowledgments racing each other must converge to latest policy
without erasing intervening observed events.

## UNVERIFIED TECHNICAL ASSUMPTIONS

No control hardware, feedback circuit, provisioning protocol, command transport,
offline failure policy, retry budget or safety-lock release workflow is selected.
Network receipt/relay intent alone is insufficient physical evidence. Firmware
and physical safety claims cannot be verified by documentation.

## FUTURE DEPLOYMENT VALIDATION

Validate lock truth tables, out-of-order commands/acks, expiry and reconnect with
a simulator first. Then collect physical feedback, controller-powered-while-load-
off and repeated safe switch-cycle evidence on a controlled load. Real installation
requires a separate competent hardware/safety review and authorization.
