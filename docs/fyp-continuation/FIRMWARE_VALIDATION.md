# M2 firmware software validation

30 November 2026, Asia/Kuala_Lumpur. **HOST-SIDE TEST VERIFIED; FIRMWARE COMPILED;
PORTABLE CONTRACT VERIFIED; HARDWARE VALIDATION PENDING.** Overall FYP PARTIAL.
Target compilation refers to published d1fa932; the subsequent ACK/linkcheck
follow-up still requires its own exact-head target build.

The user replied “先继续使用假设” to the missing-firmware/pinout question.
This authorizes explicitly labelled software assumptions, not wiring, upload or
electrical switching. Inspected15 EaZy refs/available attachments did not locate
earlier firmware. This is not proof no historical implementation exists elsewhere.

## Implementation and contract

The isolated `firmware/` module contains a portable C++17 core plus Arduino
adapters. Generic `esp32dev`, PZEM RX16/TX17, I2C21/22, SPI18/19/23/CS13,
OLED0x3c/SSD1306-128x64 and PZEM0xf8 are **UNVERIFIED assumptions**. RX16/TX17
can conflict with PSRAM variants. CP2102 identifies a USB interface, not the board.
`kHardwareConfirmed=false` blocks all hardware/network adapter initialization.
There is no relay/contactor GPIO or real actuator; confirmed supply remains UNKNOWN.

Read-only PZEM function04/CRC/LSW-first registers preserve integer Wh, including
the32-bit maximum, as fixed decimal kWh without floating conversion. All six
measurement fields, explicit MYT timestamp/null clock semantics, statuses,
binding/epoch,1–60 ordered events, JS-safe sequences and64KiB request bound match
the current backend. Plausibility bounds match PzemMeasurements. The server's
additional apparent-power and continuity checks remain authoritative; malformed
or conflicting evidence is not reclassified as billable consumption locally.

The queue reserves sequence durably before append, persists one in-flight range,
retains original capture metadata, verifies exact complete ordered ACKs with
standard SHA256, keeps terminal fault evidence, and replays PENDING projections.
No credential is persisted in queue records. Old data is never reassigned to a
new binding/epoch. Counter decrease retains the original reading for quarantine
and persistently stops new capture. Missing/full/corrupt/torn storage fails closed.
FAT replacement interruption leaves all `.new`/`.bak` files for manual recovery.

Adapters implement Wi-Fi reconnect, read-only DS3231/oscillator-stop checks,
original diagnostic OLED glyphs, MicroSD buffering, private-IPv4-only direct
HTTPS, normal CA/identity/validity verification, bounded ACK body/nesting, SDK
I/O timeouts, credential association checks and backoff. No real credential,
Firebase configuration, cloud connection, secret, device command or upload is
included. The entrypoint remains inactive until separately authorized hardware
confirmation and private provisioning. Adapter runtime behavior is **IMPLEMENTED BUT UNVERIFIED** on
physical hardware. Genuine target compilation subsequently passed below.

## Actual execution

`backend/.venv/bin/python firmware/tools/run_host_tests.py --sanitize` compiled
the real portable sources with g++14.2.0, C++17, Wall/Wextra/Werror/Wpedantic,
AddressSanitizer and UndefinedBehaviorSanitizer. **48 passed,0 failed**.
The executable emitted60 actual C++ mixed-status wire events; the unchanged
backend `DeviceBatch` accepted them and their exact decimal/null/timestamp shape.

Cases include standard CRC32/SHA256 vectors, known read-only Modbus request,
register ordering/maximum energy, corrupted CRC, warmup/timeout/no invented zero,
leap calendars/oscillator failure/invalid BCD, private endpoint/token guards,
record round-trip/every-byte corruption, missing card/state/journal, torn append,
sequence reservation gaps, in-flight/state-save failures, reboot/lost response,
partial/reordered/wrong ID/binding/epoch/schema/quality ACKs, pending projection,
durable quarantine/fault-write failure, compaction failure, out-of-order journals,
counter reset, sequence exhaustion, same-association credential rotation,
Retry-After overflow/leading zeros, authentication pause and inactive outputs.
These are real native executions and fault injection, not physical media tests.

Local PlatformIO6.2.0 installation succeeded in a separate temporary venv.
Canonical SDK registry HTTPS hit enforced proxy403; one bounded45s
`pio pkg install --global --platform platformio/espressif32@8.0.0` timed out.
Official Espressif32v8.0.0 and ArduinoJsonv7.4.3 release metadata were verified
using normal GitHub API. No SDK registry substitution, TLS bypass, trust import
or proxy change was attempted. **No local ESP32 compilation occurred.**
The new exact-head firmware CI job executes native tests, then the real pinned
PlatformIO target build without upload. Its result must be observed, not assumed.

Private command logs/results are in `/tmp/eazy-fyp2-continuation-20261130`.
Firmware source manifest records exact source bytes, excludes generated binaries,
private config and the manifest itself. Main/backend/Flutter behavior is preserved.
Existing source critical hashes and historical PR/worktree preservation remain
required before publication. No old PR modifications or main merge are permitted.

## Remaining acceptance gates

- Retrieve complete target build logs/resolved SDK versions when storage access
  permits. Exact pinned target compilation and binary size are now verified.
- Confirm exact ESP32 board/PSRAM and all pins, electrical levels, module versions,
  PZEM/RTC addresses and display geometry with qualified physical review.
- Actual non-secret provisioning process, same-binding credential rotation,
  CA/SAN verification, expired/wrong/untrusted certificate rejection and RTC loss.
- SD absent/full/torn records/rename interruption, repeated real power cuts,
  metadata flush durability, recovery procedure and sequence non-reuse.
- Real PZEM calibration/accuracy, CT direction, counter reset/meter replacement,
  capture cadence, display, Wi-Fi loss/reconnect and buffered HTTPS replay.
- Real device→local HTTPS→emulators→authorized Flutter evidence, separately from
  the already verified synthetic Python vertical slice. M3 remains BLOCKED.
- No mains wiring, physical upload/actuation or hardware safety acceptance is
  authorized here. Wallet/Device Binding historical concurrency risks stay OPEN.

M2 portable software, target compilation and contract gates passed within the
stated scope. Physical adapter acceptance remains pending. The overall candidate
is PARTIAL, including the extended concurrency failures recorded below. No cloud,
Staging/Production or physical readiness is claimed.


## Subsequent genuine execution evidence

Published head `d1fa9328788d97d8d5540cb5128162d308cc9b22` completed
[workflow46368806107](https://github.com/Thngyh/EaZy/actions/runs/46368806107)
with all three jobs SUCCESS. The normal Actions annotations are independently
readable through GitHub API even though full log/artifact storage is HTTP403.
[Sanitized exact-head evidence](CI_d1fa932_Summary.json) retains their values.

- Real `pio run --project-dir firmware` completed and verified the generated
  firmware file:396272 bytes, SHA256
  `6713a7e19db7e6bf3cfde530d77c128ae4d487f6690270a9a0d1154071a07b30`.
- Same-head native48 tests and60-event schema contract succeeded with sanitizers.
- Windows778 and Linux778 backend tests executed,0 failures/errors/skips.
- Genuine Firebase suite40 executed,0 failures/errors/skips.
- Flutter analysis, tests and Web build steps succeeded; full execution logs
  remain inaccessible. Same unchanged Flutter source had154 local tests pass.
- Real Android APK build, not a conditional skip:157318141 bytes, SHA256
  `5aef3e78ee3cd1905eb645b0361795dc3227b9a2f22aa8c730ce7fd9b5a73d11`.
  No Android device/emulator execution or physical firmware upload occurred.

A new local permanent test compiles the actual C++ encoder/queue/ACK sources,
passes generated synthetic observations through Python's normal verified TLS
transport into real Auth/Firestore/RTDB, and feeds actual server receipts back
into the C++ ACK core. Injected503 after a durable partial commit preserves the
exact original batch. Replay returns correct duplicate receipts, exactly three
accepted readings, latest NO_DATA, synthetic origin, billing_eligible:false and
unchanged financial fingerprint. **1 executed/passed**. This is portable-contract
integration; ESP32 TLS/network and SD drivers were not executed by Python.
The first command omitted --run-emulator and skipped1; retained as SKIPPED,
then corrected to execute the test in a fresh emulator session.

A subsequent once-planned full local suite returned **39 passed,2 failed** at
original join-approval and pricing-CAS concurrency assertions. It is preserved
and does not become a pass because the earlier CI was green. Provider logs are
retained; that failed run did not capture full Firestore/Auth state before its
fixture cleanup, which cannot be reconstructed afterward. Bounded subsequent
observations and narrow pacing follow-up are documented in
[extended concurrency](EXTENDED_CONCURRENCY_REVIEW.md). Historical Wallet and
Device Binding remain OPEN. Source manifests distinguish subsequent test-only
bridge additions from the exact d1fa932 compiled target.


## Final source follow-up before publication

Review found C++ accepted an illegal nonempty original_quality on a non-DUPLICATE
receipt, while the unchanged backend DeviceAck rejects it. The new permanent
negative case reproduced48 pass/1 fail. The first harness version captured failed
stdout without printing it; that evidence gap was corrected, and the deterministic
failure was observed and retained. The one-condition enum guard now matches the
backend contract. **49 native tests plus60-event schema check pass**, and the
actual C++ wire/ACK→verified TLS→emulator test was executed again and passed1 on
the modified core. No queue cursor or financial/authorization behavior was relaxed.

The default disabled image can dead-strip unused adapters. A separate compile-only
`esp32dev-linkcheck` profile now retains their full symbol graph, including SD,
RTC, PZEM, display, TLS and SHA256. Its retained function is never called by setup,
loop, tests or an external command; the normal hardware-confirmed flag staysfalse.
It performs no physical action or upload. **This new full-adapter link build is
pending the next exact-head CI**, rather than inferred from the earlier396272-byte
inactive image. A metadata-only helper reports resolved public package names,
versions and manifest hashes after the real build. It reads no private config.
