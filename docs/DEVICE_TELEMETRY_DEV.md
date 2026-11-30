# Integrated v4-A device telemetry development

## Run the emulator pilot

Use the existing Firebase Suite with a `demo-*` project and loopback Auth, Firestore and RTDB. The regular loopback user API serves the Owner/Tenant monitoring reads. Set `EAZY_DEVICE_TELEMETRY_ENABLED=true` in the local environment to enable credential issuance and the dedicated device listener.

1. Register a local logical test device with [seed_devices.py](../backend/scripts/seed_devices.py) and assign it to the intended test monitoring point as its Owner. Use a fresh binding. Stage 3 uses the binding ID as the energy epoch. A meter reset or replacement requires a new binding. Issuance marks the binding as `PZEM_PILOT` and reserves it for device ingestion.
2. From a private interactive terminal, issue or rotate the credential using the device, binding and epoch IDs shown in the local management API. The command displays the bearer token once. Keep it out of transcripts, command arguments, source files and logs. The emulator stores only its SHA-256 verifier.
3. Use a server certificate signed by the pilot CA with a SAN for the IP address or DNS name the test client will use. Keep the server key private. The client should trust the pilot CA and verify the SAN and certificate validity. Start the dedicated listener with the explicit interface, peer address and certificate paths. For a LAN test, use an isolated network and firewall the listener to the named peers. Keep the user API and emulator ports on loopback.

```text
uv run --project backend python backend/scripts/device_credentials.py --owner-uid OWNER_UID --device-id DEVICE_ID issue --binding-id BINDING_ID --energy-epoch ENERGY_EPOCH

uv run --project backend python -m eazy.device_listener --bind 127.0.0.1 --port 8443 --peer 127.0.0.1 --cert secrets/pilot-cert.pem --key secrets/pilot-key.pem

uv run --project backend python backend/scripts/device_credentials.py --owner-uid OWNER_UID --device-id DEVICE_ID revoke
```

The device listener supports direct TLS 1.2+ on an explicit loopback or RFC1918 IPv4 interface, with one or more exact `--peer` addresses. Forwarded headers are rejected. The device route is available only on this listener. The local credential command checks the current emulator Owner role and device ownership. Rotation invalidates the previous bearer immediately and retains stream receipts. Revocation also works after unbinding.

## Upload contract

Send uncompressed JSON to `POST /api/v1/device/telemetry` with the issued credential in `Authorization: Bearer …`. Each batch contains 1–60 events and occupies at most 64 KiB. The limit is 24 authorized batches per device per minute. IDs and timestamp below are examples.

```json
{
  "schema_version": 1,
  "binding_id": "33333333333333333333333333333333",
  "energy_epoch": "33333333333333333333333333333333",
  "events": [
    {
      "sequence": 41,
      "measured_at": "2026-11-11T20:00:00+08:00",
      "clock_status": "RTC_OK",
      "uptime_ms": 210000,
      "sensor_status": "VALID",
      "measurements": {
        "voltage_v": "247.0",
        "current_a": "0.077",
        "power_w": "12.4",
        "cumulative_kwh": "0.123",
        "frequency_hz": "50.0",
        "power_factor": "0.65"
      }
    },
    {
      "sequence": 42,
      "measured_at": "2026-11-11T20:00:05+08:00",
      "clock_status": "RTC_OK",
      "uptime_ms": 215000,
      "sensor_status": "NO_DATA",
      "measurements": null
    }
  ]
}
```

- `RTC_OK` uses a capture timestamp with RFC3339 seconds and MYT offset `+08:00`. The server stores UTC. Map v3 `UNSET_OR_ERROR` to `RTC_UNTRUSTED` with `measured_at: null`. The server stores diagnostics for these records. Only trusted-time `VALID` records can update energy.
- `VALID` requires six decimal strings. v3 bounds apply to voltage, current, power, frequency and power factor. Stage 3 additionally checks the voltage/current/power relationship and the cumulative counter. `WARMUP`, `INVALID` and `NO_DATA` require `measurements: null`. A later valid reading can carry the Stage 3 `GAP` flag when a status occupied an intervening sequence. A missing sample contributes no synthetic zero.
- Keep a persistent sequence within the binding and epoch across client restarts. Send oldest first with one in-flight batch per device. Use the original capture time, sequence, binding and epoch for replay. The server verifies credential and binding inside each event transaction, including when returning a saved receipt.
- HTTP 200 returns ordered `acks`. Advance the normal replay cursor on `ACCEPTED`, `STATUS_RECORDED`, `CLOCK_UNTRUSTED` or `DUPLICATE`. A duplicate includes the original successful outcome. A repeat of a rejected event returns the original rejection; changing a payload at the same sequence yields `CONFLICTING_REPLAY`. Keep terminal rejected/quarantined evidence in the client queue's fault record before skipping it. `422` rejects the whole request before any event commit.
- Timeout, `429` or `5xx` can be retried with the same batch and backoff. Follow `Retry-After` when present. Earlier events may already have committed. On `401` or `409`, pause and verify credential/binding, keeping the original association of queued records. New trusted events before the binding, older than 90 days, in the future or out of capture order are rejected. A counter decrease quarantines the epoch.
- RTDB projection runs after Firestore commits. `PENDING` permits normal ACK processing and can be retried with an accepted event replay or the existing simulator `--recover` operator command. Status-only batches return `UNKNOWN` for batch projection. Use the backend monitoring endpoints to inspect pilot data. The monitoring `live` endpoint exposes `latest_event` and the last valid `latest` separately. The `usage` endpoint defaults to the active binding source and accepts `source=PZEM_PILOT` for scoped historical reads. PZEM data is marked `billing_eligible: false`. Stage 5A continues to read its simulator aggregate and quarantine collections.

## Validate

Run `uv run --project backend pytest -c backend/pyproject.toml backend/tests -m "not emulator"` and `npm run test:emulators`. The device integration test generates equivalent 5-second v3 CSV samples and exercises direct verified TLS over loopback, real Auth/Firestore/RTDB, interrupted upload, replay and financial isolation. Physical LAN and actual SD capture remain v4-B validation.

## 30 November canonical reconciliation

This document's v4-A protocol is integrated into the new canonical development
candidate. The normal Firebase user API remains separate from the device-only
listener; Staging/Production still reject ingress. For synthetic testing, append
`--synthetic` when initially issuing the fresh binding credential and on rotations
of that same synthetic binding. Its evidence origin cannot change during rotation;
use a genuinely fresh binding/epoch for a different source. Device payloads cannot
claim origin or billing eligibility.

The finite [synthetic HTTPS client](../simulator/device_client.py) reuses the actual
backend schemas. Run only inside the explicit Local demo profile with pilot
opt-in, a trusted private CA certificate, and an operator-issued synthetic binding.
It reads the device credential from a hidden interactive prompt, never arguments.
Keep queue files in the OS temporary directory. A new queue requires the original
binding/epoch; a resumed queue retains original timestamps/sequences and ACKs.

```text
uv run --project backend python -m simulator.device_client --endpoint https://127.0.0.1:18443 --ca /tmp/pilot-test-cert.pem --queue /tmp/eazy-synthetic-queue.json --binding-id BINDING_ID --energy-epoch ENERGY_EPOCH
```

On transport failure/503, the cursor stays unchanged. Retry only the same queue;
observe Retry-After for429 and pause on401/409. Terminal rejected/quarantined ACKs
remain in the fault record. `--replay` deliberately resends the original batch,
including already acknowledged events, to verify receipt idempotency or recover
projection. Exact ordered sequence/reading-ID/binding/epoch ACK checks precede
cursor advancement. No firmware, SD power-loss or physical measurement claim.

The reused Flutter monitoring, reports and alert pages show synthetic/unverified
origin and latest sensor/clock status. Last accepted values after NO_DATA or when
stale are explicitly historical; a counter baseline alone is not zero consumption.
Pilot usage and simulator cost evidence are labelled separately. See the
[Local validation report](fyp-continuation/M0_M1_LOCAL_VALIDATION.md).
