# Reproduce the isolated FYP demonstration

1 December 2026 (Asia/Kuala_Lumpur). Local synthetic demonstration only. Do not
point these commands at Staging/Production, upload firmware, or open emulator
ports publicly. Keep all generated account files and evidence out of Git.

## Prerequisites and source

Use the canonical `integration/fyp2-completion` branch and the exact review head
recorded by the Draft PR/publication receipt. Preserve any existing dirty checkout;
clone separately rather than reset it. Repository remains private.

Required: Python3.12.14, the existing frozen uv project; Node pinned by
`.node-version`; genuine Firebase CLI15.34.1 from `package-lock.json`; Java21;
official Firestore1.22.0 and RTDB4.11.2 cached emulator jars; Flutter3.47.8 and the
unchanged pub lock. Browser acceptance additionally uses a genuine Chromium and an
existing Playwright-enabled Python interpreter. Interactive serving does not
require Playwright. See root setup documentation; no lockfile upgrades are needed.

From the repository root, on a normal authorized network:

```sh
uv sync --project backend --frozen
npm ci --ignore-scripts --no-audit --no-fund
```

The managed environment already has the pinned CLI at
`/workspace/EaZy/node_modules/.bin/firebase` (read-only reuse). A fresh standalone
checkout can use its own `node_modules/.bin/firebase` after the frozen install.
Use the Flutter executable that actually reports3.47.8. Do not replace the real
Web SDK with a fixture or disable certificate verification to bypass a CDN error.

## Build the genuine app, then choose a run

Run in `apps/flutter`:

```sh
flutter pub get --enforce-lockfile
flutter analyze
flutter test
flutter build web --release --no-pub --target=lib/main.dart --no-web-resources-cdn --dart-define=EAZY_ANALYSIS_ENABLED=true --dart-define=EAZY_CONTROL_DEMO_ENABLED=true --dart-define=EAZY_API_BASE_URL=http://localhost:18000/api/v1 --output=build/fyp2-analysis
```

This is the production UI's normal entrypoint with explicit Local opt-ins, not
the separate Static Preview. Defaults remain disabled; Staging rejects these
features. Existing Firebase WASM/font warnings are retained; this is a JavaScript
release build, not WASM acceptance.

For a managed Linux interactive demonstration, from root (substitute your actual
checkout/interpreter/CLI locations; use a new private temporary directory each run):

```sh
backend/.venv/bin/python scripts/emulator_session.py --state /tmp/eazy-demo-session-unique --firebase-cli /workspace/EaZy/node_modules/.bin/firebase -- backend/.venv/bin/python backend/tools/telemetry_browser_services.py --analysis --control-demo --prepaid-presentation --serve --evidence-dir /tmp/eazy-demo-evidence-unique --browser-python /workspace/EaZy-fyp2/backend/.venv/bin/python
```

The wrapper owns loopback Auth9099, Firestore18081, RTDB9000, hub14400,
logging14500 and websocket19150. It rejects occupied/reserved ports, ambient
`.env`, real-project configuration and prior evidence directories; it never kills
an unrelated listener. It loads and verifies the unchanged deny-all RTDB rules.
The child starts API18000, independent worker18002, verified-TLS synthetic
ingress18443 and Web8145. A one-run caller secret is generated privately and shared
only between owned services; do not print it or reuse real credentials.

Wait for `READY`/`serve-ready.json`. The URL is loopback on that computer, not a
public preview or access control mechanism. No browser is opened automatically.
Use an authorized local browser/SSH connection; request a managed preview before
changing access. There is no live public or permanent Cloud URL in this gate.
Ctrl-C stops only owned services/emulators. `--serve-seconds 3` is the bounded
startup/shutdown smoke mode. Do not reuse an old evidence directory as a reset.

Synthetic verified Owner/Tenant login details are in the run's private
`demo/private-synthetic-logins.json`; open it locally, never copy it into chat,
Git, screenshots or the FYP report. They are disposable emulator identities.
Fresh registration/verification/password flows use actual emulator OOB codes;
no real email or SMS is delivered. Actual Terms/Privacy approval is still required
before any live registration.

## Demonstration script

1. Explain LOCAL/SIMULATION, partial coverage and UNKNOWN physical supply. Sign in
   as Owner, inspect the property/points and the Owner-only point. Tenant sees
   only granted points in the joined synthetic tenancy.
2. Open Monitoring on `Room B synthetic pilot`: verified-TLS generated readings,
   explicit NO_DATA/status/freshness and unknown supply. Existing simulator and
   pilot pricing sources remain separate. Reports preserve partial/unknown bins.
3. Open Supply status on `Shared fictional prepaid`: the presentation fixture
   supplies10000→8500 sen as fixed operator inputs. It is not an implemented
   usage-to-cost debit. Start/reset a labelled scenario for the separate Stop,
   top-up, blocked restore, expiry/offline/delivery-versus-observation workflow.
4. Open Notifications on that point. The30/10 examples say they are presentation
   templates; no reference denominator, cycle or threshold is evaluated. Read and
   mock-deliver a message. Nothing is sent through FCM or posted to a wallet.
5. Open Energy insights on `Controlled history demonstration`:70 generated
   aggregate days, actual model/baselines and chronological metrics. Inspect the
   source-limited observed-week comparison. These are not70 acquisition days or
   physical household predictions. The sparse pilot point has no invented forecast.
6. Open `Statistical anomaly demonstration`, Save Evaluation, then refresh its
   notification history. Show per-recipient unread state and explicitly mock-only
   delivery. A statistical flag is not a dangerous-condition or appliance diagnosis.
7. End the synthetic tenancy through existing Owner management. Observe denied
   reads and protected UI data cleared on the next authorization check. A valid
   account can remain signed in while its old point access is denied.
8. Show profile/password/session behavior; sign out. Human account deletion in a
   real Firebase project is outside this runbook.

## Automated acceptance and individual checks

Replace `--serve` with an existing browser-enabled Python path and the appropriate
mode; each invocation starts/stops its own services and records real screenshots:

- `--analysis --control-demo`: genuine learned-model, grounded advice, sparse
  history, saved evaluation, private inbox, refresh and revocation journeys.
- `--analysis --control-demo --prepaid-presentation`: fixed-input/30–10 presentation
  plus all original fresh Owner/Tenant account assertions (including reopen,
  verification, password/profile conflicts, reset, token refresh and deep link).
- `--control-demo` alone uses the separately built `build/fyp2-prepaid` normal app
  for M4 control/503 same-key retry/safety/expiry acceptance.
- No mode uses a synthetic Firebase SDK or real cloud accounts.

Run full genuine data tests with the wrapper, never marker-only collection:

```sh
backend/.venv/bin/python scripts/emulator_session.py --state /tmp/eazy-tests-session-unique --firebase-cli /workspace/EaZy/node_modules/.bin/firebase -- backend/.venv/bin/python -m pytest -c backend/pyproject.toml backend/tests -m emulator --run-emulator --junitxml=/tmp/eazy-data-results.xml
backend/.venv/bin/python backend/tools/analysis_evaluation.py --output /tmp/eazy-synthetic-evaluation-unique.json
backend/.venv/bin/python firmware/tools/run_host_tests.py --sanitize
```

Firmware compilation/configuration and unverified board assumptions are described
in [the firmware guide](../../firmware/README.md). `pio run` builds; never add an
upload target or enable hardware outputs. Actual Android debug builds and Windows
backend checks run in exact-head CI; device/desktop execution needs real resources.

The Docker offline target requires externally verified locked wheels plus a fresh
source-matching application wheel. Do not reuse a stale application wheel. See
the consolidated image evidence for exact hashes, commands, non-root/runtime
restrictions and the explicit synthetic Firebase doubles used in container tests.

## Troubleshooting and reset

An occupied port, missing official jar, CDN denial, failed TLS or missing native
SDK is a blocker to report, not permission to kill unrelated services, substitute
SDKs, weaken rules or bypass trust. Use a fresh private temporary run directory.
Stop the owned wrapper to discard synthetic emulator state; do not run a deletion
script against any real project. Save failure screenshots, JUnit, raw/sanitized
pre-cleanup state and all outcomes before cleanup. Never rerun until green while
discarding the first failure.
