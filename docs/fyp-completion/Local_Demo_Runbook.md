# EaZy FYP II — emulator-only demonstration

APPROVED REQUIREMENTS: local non-AI software completion, 26 November 2026 (MYT).
No cloud operations, publication, real users, financial obligations or physical control.
Use an isolated checkout based on PR16 plus the accompanying local review patch.

## Requirements

Python 3.12, Node 22–24, Java compatible with the existing Firebase CLI, Flutter
3.47.8 / Dart 3.13.7, locked backend/npm/pub dependencies. Install using the existing
repository setup instructions; do not upgrade locks. Firebase SDK CDN access is needed
for genuine Web Auth. Use the normal trusted HTTPS environment; no TLS bypass.

Every service targets `demo-eazy-local` on loopback. Refuse Production, Staging,
credential files or financial/device flags. The API and independent worker launcher
is the existing `eazy.accounts.local`; it generates a private ephemeral caller token.
Never publish its worker port, emulator ports, login files or an Auth export.

## Start emulators

Ordinary local machines may use the existing Firebase configuration. On managed
Codex Cloud, 8081 is reserved: copy `firebase/firebase.json` into a temporary directory,
set Firestore to `18081`, websocket to `19150`, hub to `14400`, logging to `14500`,
and make rules/index paths absolute to this candidate. Keep actual rules/index bytes
unchanged. Do not stop system services to claim a port.

```bash
npm ci --ignore-scripts
npx firebase emulators:start --project demo-eazy-local --config /tmp/EAZY_DEMO/firebase-validation.json --only auth,firestore,database
```

If Firebase CLI cannot start RTDB, report the error. This validation used the existing
canonical cached RTDB jar, verified by SHA-256, directly with Java; loaded the exact
committed RTDB rules via the loopback operator endpoint and read them back. It did
not weaken rules, change certificates, download an alternate emulator or permit cloud
fallback. Exact executed commands and metadata are in the evidence manifest.

## API and private onboarding worker

In a second terminal, from the candidate root (use your locked environment's Python):

```bash
export PYTHONPATH="$PWD/backend/src:$PWD"
export EAZY_ENV=test
export FIREBASE_PROJECT_ID=demo-eazy-local
export FIREBASE_AUTH_EMULATOR_HOST=127.0.0.1:9099
export FIRESTORE_EMULATOR_HOST=127.0.0.1:18081
export FIREBASE_DATABASE_EMULATOR_HOST=127.0.0.1:9000
export EAZY_FINANCIAL_SIMULATION=false
export EAZY_DEVICE_TELEMETRY_ENABLED=false
export EAZY_WEB_ORIGINS=http://127.0.0.1:8145,http://localhost:8145
python -m eazy.accounts.local
```

API: `127.0.0.1:8100`; private worker: `127.0.0.1:8102`. Registration cutover is
set by the launcher before synthetic users are created. No ordinary API claims writer
or cloud IAM grant is added. Keep these environment variables for operator scripts.

## Reproducible Owner/Tenant workflow

Choose a new empty directory under `/tmp` for every run. Never reuse a private login
filename or capture tokens/passwords in public logs.

```bash
python scripts/fyp_local_demo.py --evidence-dir /tmp/EAZY_DEMO/demo
```

This takes approximately one minute. It performs genuine emulator email/password signup,
confirms immutable intent while unverified, sends/applies emulator verification actions,
uses the independent worker and signs in again. It creates a property, Room A, a shared
monitoring point and an Owner-private point. A Tenant's pending request grants no scope;
Owner approval explicitly grants only Room A and the intended point. A third synthetic
identity and the hidden point are denied.

The operator provisions one existing-style `LOCAL_TEST_ONLY` device and assigns it through
the existing API. It runs the **existing** simulator for seven increasing observations,
ten seconds apart, with the explicit new `--evaluate-alerts` option. The default simulator
behavior is unchanged. No public device-ingress route or second simulator is introduced.

Expected measured partial consumption: `0.027000000 kWh`. Synthetic custom fixed price:
`RM0.50/kWh`. Unrounded preview: `RM0.0135`; HALF_UP rounded subtotal: **1 sen**.
This is an observed subtotal, not a complete bill or obligation. The demo explicitly
establishes a synthetic historical pricing policy using the existing service and a
recorded past clock so the current month has an effective revision. **The normal pricing
API remains future-month-only.** No backdating exception or rate-selection rewrite exists.

Expected detections: HIGH_POWER, POWER_INCREASE, SUSTAINED_HIGH. Cooldown may permit
more than one event over the minute; repeat evaluation of the same observation creates
none. Finance collections before/after must match exactly. `demo-results.json` is safe
review evidence; `private-synthetic-logins.json` is mode600, local only, excluded from
review archives and Git. It is not a real account provisioning mechanism.

## Flutter Web

From `apps/flutter`, bootstrap with the existing script/locked SDK. On a cloud executor
with reserved default ports, build and serve the actual application entrypoint:

```bash
flutter build web --no-pub --no-web-resources-cdn --dart-define=EAZY_ENV=development --dart-define=EAZY_API_BASE_URL=http://127.0.0.1:8100/api/v1 --output=/tmp/EAZY_DEMO/web-main
python -m http.server 8145 --bind 127.0.0.1 --directory /tmp/EAZY_DEMO/web-main
```

Sign in using only the synthetic logins in the private local file. Owner/Tenant see their
actual scoped dashboard. Reports → select FYP synthetic home → Room A virtual meter:
Today, 7 days and Month show only accepted aggregates. Missing bins stay unknown. Cost is
explicitly a separate monthly preview; rate and aggregate revisions remain visible.

Alert rules / Notifications → select that point: Owner configures four deterministic
rules, Tenant has no configuration controls. History contains event time, point identity,
threshold, rule version and historical DETECTED status. Connectivity events are not electrical
faults. Evaluation is explicit in the UI or opt-in simulator; **no background delivery/SLA**.
Sustained evidence is bounded to128 current-binding samples; gaps/quarantine never establish
continuity. History pages use stable IDs and sort loaded events by time, not a claimed
complete newest-first feed. No FCM, AI, relay command or Wallet deduction is invoked.

## Additional original-simulator scenarios

After the first demo, in the same explicitly local environment:

```bash
export EAZY_WEB_EVIDENCE_DIR=/tmp/EAZY_DEMO
python scripts/fyp_simulator_validation.py
```

This creates a separate quality-test point, preserving the shared demo point. It runs normal,
reduced, zero, network-retry, stops, out-of-order, invalid and counter-reset. Increasing was
already exercised in the main demo. Network-retry commits durable evidence before a synthetic
RTDB failure, then retries/reconciles without duplicate usage. Zero is an accepted power
observation; supply stays UNKNOWN. Counter reset quarantines the epoch and never resets
billable energy or implies a physical supply state. Quarantine requires future independently
reviewed reconciliation; do not silently clear it.

Stop reporting and wait longer than120 seconds for actual STALE presentation. Missing intervals
are not zero and Offline is not Off. Historical Device Binding concurrency stays OPEN.

## Validation and cleanup

Run backend Ruff/format/mypy/non-emulator tests, then the genuine emulator suite with
`--run-emulator`, and Flutter analysis/tests/Web build. One existing Wallet test hardcodes a
Firestore denial URL at8081; in this managed environment the original fails at that URL after
its financial assertions pass. The evidence packet includes a temporary one-URL18081 copy,
all original assertions unchanged, that executes the entire scenario. Do not edit repository
tests to disguise the environment conflict or claim an untouched full-suite pass.

For scripted genuine browser checks, use an ordinary sandboxed Chrome/CDP on9223, the actual
built Web output and genuine Firebase Web SDK. Existing account scripts plus
`scripts/fyp_web_acceptance.py` consume `EAZY_WEB_EVIDENCE_DIR`; no synthetic Web fixture substitutes
for SDK execution. Store screenshots/JSON under that temporary directory. Check exact source
hashes before claiming results. The additional isolation check intentionally ends the demo
tenancy; run a fresh demo directory to recreate an active shared scope.

Keep sanitized pre-cleanup state, then stop only owned processes. These disposable emulator
identities are not real Firebase users. No automatic deletion of real Staging users is permitted.
Android/Windows acceptance and cloud UAT require independent genuine environments and approval.
