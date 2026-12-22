# EaZy V2 local FYP demonstration

**21 December 2026 update:** follow the approved amendments in the
[Master Specification](MASTER_SPECIFICATION.md#approved-billing-and-ui-amendments--21-december-2026)
for first-month pricing, verified TNB rates, manual outstanding-payment selection
and removal of V2 adjustments. The earlier walkthrough below documents its
original December 13 scope. The [billing continuation](BILLING_WALLET_CONTINUATION.md)
describes the updated behavior and tariff evidence.

13/12/2026, Malaysia. Local synthetic demonstration only. Follow the
[Master Specification](MASTER_SPECIFICATION.md) and
[implementation authorization](IMPLEMENTATION_AUTHORIZATION.md). No cloud,
real payment, real user, firmware upload or electrical switching is authorized.

Use `/workspace/EaZy-v2`, branch `feat/eazy-v2-implementation`, based on
`ef62585bfbb4d84764c513372b72e8bbcdf121ad`. Leave all historical worktrees intact.
The normal application remains `apps/flutter/lib/main.dart`; this is not the
standalone Static Preview and does not substitute a Firebase SDK fixture.

## Prepare the owned Local session

Required: frozen backend environment, Flutter3.47.8, Node24, Firebase CLI15.34.1,
Java21 and the official cached RTDB4.11.2 emulator. Normal verified HTTPS to
`www.gstatic.com` is needed by the genuine Firebase Web SDK. Preserve TLS, proxies,
trust stores and deny-all Firebase rules. Never load cloud credentials or `.env`.

On this cloud machine, select the already installed pinned Flutter SDK first:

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
2. Owner Home summarizes all Properties. Add a Property by name, optional address,
   usage and billing mode. Self-use is always Monitoring Only. Rental may be
   Monitoring Only or Prepaid. Creation atomically provisions one internal point;
   ordinary users do not create Rooms, Units or Points.
3. Open Property Settings → Pricing. Schedule a Custom RM/kWh rate for a future
   Malaysian calendar-month start. Do not backdate it. TNB numerical calculation
   stays unavailable until official component and applicability evidence is reviewed.
4. Connect only a securely provisioned synthetic Local meter belonging to this
   Owner. An entered ID does not prove ownership. A Property without a meter shows
   Unknown, not zero. Meter assignment is not connectivity or supply confirmation.
5. The test-only `backend/tools/v2_browser_fixture.py` uses the existing operator
   Virtual Meter ingestion boundary, actual Firestore transactions and RTDB
   projection to produce explicitly simulated600W and0.02kWh. It never injects a
   browser response, accelerates actual measurements or accesses physical hardware.
6. For Rental, create a private Join Code in Tenants. Register a fresh Tenant,
   verify email and finish secure TENANT onboarding. Enter the code, observe
   Waiting for Approval, then approve from the Owner's Property. No scope picker
   is involved. A Tenant can have multiple active Properties across Owners;
   each Property permits only one active tenancy for that Tenant. Multiple Tenants
   may share the same Rental. Removing a tenancy revokes only that Property access.
7. For Prepaid, Owner opens Home Wallet → Top Up → Confirm Demo Payment. The
   ordinary confirmation only records intent. The independent authenticated worker
   posts exactly once through the existing verifier/ledger boundary. Pending,
   rejected and failed operations must not be described as credited.
8. Tenant Account → My Wallet is the sole Personal Wallet location and remains
   available without a tenancy. Top Up uses the same verified Demo flow. Transfer
   is manual, atomic and restricted to a currently authorized Prepaid Home Wallet.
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
    actual applied rate, amounts paid and authorized payment/refund evidence.
    Confirmed surplus credit is distinct from unpaid obligations. Funding settles
    the one supported Outstanding bill first; complex multi-bill allocation is
    blocked for policy review.
12. Simulated supply uses that same Home Wallet balance. Owner Stop persists
    after funding. Safety/overdue/zero-credit restrictions dominate. Restore needs
    positive credit, safe fresh evidence and no other restriction; noRM10 minimum
    is introduced. Requested command, pending/expired state and last simulated
    acknowledgement remain distinct. Physical supply is always Unknown.
13. Delete Property only after ending tenancies, disconnecting its meter,
    resolving funds/Outstanding and pending operations. The server rechecks
    dependencies atomically. Successful soft deletion removes it from normal lists
    while retaining history/audit. The Owner's retained wallet history/receipts
    remain read-only; normal operational access and postings stay denied.

## Current-month billing limitation

A Property created today cannot obtain an already-effective Custom rate through
backdating. Fresh current-month usage can be displayed, but unsupported cost and
charges stay unavailable. The complete billing/close/arrears demonstration is
separately exercised using an explicitly future synthetic clock: schedule in
December2026 for January2027, ingest synthetic January readings, assess once,
settle or close, and advance only that isolated test clock to the due boundary.
This is test evidence, not a claim that physical measurements occurred in2027.

Do not adjust real timestamps, weaken rate restrictions or insert fictional
prices to make the current UI show a cost. Supporting immediate/intra-month rates
requires a separately reviewed allocation policy.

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

No genuine Windows or Android resources were present in the selected Linux cloud
machine. See the existing
[Windows/Android validation instructions](../software-stabilization/WINDOWS_ANDROID_VALIDATION.md)
and [native acceptance checklist](../uiux-consistency/NATIVE_ANDROID_VALIDATION.md).
Execute them against this exact V2 source when a separately authorized local
Windows/Android environment is available. Historical APK or Windows CI is not
current V2 acceptance. Use Local demo configuration only, preserving signing.

Before any physical operation, independently verify ESP32/PZEM board and wiring,
OLED/RTC/SD behavior, real authenticated telemetry and binding provenance, clock,
calibration, buffering/replay and actual load. PZEM is not an actuator. A suitable
safe actuator/interlock/feedback design and separate user authorization are needed
for any upload, relay operation or electrical switching. `kHardwareConfirmed`
stays false; no relay GPIO is invented. Synthetic control cannot establish actual
supply state. Historical Device Binding concurrency remains OPEN.
