# FYP v2.0 requirements and demonstration coverage

1 December 2026 (Asia/Kuala_Lumpur). Development evidence; not a release certificate.
This maps [the user authorization](AUTHORIZATION_2026-11-30.md) to existing code,
actual tests and explicit limits. Historical evidence is not relabelled as new-head
execution. `LOCAL` means synthetic/emulator software; `GATED` means not accepted.

| Requirement | Implementation / test | Evidence | Status and limitation |
| --- | --- | --- | --- |
| Phase0 / canonical integration | New `integration/fyp2-completion`, PR17 baseline; explicit PR11 reconciliation; preserved historical refs | [Checkpoint](CURRENT_STATE.md), source manifests | LOCAL; main/PR9–17 and original worktrees preserved |
| A / Wallet and Binding concurrency | Existing five-attempt adapter, bounded pre-read pacing only on reproduced mutation paths; original assertions | [Concurrency](CONCURRENCY_REVIEW.md), [extended failures](EXTENDED_CONCURRENCY_REVIEW.md) | Mitigated locally; historical Wallet/Binding risks OPEN; not closed by CI |
| B/D0 / authenticated telemetry | Separate Local verified-TLS ingress, immutable source/epoch, strict batch ACK, Python client | `test_device_telemetry_emulators.py`, portable browser harness; [M0/M1](M0_M1_LOCAL_VALIDATION.md) | Genuine TLS/Auth/Firestore/RTDB and UI; generated measurements only |
| C / ESP32 core/adapters | Portable C++ PZEM/RTC/queue/ACK plus Arduino SD/OLED/Wi-Fi/HTTPS; original-schema cross-language tests | [Firmware](FIRMWARE_VALIDATION.md), CI summaries |49 native cases and60 contracts; two actual target builds. No upload/hardware run |
| D / existing backend and Flutter | Production entrypoint, gateways, scopes, telemetry, accounts, reports retained | Full regression/SDK browser evidence | LOCAL; no substituted framework or duplicate application |
| E / credit/control | Existing Wallet remains isolated; Local fictional control model and existing pricing preview | [M4](M4_CONTROL_DEMONSTRATION.md), original Wallet/ledger suite | Synthetic credit, Stop/restore/expiry/offline tests; actual Stage5B blockedP01–P11 |
| F / forecasting | Scoped90-day preparation,42 consecutive-day minimum, learned ridge plus three baselines, chronological selection | [M5](M5_ADVISORY_ANALYSIS_AND_NOTIFICATIONS.md), `test_analysis_model.py`, controlled evaluation JSON | LOCAL synthetic development evidence; partial observed target, no real-world accuracy claim |
| F / anomalies and advice | Causal median/MAD with past-week guards; original four rules; actual point's two-week observed comparison/peak/review flags | `test_analysis_service.py`, actual Owner/Tenant browser | Statistical, not ML fault diagnosis; no appliance identification or guaranteed savings |
| F / notifications | Per-recipient durable intent, read state, bounded pull, leased mock delivery after commit | `test_notifications.py`, genuine emulator/browser | LOCAL; actual FCM, consent, fan-out/scheduler/indexes not validated |
| R / reports | Existing Today/7-Day/Monthly, scoped observations, source and partial coverage, rate-version preview | Existing report/pricing/Flutter tests, unchanged PR17 reporting sources | LOCAL; no unsupported whole-property totals or official TNB bill |
| R / PDF/Excel export | Reviewed as a missing/discrepant requirement; approved fields/retention/platform behavior not defined | Future decision sheet in consolidated report | GATED / NOT IMPLEMENTED; a text report or test artifact is not product export |
| G / regression/platform | Frozen Ruff/mypy/unit/emulator/widget/Web plus hosted Windows/APK and firmware | CI summaries and local JUnit | Actual checks distinguished from device execution; no Android device/Windows Flutter runtime claim |
| H / integrated candidate | Unified source manifest, wheel/image proof, runbook, Draft main review and human gates | Consolidated report / publication receipt | PARTIAL; Draft does not authorize merge, cloud, money or mains |

## H2 scenario-level evidence

| H2 scenario | Actual implementation/test/evidence | Classification / limit |
| --- | --- | --- |
|1 Owner registration | `fresh-final-owner` full genuine Web journey, original assertions | LOCAL genuine UI/SDK; disposable emulator account |
|2 Email verification | Both fresh-account journeys apply actual emulator OOB via real SDK | LOCAL; no real email delivery |
|3 Owner login | Genuine current browser and backend authorization | LOCAL |
|4 Property creation | Existing service + real API demo seeding and management emulator tests | LOCAL; synthetic property |
|5 Unit/room creation | Preserved management API/Flutter and demo seed | LOCAL |
|6 Monitoring-point creation | Real API fixtures, source/scoping tests | LOCAL |
|7 Logical provisioning | Trusted emulator operator and existing ManagementService | LOCAL; not physical commissioning |
|8 Device binding | Original assertions, bounded diagnostic matrix and full regression | LOCAL; historical concurrency risk OPEN |
|9 Tenant registration | `fresh-final-tenant`,22 original genuine browser steps | LOCAL |
|10 Invitation join | Genuine API fixture, management emulator authorization | LOCAL; no real rental data |
|11 Owner approval | Actual API approval and original concurrent assertions | LOCAL; no cloud acceptance |
|12 Authorized Tenant | Actual SDK/API/Flutter at desktop/mobile points | LOCAL |
|13 Device credential | Trusted Local issuer, private fixture token, immutable origin | LOCAL; no real hardware secret provisioned |
|14 Telemetry ingestion | Real verified TLS, five-event batch and replay; real emulators | SYNTHETIC measurements; not physical PZEM acceptance |
|15 Live display | Actual Owner/Tenant browser, NO_DATA/STALE/unknown distinctions | LOCAL; physical supply always unknown |
|16 Historical usage | Existing accepted/checkpoint aggregates and report tests | LOCAL; partial observations |
|17 Cost preview | Existing Custom Pricing/rate revision preview, pilot isolation | LOCAL non-posting; not an official bill |
|18 Simulated top-up | Actual Tenant UI, injected post-effect503 then same-key200 | SYNTHETIC; one fictional credit addition |
|19 Credit display | Real app shows fictional100→110 and separate fixed85 input | SYNTHETIC; separate from Wallet balances |
|20 Credit consumption | Existing model receives explicit operator10000→8500-sen input | FIXED SCENARIO ONLY; no usage/cost-to-debit algorithm or financial posting |
|21 Thirty-percent notice | Local operator template persisted and displayed in actual app | PRESENTATION ONLY; no denominator/cycle/crossing evaluated |
|22 Ten-percent notice | Same existing inbox/API contract and actual browser | PRESENTATION ONLY; automatic policy remains GATED |
|23 Zero-credit cutoff | Explicit fixture-evaluated zero scenario and unresolved-zero tests | UNIT/API simulated intent; no physical cutoff or assumed Auto Transfer |
|24 Owner Stop | Genuine confirmed UI/API, survives top-up | SIMULATED; no physical command |
|25 Safe restoration | Zero/safety blocked tests and genuine blocked-restore UI | SIMULATED; never bypasses safety/zero or proves electricity on |
|26 Usage forecast | Real learned model through current API and Flutter | SYNTHETIC/partial observed target, not total household demand |
|27 Forecast cost | Applicable Custom rate, Decimal and immutable rate ID tests | EXPERIMENTAL/non-posting; unavailable without defined inputs |
|28 Abnormal usage | Original four rules plus statistical review history | LOCAL; statistical flags are not real fault diagnoses |
|29 Saving insights | Actual per-point observed week comparison and source-limited peak | ADVISORY; no guaranteed saving or appliance claim |
|30 Notification history | Genuine persisted per-recipient read/mock state and refresh | LOCAL; real push pending |
|31 Daily/weekly/monthly | Preserved PR17 reports and full regression | LOCAL; partial coverage/unknown bins retained |
|32 Approved export | No sufficiently approved PDF/Excel contract identified | GATED / NOT IMPLEMENTED; proposal required |
|33 Disconnection | Real browser offline/reconnect and simulator offline scenarios | SOFTWARE network/actuator simulation; no hardware disconnect |
|34 Offline buffering | Python durable queue, native firmware journal/overflow/crash tests | SOFTWARE; real SD power-loss not proved |
|35 Replay/recovery | Genuine duplicate ACKs/projection tests and native state recovery | LOCAL; no duplicate financial effects; no cloud recovery SLA |
|36 Tenant revocation | Genuine tenancy-end/same-token404 across monitoring/demo/analysis/inbox | LOCAL; periodic browser checks, not instantaneous distributed revocation |
|37 Protected data removal | Actual cached readings/credit/inbox cleared after observed denial | LOCAL; previously downloaded exports cannot be recalled, hence export policy gate |
|38 Owner self-use | Owner point scope needs no Tenant; monitoring-only invariants | LOCAL service/API coverage; no physical installation |
|39 Rental Owner/Tenant | Real joined synthetic tenancy and both authenticated UIs | LOCAL; not real residents |
|40 Sign-out/recovery | Genuine logout/login, reopen/refresh, token refresh, password reset and deep link | LOCAL; forced refresh is not natural one-hour-expiry acceptance |

## Remaining acceptance boundaries

Hardware wiring/calibration/RTC/SD/OLED/Wi-Fi/runtime and qualified mains safety;
actual Android device and Windows Flutter runtime; real data consent and model
validation; financialP01–P11; actual FCM; approved export semantics; independent
human/security review; real Cloud IAM/public invocation/cost/abuse/UAT are not
proved by this matrix. These limits remain visible in the consolidated report.
