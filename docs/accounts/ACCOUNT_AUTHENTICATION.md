# Account registration and authentication — local implementation candidate

Date: 24 November 2026 (Asia/Kuala_Lumpur). Base: PR #15,
`43b15af1dd62adb240f3722c1b77914fa06bd4c2`.

**APPROVED REQUIREMENTS:** Email/Password registration and account recovery using
Firebase Auth; existing `eazy_role` OWNER/TENANT; one shared FastAPI API for Web
and Android. Code-only work in `feat/account-registration-onboarding`. No Git
publication, deployment, cloud resource, Billing, IAM or real-account operation.

The user explicitly selected an **independent privileged onboarding service** on
24 November: every Custom Claims writer, including manual provisioning, must
coordinate through the same per-UID boundary. The ordinary API keeps read-only
Firebase Auth permissions. Neither application role is an administrator.

**IMPLEMENTATION PROPOSAL / FUTURE DEPLOYMENT VALIDATION:** the service layout,
IAM candidates, migration and operator actions below are implemented locally or
specified for review; they do not represent existing cloud acceptance or grants.

## Ownership of identity and profile data

- Firebase Auth owns UID, email, password hashes, verification, tokens and saved
  Custom Claims. The Flutter SDK registers/signs in, sends verification/reset
  email, reloads/refreshes tokens, signs out and changes a password after recent
  reauthentication. It never writes Custom Claims.
- Firebase-hosted action handlers complete email verification and password reset.
  The app supplies resend/recovery screens and an explicit verification refresh.
  No new email delivery system, custom password database, SMS or OTP service exists.
- `GET /api/v1/me` remains the existing business identity authority. Current role,
  disabled/revoked state and property/current-tenancy access remain server checks.
  Token role claims and the login/registration role hint never grant scope.
- The UI calls `username` **Display name**: a private name/alias of 3–32 characters,
  starting with an English letter/number and permitting English letters, numbers,
  internal spaces and `. _ ' - / ( ) @`. Leading/trailing whitespace, controls,
  markup, non-English scripts and bidi/zero-width characters are rejected. The
  user explicitly selected English and common punctuation on 24 November 2026;
  examples include `Nur Aisyah binti Ahmad`, `S. Kumar A/L Raj` and `Anne-Marie O'Connor`.
  The API field stays `username`, **not a unique login handle**. Login uses email.
  Names exceeding32 characters or using other scripts need an English alias under
  this approved policy; this field is not legal-name verification. There is no global
  username directory. Optional phone is an international contact number, **not
  verified**, not a sign-in/MFA credential and does not trigger SMS.
- Profile storage permits only username and optional phone with optimistic
  `revision`. The API rejects UID/email/role/claims/password updates in this body.
  Email changes, account deletion and arbitrary claims editing are not supplied.
- No password, ID token, refresh token, reset/verification code or credential is
  written to application Firestore records or application request logs. Test
  evidence redacts synthetic emulator action URLs/tokens; raw emulator debug logs
  are not review artifacts.

## Public application API and roleless accounts

All new application routes require the existing Firebase Bearer token verification,
revocation checks and a current user lookup, even when `eazy_role` is absent:

| Method/path | Effect |
| --- | --- |
| GET `/api/v1/account` | Own email/verification, current role, private profile/revision and onboarding state only |
| POST `/api/v1/account/registration-draft` | Own immutable first registration choice/profile/draft notice; authenticated but verification may still be pending; no Auth role or eligibility grant |
| PATCH `/api/v1/account/profile` | Own verified-email profile; username/phone/revision only; stale revision409 |
| POST `/api/v1/account/onboarding` | Verified identity, initial OWNER/TENANT choice, profile and explicit versioned draft acknowledgement; delegates to private worker |

Roleless access does **not** change the authentication dependency on business
routes. `/me`, properties, tenancy, monitoring and wallet routes still require the
original supported current role and existing resource authorization. Staging
finance, ingestion, AI execution and physical control stay disabled. A1 docs
restriction, size/deadline/capacity controls, no-store/security headers, sampled
logs and exact CORS rules cover these new app endpoints unchanged.

The account boundary also checks `exp` **after** the unchanged SDK verification.
The pinned SDK deliberately omits JWT time checks in emulator mode. This extra
check rejects expired account/onboarding tokens without decoding a token to
establish identity, weakening crypto/project/revocation checks or changing the
existing business authentication implementation.

After login the app gets account state and, when ready, the saved role from `/me`;
it checks that UID/role agree before creating the Owner/Tenant product session.
Logout removes the whole protected subtree. Web uses Firebase `SESSION`
persistence: reloads in the same tab survive, while closing the tab/signing out
ends that tab session. Android retains Firebase's native persistence. The app
never stores a password or a second local role authority.

25 November implementation clarification: the genuine release Web emulator
bootstrap now connects before restoration, the identity stream survives responsive
rebuilds and known initial routes retain their protected boundary. SESSION behavior
depends on browser tab/session restoration settings; closing a browser is not
server revocation. See [Web/session/environment contracts](WEB_SESSION_AND_ENVIRONMENTS.md)
for the reviewed behavior, one-minute client-only mail cooldown, permanent browser
checks and nonactivated Android/Production extension boundaries. This supersedes
the unconditional close-tab wording above; actual cloud acceptance remains open.

## Independent privileged boundary

```mermaid
sequenceDiagram
    participant F as Flutter Web / Android
    participant A as Shared FastAPI API (Auth read-only)
    participant W as Private onboarding worker
    participant D as Firestore account metadata
    participant U as Firebase Auth
    F->>U: Create Email/Password account, obtain UID
    F->>A: Authenticated immutable first-intent request
    A->>D: Commit pending registration intent
    A->>U: Read current Auth after durable commit
    A->>D: Confirm only same unverified email identity
    A-->>F: Confirmed intent
    F->>U: Send verification email / complete verification
    F->>A: Firebase ID token + confirmed-choice onboarding
    A->>U: Existing verification/revocation + current-user checks
    A->>W: Google caller ID token + separate Firebase user token
    W->>U: Reverify UID, verification and existing claims
    W->>D: Transaction: immutable choice + exclusive UID intent
    W->>U: Single-attempt merge of eazy_role, outside transaction
    W->>D: Confirm intent complete; release UID lock
    F->>U: Refresh token
    F->>A: Re-read authoritative account / business identity
```

The future worker is **private Cloud Run**; no `allUsers` invocation. The API gets
only service-scoped invocation permission on it. The worker checks the Google
signature/issuer/audience and exact verified caller service-account email, plus
the separate Firebase user token/current user. A signed copy in
`X-EaZy-Caller-Token` allows application verification independently of platform
handling of `Authorization`; `X-EaZy-User-Token` is not an alternative identity
without Firebase verification. No browser CORS access is added to this worker.
Actual Cloud Run IAM/header behavior requires separate live validation.

The API mints its own metadata identity token using the pinned Google credential
constructor, fixed reviewed worker audience, and checks the discovered service
account against its configured identity. No key, impersonation role or
`iam.serviceAccountTokenCreator` grant is introduced. The worker URL is a strict
canonical HTTPS `*.run.app` destination with no path, credentials, query,
fragment, alternate port or redirects. No ordinary API composition imports the
privileged writer or writes Firebase users.

Only the writer uses Firebase's `accounts:update` endpoint to set the merged
`customAttributes` with the privileged runtime's token. This remains Firebase
Auth, not a parallel identity system. The pinned Admin SDK transparently retries
write requests; a retry can hide an earlier uncertain write. Therefore the new
claims adapter uses one explicit POST, zero HTTP retries, `(2s connect,5s read)`
timeouts and no redirects. Existing Firebase read/token SDK behavior and Wallet
transaction retry code are unchanged. Any uncertain result keeps the UID lock.

## Once-only intent, claims preservation and recovery

Five private collections use SHA-256 UID document keys (path safety, **not** an
anonymization guarantee). Direct client read/write remains deny-all:

| Collection | Content / authority |
| --- | --- |
| `accountProfiles` | Username, optional phone, revision; own validated API updates |
| `accountOnboarding` | Immutable initial role, attempt, state, draft acknowledgement/version; worker/operator-controlled |
| `accountClaimLocks` | Exclusive per-UID claims intent/attempt/state; all claims writers must respect it |
| `accountEligibility` | Explicit operator approval for a controlled legacy roleless UID; never client-writable |
| `accountRegistrationDrafts` | Self-only immutable first signup intent; API-mediated, never grants an Auth role or legacy eligibility |

- The Firestore transaction reads/reserves the intent, lock and initial profile.
  Firebase calls happen **outside** its retryable callback. Same-UID contenders
  either read completed identical results, receive an explicit pending503, or get
  role-conflict409. They cannot create two role choices or overwrite a profile on
  repeat. Different UIDs are not serialized behind one global claims lock.
- Read current claims again under the UID lock, preserve every unrelated claim,
  and add only the approved role. Unsupported existing role claims require review.
  Re-read current identity/role after the provider response; do not trust the body
  or a stale initial Auth snapshot when another coordinated request completed.
- Only the canonical Auth `role` grants identity. `reserved_role` is a distinct
  self-only recovery hint. A retryable request keeps its original selection
  read-only; the UI never turns that hint into an authorized product session.
- The SDK draft is bound to its created UID and waits for registration to settle.
  Account resolution saves it through the authenticated API before continuing
  verification/setup. App refresh/reopen/logout clears no server intent; a new
  client restores its saved role and cannot select a replacement. Concurrent,
  repeated or conflicting draft submissions are transactional/idempotent/conflict409.
  The worker checks this first choice inside the same reservation transaction.
- Firebase account creation and application intent storage are not atomic. If
  interruption occurs before storage and no in-memory/server choice survives,
  the UI selects no default and blocks permanent-role submission pending support.
  No password, role or contact is stored in browser localStorage to fill this gap.
  Only a generic operator-approved legacy account may explicitly select its first
  role without a signup intent; that intent still does not grant eligibility.
- `writing` becomes `complete` on confirmed success; `uncertain` retains the lock
  on provider/verification/database failure. Failure phase is a bounded constant,
  not raw provider text. There is **no expiring lease**: Firebase has no fencing
  token or compare-and-swap, and a stale writer could overwrite later claims.
- Client response loss: keep the same Firebase account, refresh status/token,
  and never retry account creation just because email delivery or onboarding
  failed. Already-completed same-role retries are idempotent. Changed/removed
  roles after a completed intent cannot be self-provisioned again.
- Follow-up diagnostics reproduced same-role double503 with pre-cleanup evidence:
  both reservation transactions exhausted five SDK commit attempts, each returning
  `Aborted`; no claims write, intent or lock was created. The pinned SDK repeats
  commits without contention backoff. Account intent reservations now add full
  bounded jitter before a replayed callback's first read (25–50,50–100,100–200,
  200–400ms, at most750ms total). The shared repository still owns its unchanged
  five-attempt budget; no outer retry, uncertain-write replay, Auth call inside
  the callback, HTTP503 suppression, Wallet or Device change is introduced.
  This is a correction for the reproduced path, not retrospective proof about the
  original uncaptured failure or guaranteed cloud contention acceptance.
- Unknown outcome is deliberately **not automatically healed**. A privileged
  operator must stop/drain all relevant UID writers and establish that old
  provider requests have settled. Only then may the non-HTTP library operation
  `reconcile_quiescent` reconcile the exact attempt. Matching Auth role completes
  metadata without a claim write; missing role may be explicitly marked retryable
  while retaining the initial choice. Conflicting role fails closed. Merely an
  old lock, elapsed client timeout, killed process or acknowledgement string does
  not independently prove quiescence; live recovery needs operator evidence.
- There is no public reconciliation/arbitrary-claims endpoint. External writers
  that ignore this coordination can invalidate preservation guarantees: Firebase
  cannot enforce this lock for them. Operators must stop the old direct SDK/
  Console claim workflow before enabling this candidate.

## Existing accounts and cutover

Already-provisioned current roles are preserved. A successful same-role worker
request can record existing provenance without changing claims; a different role
is rejected. Roles in historical records remain immutable even after removal.

An account created before the approved registration epoch (or with unknown creation
time) needs an operator-controlled eligibility record before first role assignment.
New accounts after cutover can self-onboard only after verified email and a
matching, server-confirmed pre-verification intent (25 November policy below). Before
activation, operators must migrate/audit existing role histories and explicitly
approve eligible legacy roleless UIDs. An absent claim alone cannot prove an
account was never previously provisioned; this migration is a release blocker,
not an inferred permission to assign every legacy user a fresh role.

**24 November follow-up decision:** the two manually created Staging test accounts
are disposable and will be deleted manually by the user. This task does not list,
delete or migrate those real accounts. Fresh OWNER/TENANT signup is the primary
local acceptance journey. Generic legacy eligibility and immutable history
handling remain for other existing accounts; no special two-account migration exists.

## Password policy, email and legal activation gates

Client validation requires 12–128 characters including a letter and a number;
passwords are not trimmed. Firebase Auth performs server-side registration/reset
validation. Emulator tests prove its default weak-password rejection, **not a
configured 12-character Staging policy**. Current project policy is not queried
or changed. The operator must enable/enforce a reviewed provider password policy
at least as strong as this requirement, align the form with any extra provider
constraints, and verify direct SDK/REST bypass attempts before public activation.

Enable/review Email/Password, enumeration protection, verification/reset templates,
actual sender/delivery/quotas and authorized Web/app action domains only after
separate approval. Firebase-hosted reset/verify actions handle link completion;
custom deep-link domains and real Android delivery require live UAT.

[Terms draft](TERMS_DRAFT.md) and [Privacy draft](PRIVACY_DRAFT.md) contain owner
review placeholders, not invented binding legal terms. UI acknowledgement is
explicitly of draft notices and is stored as `legal_is_draft=true`. This does not
establish valid final legal consent. Final text/version/acknowledgement behavior
needs owner approval and a separately reviewed update before public registration.

Staging UI registration defaults **off**. Its explicit build flag is target-bound
to `eazy-staging-4aca4`. This is an app UI gate, not a distributed control or proof
that Firebase itself forbids direct signup when its provider is enabled.

## Reproducible local use — synthetic only

Use the pinned Python/Flutter/dependency locks. In a suitable local environment:

1. Start existing Auth/Firestore/RTDB demo emulators with `npm run emulators`.
   The standard CLI RTDB initial-rule path is affected by its proxy handling in
   this environment. Follow-up local validation launched the same cached canonical
   RTDB jar directly, loaded and read back the identical deny-all rules, and ran
   the full suite with Auth/Firestore. No proxy/TLS/rule setting was changed. The
   standard CLI path is not thereby repaired; preserve that diagnostic distinction.
2. With `PYTHONPATH=backend/src`, run `python -m eazy.accounts.local`. It refuses
   Staging/non-demo/enabled-finance profiles, generates an ephemeral internal caller
   token without printing/storing it, and binds only `127.0.0.1:8100` (API) and
   `127.0.0.1:8102` (worker). No cloud fallback. Emulator services must already run.
3. Run the existing Flutter app with Local configuration and
   `--dart-define=EAZY_API_BASE_URL=http://127.0.0.1:8100/api/v1` for Web; use the
   proper emulator host/loopback mapping for Android. Match the local Web origin
   through the existing `EAZY_WEB_ORIGINS` setting before starting the API.
4. The cutover defaults to launcher startup; pre-existing demo roleless accounts
   need controlled eligibility. An explicit reviewed epoch may be passed through
   `EAZY_ONBOARDING_REGISTRATION_EPOCH`. Never apply demo fixtures to cloud.

The separate future Cloud worker entrypoint is
`python -m eazy.accounts.worker_runtime`. It requires Staging/approved project,
explicit enablement, migration review, legal approval reference, reviewed epoch,
canonical worker URL and distinct worker/API service accounts before clients are
constructed. These gates do not create resources or grant permissions.

## Future operator configuration — not executed

Target only `eazy-staging-4aca4`, Singapore. Never access Production `eazy-1d9af`.

| Operation / principal | Required capability and review |
| --- | --- |
| Ordinary API SA | Existing Auth lookup only; account profile/intent reads and own validated profile writes through server. Service-scoped worker invocation; **no** Auth user-update/create/delete rights |
| Dedicated worker SA | Candidate `firebaseauth.users.get` and `firebaseauth.users.update` for the approved project; necessary Firestore transaction read/create/update. No user creation/deletion/listing or RTDB/financial/admin grants by default |
| Worker invocation | Private service; only approved API SA invoker. App verifies exact caller audience/email and independent Firebase user token; no anonymous worker policy |
| Migration/recovery operator | Separately approved temporary Auth read/list and specific metadata/reconciliation operations, audited and quiescent. No direct competing claim writers; no permanent broad runtime grant |
| UI/build owner | Real registered Web/Android IDs/API config, approved legal content, password policy/delivery settings, explicit registration flag and UAT; no client service-account secret |

Firebase Auth IAM update is not field-restricted to `eazy_role`. Isolation,
restricted worker interface, immutable intent and coordinated writers contain that
necessary privilege; they are not an IAM field-level guarantee. The common cloud
runtime uses existing OAuth scopes, which are not IAM grants. Current catalog,
effective principal rights, actual service/header behavior and quotas remain
**UNVERIFIED**; this task performs no cloud IAM/Billing discovery or writes.

Future environment/build inputs requiring exact approved values:

- Main API: existing explicit Staging configuration, `EAZY_ONBOARDING_ENABLED=true`,
  `EAZY_ONBOARDING_WORKER_URL` (canonical approved private Run URL).
- Worker: `EAZY_ENV=staging`, approved project configuration,
  `EAZY_RUNTIME_SERVICE_ACCOUNT` (distinct worker identity), same worker URL,
  `EAZY_ONBOARDING_ENABLED=true`,
  `EAZY_ONBOARDING_CALLER_SERVICE_ACCOUNT` (actual API SA),
  `EAZY_ONBOARDING_MIGRATION_REVIEWED=true`,
  `EAZY_ONBOARDING_LEGAL_APPROVAL_REFERENCE`,
  `EAZY_ONBOARDING_REGISTRATION_EPOCH` (reviewed positive seconds timestamp).
- Flutter: existing platform-specific Staging values plus
  `EAZY_ACCOUNT_REGISTRATION_ENABLED=true` **only after** all legal/provider/
  backend gates. No real values/keys are included in this candidate.

These are future proposals, not execution instructions authorized by this task.
All public exposure, cost/abuse decisions, IAM, legal/provider settings, migration,
real mail/Android UAT and deployment still require separate approval. A second
private min-zero service/Firestore IO can add cost; no price/free-tier/RM30 fit or
hard spending cap is asserted. Existing A1 L0/L1/L2 cost/abuse gates remain open.

## 25 November approved strict intent policy — F-01 / F-08 remediation

**APPROVED REQUIREMENTS / LOCAL IMPLEMENTATION:** create the Firebase account,
obtain its UID, persist and confirm its immutable first OWNER/TENANT choice,
then send the first verification email. After verification, the independent
worker rechecks identity, eligibility and matching confirmed intent before its
first claims write. A fresh verified identity cannot invent a first intent;
missing or unconfirmed intent returns non-retryable `REGISTRATION_INTENT_REQUIRED`
409. Denied onboarding creates no profile, history, lock or role.

Firebase Auth and Firestore do not share a transaction. To close the inter-service
race conservatively, the API first commits an immutable `pending` draft, reads
current authoritative Auth **after that commit**, and confirms only if the same
email identity is still unverified and roleless. The draft retains a hash of its
registration email, not another public profile email. Verification racing this
proof changes the draft to `operator_review`; it never authorizes claims. The
original role remains immutable. This can reject a legitimate unusually fast
external verification, deliberately favoring support review over an unproved
ordering. No client timestamp or decoded unverified token establishes the proof.
This uses Firebase's current authoritative state; privileged email/reset/admin
changes must remain controlled and are not an audit of all historical email states.

Pending commit/response loss can resume the same durable choice while the account
is still unverified. A confirmed draft is idempotently retrieved after verification.
An already verified pending draft, unattested older draft, or changed email needs
support; none is silently backfilled as confirmed. The worker independently checks
`pre_verification_v1`, confirmation and email binding for fresh identities. An API
cutover misclassification cannot turn an `approved_legacy` record into fresh-user
proof. Pre-epoch exceptions require authoritative creation time and explicit
boolean eligibility, evaluated independently by the worker. Already provisioned
roles, completed retries and audited operator-reconciled history keep their
existing controlled paths. Retrieving historical state grants no new intent or role.

The API and worker must use the same **fixed reviewed**
`EAZY_ONBOARDING_REGISTRATION_EPOCH`; do not move it on service restarts in cloud.
An absent API cutover allows no verified-first-draft legacy exception. Local
launcher startup defaults remain demo-only, with deliberate eligibility handling
for older synthetic users. Registration draft endpoints never set eligibility.

`registration_intent_confirmed` is an additive self-only API field. Flutter's
account session waits for that backend confirmation before the first email,
keeps failed-email recovery on the same UID, and never resubmits Firebase signup
automatically. Missing intent has no replacement role selector or verification
send button. An explicitly approved generic legacy account retains its controlled
first-choice path. Web SESSION persistence and the native platform boundary are
unchanged; no Google login, phone OTP, MFA, email change or deletion was added.

Permanent tests cover direct worker/API bypass, post-epoch approval bypass, late
first drafts, same/conflicting concurrent drafts, raced verification, pending and
confirmed response loss, email-identity changes, mismatched cutovers, exact 409
proxy translation, existing history, and UI ordering/recovery. Genuine browser
protocols assert a confirmed backend response precedes each normal verification
request; deliberate malicious SDK bypass cases are explicitly marked negative.

Historical double503 evidence remains preserved. Current classified failures and
bounded passing trials do not uniquely attribute the earlier uncaptured incident.
The original five-attempt budget, account-only backoff, uncertain-write locks,
Wallet P1, CORS, A1 hardening, database rules and Device Binding OPEN risk remain.
No cloud acceptance, Git publication or live user operation is implied.

The final ordinary API composition also requires current verified email before
business role access, including pre-provisioned identities. It preserves their
stored roles and shows the existing email-verification screen instead of inventing
another signup choice. Its existing Firebase SDK identity/revocation verification
is retained and the account expiry supplement is reused for emulator JWT expiry.
The claims worker rechecks email identity and verification around its single Auth
write; a changed confirmation remains uncertain with its lock held. Auth and
Firestore are still not one atomic system, so concurrent administrative identity
changes require controlled operator handling, not an automatic rollback or retry.
