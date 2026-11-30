# M2 firmware software validation

30 November 2026, Asia/Kuala_Lumpur. **PARTIAL — HOST-SIDE TEST VERIFIED;
ESP32 COMPILATION PENDING; HARDWARE VALIDATION PENDING.**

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
confirmation and private provisioning. Adapter code is **IMPLEMENTED BUT UNVERIFIED**
until genuine target compilation and runtime evidence are available.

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

- Genuine ESP32 target compile; actual resolved SDK/tool versions and binary size.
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

Overall M2 is PARTIAL until compilation and applicable software integration gates
pass. No cloud/Staging/Production or physical readiness is claimed.
