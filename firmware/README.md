# EaZy ESP32 firmware — software candidate

30 November 2026. Software implementation, not hardware acceptance. No upload or
mains operation is authorized. The user allowed explicit development assumptions;
[hardware_assumptions.hpp](config/hardware_assumptions.hpp) is UNVERIFIED and
`kHardwareConfirmed=false`. No relay/contactor GPIO is assigned.

The portable C++ core preserves the existing v4-A schema and native PZEM integer
register units. Arduino adapters implement read-only PZEM, DS3231, assumed SSD1306
128x64, SD, Wi-Fi and verified HTTPS. **The target compiled successfully in exact-head CI; adapters are
not physically verified.** The entrypoint returns before hardware
or networking initialization because `kHardwareConfirmed=false`.

PlatformIO6.2.0, official Espressif32v8.0.0 and ArduinoJson7.4.3 are pinned.
The platform's transitive SDK/tool packages follow that release's constraints;
this is not a complete vendored or independently frozen SDK lock. Canonical
registry SDK acquisition is blocked locally; no registry/TLS substitution.
Host g++14.2.0/OpenSSL3 are used only by the separate test harness. App locks
remain unchanged. CI builds the development target only; no upload operation.

```sh
# From repository root with the frozen backend dependencies installed:
backend/.venv/bin/python firmware/tools/run_host_tests.py --sanitize
# Separate tool environment; SDK packages must use normal canonical registries:
python -m venv /tmp/eazy-firmware-tools
/tmp/eazy-firmware-tools/bin/python -m pip install -r firmware/requirements-build.txt
PLATFORMIO_SETTING_ENABLE_TELEMETRY=no /tmp/eazy-firmware-tools/bin/pio run -d firmware
```

`config/config.example.hpp` contains empty non-secret placeholders. A local copy
named `private_config.hpp` is ignored. It must never enter a commit, screenshot or
public build artifact. Do not populate it with real credentials during this gate.
The exact private IPv4 ingress, dedicated port, matching IP certificate SAN and
public CA trust are required; no DNS/public endpoint or HTTP fallback exists.
Certificate hostname/chain/validity checks use the SDK's normal TLS implementation.
RTC oscillator-stop/invalid calendar prevents trusted timestamps; no RTC write,
NTP fallback or certificate-verification bypass exists. Actual SDK TLS behavior,
CA rotation and clock recovery remain hardware/runtime validation requirements.

The sequence reservation is persisted before append; a crash can create a gap,
never an intentional sequence reuse. Queued records retain capture time, binding
and epoch. One durable in-flight range survives lost responses/reboot. Complete
ordered ACKs must match SHA256(device:epoch:sequence). Partial/malformed ACKs move
nothing. PENDING projection replay retains its original range until resolved.
Terminal fault records are written before the ACK cursor advances. A lower meter
counter is queued unchanged for backend quarantine and persistently halts capture;
it never creates a new epoch or resets cumulative usage automatically.

The journal is bounded to512KiB/4096 records, fault evidence128KiB. Full/missing
storage, checksum errors, torn records or association changes fail closed. Only
acknowledged prefixes may be compacted. SD replacements retain `.new`/`.bak`
files; an interrupted replacement blocks automatic startup for manual recovery.
Arduino `flush`/FAT rename is **not a verified physical power-loss guarantee**.
SD media, controller caches, barriers and repeated power-cut testing remain open.
Normal reboot recovery is host-model verified, not physical power-cut acceptance.

The local warmup policy discards the first two valid frames as WARMUP. Acquisition
has a250ms deadline; uploads have SDK connect/handshake/read timeouts, a32KiB ACK
limit and JSON nesting bound. Retry intervals5–320s are bounded; Retry-After is a
minimum.401/403/409 pause upload for operator review. Same-binding credential
rotation requires private reprovisioning/restart, preserving the SD queue.
No command channel, payment interface, Firebase SDK or actuator GPIO exists.

See [software validation](../docs/fyp-continuation/FIRMWARE_VALIDATION.md) for
executed tests, the unresolved compile gate and hardware acceptance checklist.

Before actual hardware use, confirm exact board/PSRAM variant, GPIO mapping,
module addresses, interfaces/levels, credentials/CA provisioning, persistent
storage behavior and supervised electrical safety. These are not inferred from
compilation or historical user-reported measurements. Physical outputs stay
inactive or simulated throughout software work.


Current follow-up:49 native tests passed after a reproduced ACK enum defect was
corrected, and the actual portable C++/TLS/emulator contract passed. Both default
and additional `esp32dev-linkcheck` profiles are built by the next CI. The latter
retains all adapters' link graph through an uncalled function; it never enables
hardware. Earlier exact-head CI compiled the default image only. The new source
and full-adapter link profile must obtain their own exact-head build result.
