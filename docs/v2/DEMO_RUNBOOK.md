# EaZy V2 local FYP demonstration

**V2.0 update (23 December 2026):** the walkthrough below uses the current
approved behavior. See the [current implementation status](CURRENT_STATUS.md)
and [billing continuation](BILLING_WALLET_CONTINUATION.md). For the dedicated
real Firebase Staging and public Web profile, use the
[Spark presentation runbook](SPARK_PRESENTATION_RUNBOOK.md).

This Local walkthrough uses synthetic identities, data, funds and supply
simulation. See the [Master Specification](MASTER_SPECIFICATION.md) and original
[implementation authorization](IMPLEMENTATION_AUTHORIZATION.md).

Use a checkout of the current V2 release or main, and leave historical worktrees intact.
The normal application remains `apps/flutter/lib/main.dart`; this is not the
standalone Static Preview and does not substitute a Firebase SDK fixture.

## Prepare the owned Local session

Required: frozen backend environment, Flutter3.47.8, Node24, Firebase CLI15.34.1,
Java21 and the official cached RTDB4.11.2 emulator. Normal verified HTTPS to
`www.gstatic.com` is needed by the genuine Firebase Web SDK. Preserve TLS, proxies,
trust stores and deny-all Firebase rules. Never load cloud credentials or `.env`.

Select the pinned Flutter SDK and, if needed, your environment's installed cache.
The following are the original Linux rehearsal paths; substitute your own paths:

```sh
export PATH="/tmp/eazy-flutter-3478-toolchain/flutter/bin:$PATH"
export PUB_CACHE=/tmp/eazy-flutter-3478-toolchain/pub-cache
```

From the repository root:

```sh
uv sync --project backend --frozen
cd apps/flutter
flutter pub get --enforce-lockfile
flutter build web --release --no-pub --target=lib/main.dart --no-web-resources-cdn --dart-define=EAZY_ANALYSIS_ENABLED=true --dart-define=EAZY_CONTROL_DEMO_ENABLED=true --dart-define=EAZY_API_BASE_URL=http://localhost:18000/api/v1 --output=build/v2-local
cd ../..
backend/.venv/bin/python scripts/emulator_session.py --state /tmp/eazy-v2-demo-session --firebase-cli /workspace/EaZy/node_modules/.bin/firebase -- backend/.venv/bin/python backend/tools/v2_browser_services.py --evidence-dir /tmp/eazy-v2-demo-private --serve
```

Use fresh temporary directories. The session refuses conflicting listeners and
real projects, and binds only loopback. Ports: Auth9099, Firestore18081, RTDB9000,
Web8145, API18000, onboarding18002. This cloud host reserves8081; do not reuse it
or terminate somebody else's process. RTDB deny-all rules are installed and read
back through the local administrative interface before any child starts.

Open `http://127.0.0.1:8145` **on the same machine**. This is not a public link.
Do not publish emulator ports. A cloud preview must use the environment's approved
preview mechanism; it has not been exposed by these commands. Ctrl-C stops owned
services. `--serve-seconds 120` permits a bounded startup smoke instead.

The harness creates one disposable synthetic verifier through the same immutable
registration-intent, email verification and independent onboarding worker flow.
It does not write role claims from the ordinary API. Its private emulator ID token
stays in the private temporary directory; never copy it into Flutter or a commit.
The financial worker authenticates that independent identity, checks its current
role and whitelist, drains confirmed payments approximately every two seconds,
and evaluates Property billing/simulated supply/rules approximately every minute.
A stopped worker or an expired token leaves payment pending; it is not success.
Restart a fresh session rather than introducing a verification bypass.

## Owner and Tenant walkthrough

1. Register a fresh synthetic Owner with an `@eazy.test` address. Choose OWNER,
   acknowledge the draft terms, refresh once, and verify that the initial role
   remains fixed. Complete the local Auth emulator's verification-mail action,
   then confirm account setup. No real mail or real Firebase account is used.
2. Owner Home lists all active Properties and Add Property. Add a Property by name, optional address,
   usage and billing mode. Self-use is always Monitoring Only. Rental may be
   Monitoring Only or Prepaid. Creation atomically provisions one internal point;
   ordinary users do not create Rooms, Units or Points.
3. Open Property Settings → Pricing. Choose Custom RM/kWh or the applicable TNB
   Domestic General rate. The first eligible rate can activate in the current
   Malaysian month from the first eligible reading; later changes start at a
   future month boundary. Historical unassigned electricity is excluded.
4. Connect only a securely provisioned synthetic Local meter belonging to this
   Owner. An entered ID does not prove ownership. A Property without a meter shows
   Unknown, not zero. Meter assignment is not connectivity or supply confirmation.
5. The test-only `backend/tools/v2_browser_fixture.py` uses the existing operator
   Virtual Meter ingestion boundary, actual Firestore transactions and RTDB
   projection to produce explicitly simulated600W and0.02kWh. It never injects a
   browser response, accelerates actual measurements or accesses physical hardware.
6. For Rental, create a private Join Code in Property Detail → Join Code. Register a fresh Tenant,
   verify email and finish secure TENANT onboarding. Enter the code, observe
   Waiting for Approval, then approve from the Owner's Property. No scope picker
   is involved. A Tenant can have multiple active Properties across Owners;
   each Property permits only one active tenancy for that Tenant. Multiple Tenants
   may share the same Rental. Removing a tenancy revokes only that Property access.
7. For Prepaid, Owner opens Home Wallet → Top Up → Confirm Demo Payment. The
   ordinary confirmation only records intent. The independent authenticated worker
   posts exactly once through the existing verifier/ledger boundary. Pending,
   rejected and failed operations must not be described as credited.
8. Tenant Wallet → Personal Wallet remains available without a tenancy. Top Up
   uses the same verified Demo flow. Transfer is manual, atomic and restricted to
   a currently authorized named Prepaid Home Wallet. The success page displays
   the posted receipt, including its PDF download action.
   No automatic Personal Wallet debit or Auto Transfer exists.
9. Electricity Usage presents Today/Week/Month, recorded usage, fresh power,
   available estimates, history and Advanced Details. Missing intervals remain
   Unknown. AI Insights reuses the existing model and statistical rules; sparse
   history must say that more history is needed, never fabricate a forecast or
   a normal state. Learned forecasts retain the42-day minimum.
10. Open the header bell for the one authorized in-app Notification Centre.
    Read-state, durable intent, deduplication and current access apply. Delivery
    is mock-only, not FCM. Tenant private contributions and other Tenant identities
    must not appear in shared history or notifications.
11. Home Wallet shows recorded assessments and Outstanding. Bills expose the
    applied rate, amounts paid and authorized payment/refund evidence. Confirmed
    funding only increases available credit. Select closed outstanding monthly
    bills and confirm the displayed total. Tenant pays from their Personal
    Wallet, Owner pays from the Property Home Wallet; all selected bills settle
    atomically when sufficient funds and current access are verified.
12. Simulated supply uses that same Home Wallet balance. Owner Stop persists
    after funding. Safety/overdue/zero-credit restrictions dominate. Restore needs
    positive credit, safe fresh evidence and no other restriction; noRM10 minimum
    is introduced. Requested command, pending/expired state and last simulated
    acknowledgement remain distinct. Physical supply is always Unknown.
13. Archive Property after ending active tenancies, disconnecting its meter,
    resolving Outstanding and pending operations. Remaining Home Wallet credit
    is preserved with read-only billing/transaction history in Archived Properties;
    the Owner handles refunds independently. The backend rechecks dependencies
    atomically and excludes the archive from active posting and charging.

## Current-month billing and rollover

The first effective price captures an immutable eligible-reading baseline.
Subsequent verified and allocated electricity is billable. Month rollover and
manual outstanding settlement are covered by the regression suite, including
concurrent payments and replay. A separate synthetic clock may exercise month
boundaries without modifying real timestamps or historical meter data.

## Repeat validation

```sh
backend/.venv/bin/ruff format --check backend simulator scripts/check_repository.py
backend/.venv/bin/ruff check backend simulator scripts/check_repository.py
backend/.venv/bin/mypy --config-file backend/pyproject.toml backend/src simulator
backend/.venv/bin/python -m pytest -c backend/pyproject.toml backend/tests -m 'not emulator'
backend/.venv/bin/python scripts/check_repository.py
backend/.venv/bin/python firmware/tools/run_host_tests.py --sanitize
```

For genuine Firebase tests, choose fresh evidence and session directories. Do not
replace the expected concurrent approval `[200,200]` assertion or rerun a sample
until it looks green. The V2 suite predetermines ten financial trials and five
cross-Property membership races, recording actual state before fixture cleanup.
Following the 22 December multi-Property approval, both independent approvals
must succeed, the same Property cannot acquire a duplicate active tenancy, and
ending one membership must preserve access to the other.

```sh
V2_EMULATOR_EVIDENCE_DIR=/tmp/eazy-v2-repeat-trials backend/.venv/bin/python scripts/emulator_session.py --state /tmp/eazy-v2-repeat-emulators --firebase-cli /workspace/EaZy/node_modules/.bin/firebase -- backend/.venv/bin/python -m pytest -c backend/pyproject.toml backend/tests -m emulator --run-emulator -q
```

For actual Web acceptance, substitute an installed Playwright-capable Python path:

```sh
backend/.venv/bin/python scripts/emulator_session.py --state /tmp/eazy-v2-repeat-web-session --firebase-cli /workspace/EaZy/node_modules/.bin/firebase -- backend/.venv/bin/python backend/tools/v2_browser_services.py --evidence-dir /tmp/eazy-v2-repeat-web-private --browser-python /path/to/browser-python
cd apps/flutter
flutter analyze
flutter test
```

All failure logs and pre-cleanup evidence must be retained. Private identity files,
tokens, mail action codes, browser profiles, build outputs and evidence archives
must never be staged or published.

## Remaining platform and hardware acceptance

Windows and native Android checks were performed subsequently; see the
[current status](CURRENT_STATUS.md) and the existing
[Windows/Android validation instructions](../software-stabilization/WINDOWS_ANDROID_VALIDATION.md)
and [native acceptance checklist](../uiux-consistency/NATIVE_ANDROID_VALIDATION.md).
Use the checklists to complete further platform acceptance on the exact release.
Keep Local and Spark test configuration separate and preserve signing.

Before any physical operation, independently verify ESP32/PZEM board and wiring,
OLED/RTC/SD behavior, real authenticated telemetry and binding provenance, clock,
calibration, buffering/replay and actual load. PZEM is not an actuator. A suitable
safe actuator/interlock/feedback design and separate user authorization are needed
for any upload, relay operation or electrical switching. `kHardwareConfirmed`
stays false; no relay GPIO is invented. Synthetic control cannot establish actual
supply state. Historical Device Binding concurrency remains OPEN.
