# Future hardware stage — software interface handoff

2 December2026 (Asia/Kuala_Lumpur). **INTERFACE / SOFTWARE EVIDENCE ONLY.**
Physical integration is explicitly deferred by the current authorization. This
checklist is not permission to flash, wire, measure, activate GPIO or switch mains.
Preserve the existing firmware and its unverified `kHardwareConfirmed=false` guard.

## Existing software boundaries to reuse

- Dedicated device HTTPS listener (`eazy.device_listener`), separate from the
  human API. Local synthetic verification uses owned loopback TLS18443, genuine
  certificate verification and `demo-eazy-local` emulators only. No production
  endpoint, real enrollment secret or cloud listener is provisioned.
- Current logical device/monitoring-point binding, immutable source/energy epoch,
  scoped signed credentials and strict validated event/batch contract. Binding
  replacement retains history; physical coverage must not be inferred from names.
- `simulator.device_client`: durable synthetic queue, exact ACK accounting,
  duplicate/conflicting replay and recovery. Do not replace the original virtual
  meter or promote pilot evidence to financially eligible data.
- Existing portable/Arduino firmware core and SD/RTC/OLED/Wi-Fi/HTTPS adapters.
  Host tests and ESP32 compilation are prior software evidence, not board/runtime
  measurements. Preserve its source manifest; no new physical assumptions approved.
- Accepted Firestore observations → RTDB projection/recovery → authenticated
  read API → normal Flutter monitoring/history/report/analysis UI. Unknown, gaps,
  stale/offline, quality and supply observation remain distinct.
- Pilot telemetry remains non-billable. No measured-usage wallet debit, Stage5B
  P01–P11 activation, real payment, FCM or physical switching in this phase.

## Evidence required before a future hardware execution approval

1. Confirm exact board, ESP32 revision, PZEM model, UART/voltage compatibility,
   verified pin assignments, power/isolation/earthing and qualified supervision.
   Previously permitted software assumptions are not a confirmed wiring table.
2. Confirm RTC/time source/MYT alignment, counter reset policy, calibration/reference
   meter and an agreed quality/coverage evaluation plan. Preserve cumulative energy.
3. Review real storage/queue/SD power-loss durability, monotonic sequence and epoch
   recovery, replay/ACK behavior, overflow and safe offline reconnection.
4. Review Wi-Fi/TLS root trust, normal certificate validation, secure credential
   provisioning/rotation/revocation and the authorized destination; no embedded
   reusable secret or trust bypass.
5. Obtain separate explicit firmware upload/runtime authorization. First supervise
   observation-only telemetry; record actual board/screenshots/measurements, timing,
   source identity, calibration and application values against reference evidence.
6. Keep physical supply UNKNOWN until independently validated feedback exists.
   Relay/contactor design, fail-safe behavior, expired-command rejection, safety
   locks and qualified mains testing require another distinct approved scope.
7. Keep hardware outcomes separate from software/emulator results and cloud UAT.
   M3 remains pending until actual physical evidence is accepted.

See the preserved [firmware guide](../../firmware/README.md),
[firmware validation](../fyp-continuation/FIRMWARE_VALIDATION.md) and
[software runbook](../fyp-continuation/DEMO_RUNBOOK.md). No physical operation was
performed to prepare this handoff.
