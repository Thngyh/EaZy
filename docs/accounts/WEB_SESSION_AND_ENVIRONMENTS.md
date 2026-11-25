# Web authentication completion and environment boundaries

25 November 2026, Asia/Kuala_Lumpur. **APPROVED REQUIREMENTS:** continue the
account-onboarding candidate; local implementation and synthetic emulator
acceptance only. No publication, deployment, real users, IAM or Billing changes.
This document describes code contracts and future validation; it is not cloud
acceptance or approval to access Production.

## Supported Web bootstrap

The frozen FlutterFire Auth adapter initializes Auth and waits for restored state
inside Firebase core initialization. Connecting an emulator afterwards is too late
for a persisted user. The Local-only Web adapter therefore:

1. Validates the already-reviewed demo configuration before importing SDK modules.
2. Imports genuine Firebase JS12.12.0 app/Auth from the canonical HTTPS CDN.
3. Calls public `initializeApp` / `initializeAuth` with the same documented public
   dependencies as the frozen FlutterFire adapter.
4. Immediately calls `connectAuthEmulator`, with **no await between initialization
   and connection**; then selects browser SESSION persistence and awaits restoration.
5. Lets FlutterFire adopt that exact instance and verifies effective SDK version,
   instance identity, demo project, host, protocol and port. It does not connect a
   second time after restoration or swallow an invalid Local binding.

Local Web also reserves the measured height of the SDK emulator warning so it
cannot cover mobile logout/navigation. The SDK warning remains visible and is
not disabled, hidden or made to pass clicks through it. Staging/native layout is
unchanged.

No SDK function, plugin or dependency file is replaced or patched. No debug flag,
sessionStorage emulator-origin trick, TLS/proxy/CA workaround or intercepted
request is the application correction. Browser test guards/faults are separate
test infrastructure and never grant successful application responses by default.

The Web-specific bridge is conditionally imported. Android does not import JS or
call the Web bootstrap; native Firebase still owns its persistence and emulator
connection. Staging does not call the Local bridge or use demo options.

The SDK version and public initialization dependencies intentionally match the
frozen FlutterFire contract. A dependency upgrade must review this adapter and
run the real release-browser suite; a compilation or debug build is insufficient.
The runtime adoption check is an additional fail-closed check, not a guarantee
that an arbitrary unreviewed future SDK/plugin combination is supported.

Public API references (not claims of new cloud acceptance):

- https://firebase.google.com/docs/reference/js/auth#initializeauth
- https://firebase.google.com/docs/reference/js/auth#connectauthemulator
- https://firebase.google.com/docs/auth/web/auth-state-persistence
- https://firebase.google.com/docs/emulator-suite/connect_auth

## Session and navigation contract

- Web keeps Firebase SESSION persistence: same-tab reload retains the identity;
  an independent new tab starts signed out. Explicit login in another tab is
  independent. Logout clears the local tab's identity and protected widget tree.
- A fresh browser process/tab without browser session restoration starts signed
  out. Browser “restore previous session” settings can restore tab storage; do
  not promise browser close is server-side revocation or universal logout.
- Current Firebase UID is not resource authorization. Initial route restoration,
  profile navigation and every protected API operation retain backend current-user,
  role, revocation and property/current-tenancy checks.
- Each mounted identity boundary retains its own stream across widget rebuilds;
  new boundaries request a fresh SDK stream with its initial current-user event.
  The SDK broadcast stream is not globally cached after cancellation. Responsive changes do not
  replace an authorized account subtree with a new loading/session subtree.
- Known routes, including `/account`, are generated for initial deep links as
  well as navigation. A protected deep link still goes through IdentityBoundary
  and the backend. Role-disallowed destinations keep their existing safe fallback.
  A root Foundation-page refresh opens the existing Local workspace entry; this
  change does not redesign that shell or persist arbitrary unfinished forms.
- Token refresh uses Firebase. Tests may force a genuine refresh; this is not
  proof of an unattended one-hour expiry, suspended-tab timer or multi-day session.
- Network/read failures expose retry. Uncertain onboarding keeps the same identity
  and first choice, reads authoritative state and never automatically re-registers,
  changes role or releases an uncertain worker lock.

**Remember Me proposal, not implemented:** retain the current conservative policy
for shared devices. A future explicit opt-in could select LOCAL persistence only
with clear shared-device guidance, logout/revocation semantics, multi-tab/storage
tests and approval of the changed persistence requirement. No hidden default or
additional password/role store is introduced here.

## Recovery, profile and abuse boundaries

Firebase-hosted handlers own verification/reset action completion. The application
provides send/resend, manual return, verification refresh, generic reset confirmation
and reauthenticated password change. Local evidence uses real emulator action
links and the real Web SDK; live mail delivery, hosted pages, true code expiry,
sender templates and native app return still need authorized acceptance.

Successful email sends have a one-minute, per-client action cooldown and overlapping
sends are blocked. Missing-account reset confirmation/cooldown is equivalent.
Failed sends remain retryable. This is a bounded UX safeguard, **not distributed
abuse prevention**: refresh, another device or direct SDK use can bypass it.
Firebase quotas/enumeration protection, password policy and A1 L0/L1/L2 public
abuse/cost decisions remain separate live prerequisites. No paid infrastructure
or new dependency was installed to claim those are solved.

Display name remains the approved English/common-punctuation private alias, not
a unique login ID. Phone is optional E.164 contact data, unverified, with no SMS
or login authority. Profile writes remain self-only and revision-checked; role,
UID, email, claims and password are not accepted as profile updates. OWNER/TENANT
remain ordinary application roles. No email change, account deletion, OTP, MFA
or additional sign-in provider is enabled.

## Android extension boundary

Reuse AccountIdentityGateway, account requests, immutable intent and backend
contracts. Retain a distinct registered `:android:` Firebase App ID and native
persistence. Use the emulator's approved host mapping and actual API port; do not
use Web SESSION storage or Web JS initialization on Android.

Native verification/reset links require a reviewed hosted action domain, approved
package/App ID, actual device return/manual-refresh acceptance and future app-link
configuration if desired. No signing/production credentials are supplied here.
Shared-contract tests and a Web build are not an APK or device result.

## Reviewed future Production profile — NOT ACTIVATABLE

The executable profiles remain Local and approved Staging. `EAZY_ENV=production`
is currently rejected **before Firebase initialization**. That boundary is retained.
No Production configuration or credentials were read, registered or activated.

| Future profile field | Required reviewed contract; no live value supplied |
| --- | --- |
| Environment/project | Explicit Production profile and project equality checks; no demo or Staging project reuse |
| API | Approved canonical HTTPS `/api/v1` endpoint, exact origin/CORS and destination health/project verification |
| Firebase app | Registered platform-specific `:web:` or `:android:` App ID, matching sender/project and approved auth/action domain |
| Auth/role worker | Existing verified Firebase token and current-user authority; separate private privileged worker and exact invocation audience/principals |
| Activation | Registration disabled by default; final legal/provider/password/mail/epoch/history approvals before any explicit enablement |
| Features | Finance, Device Ingress, AI execution and physical control remain disabled under a separate release decision |
| Artifact | Reviewed source/patch/build identities, current source-matching server artifact and separately approved publication/deployment |

These are **IMPLEMENTATION PROPOSALS / FUTURE DEPLOYMENT VALIDATION**, not a runnable
JSON file with guessed values. Production support requires a separately reviewed
profile implementation and negative tests; simply allowing its name is unsafe.
Staging `eazy-staging-4aca4` remains isolated from Production `eazy-1d9af`.

## Future providers — not implemented

Additional providers can implement the shared identity boundary using the same
Firebase UID and existing account/worker APIs. Any account linking must use
Firebase's authenticated linking/reauthentication flow under a separate review;
never merge role/history records by matching email alone or create a second role
record to bypass immutable intent. Existing password-specific controls are gated
by provider capability. No provider is activated by this documentation.

## Reproducible genuine-browser checks

Run UI runners serially: even isolated browser contexts share Chromium focus/input
resources. Use viewport screenshots for Flutter canvas content; full-page capture
can resize a synthetic semantics overflow area and disturb the live viewport.
Do not use forced clicks or replace SDK behavior to hide an input failure.

The permanent `scripts/account_web_*.py` runners use Playwright, a real Chromium
and real Firebase JS modules. They require an already-running **Local-only** stack,
the actual release Web artifact, loopback CDP9223, API8100, worker8102, Auth9099 and
Firestore18081 in this managed environment (8081 is reserved). They do not provision
services or publish code. The browser app uses the API for account data; direct
client Firestore operations through its default8081 wiring are not asserted.

Set an evidence directory under `/tmp` and a Python executable with the existing
backend dependencies. Keep credentials, raw logs and private browser profiles out
of source and transfer archives:

```text
mkdir -p /tmp/approved-eazy-check
export EAZY_WEB_EVIDENCE_DIR=/tmp/approved-eazy-check
export EAZY_TEST_PYTHON=/absolute/path/to/existing/backend/python
python scripts/account_web_acceptance.py owner tenant transient503
python scripts/account_web_recovery.py
python scripts/account_web_lifecycle.py
python scripts/account_web_responsive.py
python scripts/account_web_bootstrap_security.py
```

The test-only state/admin helpers force demo project/loopback emulator settings;
admin actions additionally require a known synthetic `@eazy.test` identity. Never
adapt these helpers into cloud provisioning or a production application endpoint.
Publish complete outcomes and pre-cleanup state, including failures and skips.

## 25 November strict registration order and acceptance extension

The Auth gateway now creates the Firebase UID without sending verification.
AccountSession persists and confirms the original backend draft before sending.
Failed persistence sends no verification email. Confirmed-response loss recovers
from backend state; pending-response loss resumes only the same durable choice.
Missing intent after losing all memory stays support-required, without a new role
selector. A verification race that prevents authoritative timing confirmation is
also support-required. These changes share the existing Web/Android account API;
they do not activate a native toolchain or claim native execution.

The genuine SDK browser runner now checks normal verification request ordering.
`scripts/account_web_intent_security.py` adds direct OWNER/TENANT SDK bypass
negative cases and a labeled provider-email failure/retry case. The prior missing
intent/reopen case explicitly generates a malicious early SDK verification link;
this is a negative test, never application behavior or a successful fixture SDK.
Final acceptance must use a newly built actual `lib/main.dart` release from the
corrected source and keep every failed development attempt in its evidence packet.
