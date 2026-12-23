# C2/C3 Staging code preparation

**V2.0 update:** the approved dedicated Firebase Spark Staging and PC-hosted
HTTPS Web presentation have a separate
[current Spark runbook](v2/SPARK_PRESENTATION_RUNBOOK.md).
This document is the earlier C2/C3 Cloud Run/Hosting preparation record and
does not prescribe the Spark architecture. See [V2 status](v2/CURRENT_STATUS.md).

22 November 2026 · Asia/Kuala_Lumpur.

**APPROVED REQUIREMENTS:** local code preparation only. **FUTURE DEPLOYMENT
VALIDATION:** every live operation below requires a separately approved resource
and release sheet. No actual project, account, IAM binding, URL or hosted service
is provided or verified by these files.

The isolated candidate starts at published C1
`17b257cd72907227edb313b6cf443f2fda841b23`, not main
`15037f05be3bf746e841bfebe6fafb9a3f7cad0f`. The original C1 worktree's three-file
unpublished CORS correction was preserved separately during initial C2/C3 work.
The 23 November local integration ports that correction into this candidate and
rejects raw nonstandard Unicode whitespace before parsing; the original checkout
remains byte-for-byte unchanged. The dated C1 document preserves its historical
evidence and now includes an explicit final-integration section.
No dependency declarations, lockfiles, business calculations, transaction retries,
database rules or schemas change here.

## C2 packaging and liveness

The build context is `backend`. The [Dockerfile](../backend/Dockerfile) installs
only frozen production dependencies using the repository's pinned Python/uv
versions, copies the installed package to a non-root runtime, and invokes
`python -m eazy.staging_runtime`. The [context allowlist](../backend/.dockerignore)
excludes dotenv, tests, local virtual environments and credential files. There are
no embedded secrets, cloud endpoints or development reloaders. Base tags are
version-pinned, not digest-verified; image availability/build/scanning remain
unverified until a separately approved build can obtain the base images.

The entrypoint requires process `EAZY_ENV=staging`, validates C1 settings before
starting, binds `0.0.0.0`, and uses injected `PORT` (default `8080`, range 1–65535).
It disables Uvicorn access logs, reload and forwarded-header interpretation. C1's
structured application logging remains. Missing/invalid configuration stops
startup with a generic message; it never retries as Local.

Use the complete [C1 configuration contract](C1_CLOUD_ADAPTERS.md), including:

| Setting | Required value |
| --- | --- |
| EAZY_ENV / EAZY_USE_EMULATORS | staging / false |
| FIREBASE_PROJECT_ID / EAZY_STAGING_PROJECT_ID | Same explicitly approved non-demo project |
| EAZY_RTDB_PROJECT_ID | Same project, independently verified instance ownership |
| EAZY_RTDB_URL | Actual approved Firebase HTTPS database origin, not inferred |
| EAZY_RUNTIME_SERVICE_ACCOUNT | Dedicated attached service account in that project |
| EAZY_WEB_ORIGINS | Exact approved Hosting HTTPS origin(s) |
| EAZY_FINANCIAL_SIMULATION / EAZY_DEVICE_TELEMETRY_ENABLED | false / false |
| EAZY_TEST_VERIFIER_UIDS | Empty |

All SDK emulator and credential-file overrides must be absent, even empty ones.
Use the attached keyless runtime identity, not user ADC, JSON keys or Local seed
scripts. C1 validates the runtime credential type, project and service-account
identity; this task does not exercise real metadata, ADC or IAM.

`GET /api/v1/health` returns `status=ok`, `environment=staging`,
`firebase_mode=cloud`, and the configured project ID. This is **liveness only**.
It does not prove Auth/Firestore/RTDB connectivity, authorization or persistence.
Local TCP smoke tests replace all cloud boundaries with doubles and forbid cloud
HTTP/ADC access. They exercise Uvicorn and PORT, not a built image or Cloud Run.

For a future approved build, the packaging command is `docker build -f
backend/Dockerfile -t eazy-staging:review backend` from the repository root. Start
the image with the complete approved non-secret environment and injected PORT;
never pass a credential JSON mount. Building/pulling/publishing that image is not
performed by this code-preparation task.

## Operator-controlled Owner/Tenant provisioning procedure

**FUTURE DEPLOYMENT VALIDATION; procedure only, no account/role operation now.**

1. A named operator verifies the approved isolated Staging project, Auth provider,
   two controlled test people and consent to use their accounts. Do not use
   emulator-exported users, shared Owner credentials or real tenant data.
2. Through a trusted Firebase Admin/operator session with keyless, explicitly
   approved identity, create or select each controlled user. Independently verify
   the UID, project and disabled status. Do not print passwords or ID tokens.
3. Read that user's existing custom claims; preserve unrelated approved claims.
   Set only `eazy_role` to exactly `OWNER` or `TENANT` with Admin SDK
   `set_custom_user_claims(uid, claims, app=explicit_staging_app)` after an explicit
   target/role review. Never accept a role from an unprivileged app form, public
   signup route or client database write. A person needing both roles uses
   separate accounts. No additional application role is introduced.
4. Read back the current Auth record and verify the exact role. Have the user sign
   in afresh. The backend checks current Auth role/disabled status and revocation;
   stale token claims cannot grant access. Do not grant the runtime identity
   account-creation/custom-claim permissions merely to support this procedure.
5. Validate Owner creation and explicit Tenant invitation/request approval,
   unauthorized cross-tenant denials and tenancy termination with the same token.
   For role removal/offboarding, a separately authorized operator removes the role
   or disables the account and revokes refresh tokens. Verify denial and clearing
   of old UI records. Record sanitized outcomes, never user passwords/tokens.

This is a documented operator boundary, not an implemented account-provisioning
CLI. IAM choices, identities and real accounts remain unissued.

## C3 Web and Android configuration

Copy the [Web template](../apps/flutter/config/staging.web.example.json) or
[Android template](../apps/flutter/config/staging.android.example.json) to a local
reviewed configuration after project/app approval. Both intentionally fail closed
until completed. Firebase client options are public configuration, not server
credentials; no actual key, project or API URL is committed. Never put service
account material in Dart defines or APK/Web assets.

Supply the approved project and matching `EAZY_STAGING_PROJECT_ID`, exact HTTPS
`EAZY_API_BASE_URL` ending `/api/v1` (default TLS port only), Firebase API key,
platform-specific Firebase app ID, messaging sender/project number and
`<project>.firebaseapp.com` Auth domain. Project-number/app-ID and Web-vs-Android
checks reject inconsistent inputs before Firebase initialization. A project pin
cannot prove control-plane ownership or distinguish an incorrectly approved
Production project: the operator must independently verify Staging selection.
Missing values, demo IDs, emulator defines (including empty bindings), credentials
in URLs, query/fragment delimiters, loopback/IP hosts and control characters fail.
Custom Auth domains and non-443 API ports are outside this initial profile.

Local defaults and validators remain; Local still configures Auth/Firestore/RTDB
emulators. Staging initializes the configured Web/Android Firebase app and Auth,
never calls emulator or database hooks, and uses the existing email/password
gateway. Web authentication persistence remains in-memory; Android retains the
SDK's normal persistence. No signup, fake successful login or role switch exists.
The Android main manifest adds INTERNET permission for HTTPS outside debug; it
adds no cleartext exception. Existing debug-only Local exceptions stay in debug.
Android release signing still uses the baseline debug setup and is not suitable
for distribution; signing decisions remain a future release gate.

Before **each** authenticated Staging API request, the client checks health's
exact Staging/cloud/project contract without a token, then obtains the current
Firebase token. Failed/mismatched health prevents that business request and token
release. This costs an extra liveness request per authenticated call; it is not
readiness, server authentication or protection against a malicious configured
endpoint. Local's historical health response without an environment field stays
accepted; an explicit Staging profile is rejected.

The shell identifies STAGING and disabled finance. Wallet navigation/test-admin
are unavailable and finance requests fail locally; the unchanged server remains
the authority and returns SIMULATION_DISABLED before finance repository work.
Monitoring distinguishes absent readings, LOCAL_SIMULATOR provenance and unknown
sources. Unknown/absent data never becomes physical watts, zero usage or credit.
No hardware/ingress or seed/synthetic loading tool is added.

After an approved local config and genuine SDK are available, run from
`apps/flutter` (these are preparation/build instructions, not deployment):

```sh
dart format --output=none --set-exit-if-changed lib test
flutter analyze
flutter test
flutter build web --dart-define-from-file=config/development.web.json
flutter build apk --debug --dart-define-from-file=config/development.android.json
flutter build web --dart-define-from-file=/approved/local/staging.web.json
flutter build apk --debug --dart-define-from-file=/approved/local/staging.android.json
```

A build does not prove successful real Firebase login. Actual Staging options,
Auth provider/domain and Android Firebase application registration must match
the chosen package `my.eazy.fyp2.eazy`. No google-services files, SDK-generated
native scaffolding, dependency changes or invented lockfiles are supplied.

[Hosting preparation](../firebase/hosting.staging.json) serves only the Flutter
Web output, with SPA routing and no-cache index. It selects no project/site,
contains no rewrite to a fake API and does not deploy database rules. A future
operator must select the explicit approved Staging project/site and exact origin;
never rely on an ambient Firebase alias or deploy every target by default.

## Separate cloud-operations and release gate

**IMPLEMENTATION PROPOSAL; not executed or approved by this task.** Before any
Git publication, build-registry publication, provisioning, account issuance or
backend/Hosting/rules deployment, approve a concrete candidate and operation list:

| Decision | Required review |
| --- | --- |
| Candidate | Exact reviewed C1/CORS/C2/C3 commit; actual test/build evidence; separate PR/merge authorization |
| Staging project | Existing/new Firebase/GCP project, actual ID and owner; explicit exclusion of Production |
| Location | Cloud Run, Firestore Native, RTDB, image build/registry locations and residency compatibility |
| Spend | Billing operator, budget and alert thresholds, quotas/scaling limits; alerts are not a hard spend cap |
| Operator/IAM | Named accountable operator; keyless dedicated runtime with only needed Firestore/Auth lookup/RTDB access; deploy and user/claims administration separated; no Owner/Editor shortcuts |
| Provisioning | Exact API enablement, Auth provider and Web/Android registrations, databases/RTDB URL and registry/storage resources; no inferred database instance |
| Network/Auth | Hosting site/domain, Auth authorized domain, exact CORS origin and reviewed CORS patch disposition; egress/metadata/token verification |
| Invocation | Browser reachability with Firebase application authentication; Firebase ID tokens are not Cloud Run IAM invoker tokens. Private Run IAM needs an additional reviewed gateway design |
| Test identities | Controlled Owner/Tenant accounts, claim-assignment operator and offboarding workflow |
| Data and backup | Deny-all direct client rules, minimum scoped data, retention/backup/restore owner and independent IAM/rules tests |
| Rollback | Retain previous validated Run revision/Hosting release; restore it or withdraw access; preserve database, ledger and audit evidence |
| Shutdown | Named operator, expiry/access revocation and scaling/shutdown procedure; deletion/cleanup requires separate approval |

Live acceptance must include laptop/emulators off, second-device login,
Owner→Tenant approval/scoped reads, same-token denial after tenancy ends,
unauthorized/wrong-project/revoked-token denials, persistence after Run restart,
real direct-client rules denial, finance and absent-ingress checks. Empty RTDB
reads do not prove populated projection transport; mark it NOT EXERCISED when
appropriate. No actual hosted URL is claimed here.

## Open risks and stop conditions

- Wallet concurrent approvals can still return `[200,503]`; read-phase Aborted
  attribution is unresolved. No financial/transaction/retry behavior was changed.
- Device-binding intermittent `[503,503]` remains unresolved. The historical full
  emulator run was 15 passed/1 failed; later bounded targeted passes did not erase
  that failure. Device binding is distinct from absent public device ingress.
- PR #11 is excluded. Its device-ingress enable flag conflicts with C1's rejection
  of that flag; integration needs separate review/authorization.
- The original C1 CORS correction is integrated into the isolated uncommitted
  candidate; its original working tree remains untouched. Publication and real
  approved-origin validation remain separately gated. No CORS V2 was introduced.
- The supplied frontend tests and image recipe require actual tool/build review.
  No Flutter/Android/image success, cloud IAM/connectivity, persistence or deploy
  readiness follows from mocked backend tests.

Code review can proceed with these limitations visible. A finance-disabled
Staging-use risk disposition, publication permission and deployment permission
are separate decisions, never a waiver of failed merge checks.


## Verified offline Docker target (23 November 2026)

**APPROVED REQUIREMENTS — local packaging only.** In environments where the
builder cannot validate package HTTPS with its existing roots, use the explicit
`offline` target with independently verified wheel inputs. The existing default
`runtime` target retains frozen online uv sync; its prior UnknownIssuer failure
is not relabelled as a successful build. No root CA, TLS bypass or proxy change
is part of the offline target.

Prepare a wheelhouse outside Git for Linux amd64 / CPython 3.12 / glibc <= 2.36:

1. Export the non-dev runtime closure from the unchanged `backend/uv.lock` using
   the pinned uv 0.12.23 (`uv export --project backend --frozen --offline --no-dev --no-emit-project`).
2. Obtain exactly those compatible wheels from their official lockfile URLs
   through a pre-existing fully verified TLS channel. Check each SHA-256 against
   uv.lock, its wheel name/version/ABI, and dependency completeness. Do not copy
   an installed virtualenv, accept hash mismatches or replace package versions.
3. Include one non-editable `eazy_backend` application wheel from a trusted build.
   Verify all packaged source bytes against current `backend/src`, matching
   metadata and wheel RECORD. Its `app.lock` must contain the exact application
   pin plus `--hash=sha256:<verified-wheel-digest>`. A cached wheel is accepted
   only after this source/provenance verification, never solely from its filename.

```sh
docker build --pull=false --network=none --target offline \
  --build-context verified_wheels=/absolute/path/to/verified-wheelhouse \
  -f backend/Dockerfile -t eazy-c2c3:offline backend
```

The named context is a read-only BuildKit mount; wheels/caches are not copied
into image layers. The build rechecks application source/metadata, exports runtime
pins and hashes from its own copied uv.lock, installs with `--offline --no-index
--require-hashes --no-deps`, and runs `uv pip check`. Runtime dependencies and
application are installed into `/app/.venv`; the runtime gets only that venv.
Both targets retain the same Staging entrypoint, environment, non-root user and
PORT contract. Runtime smoke remains network-none with synthetic doubles.

**UNVERIFIED TECHNICAL ASSUMPTIONS / independent gate:** a clean CI builder needs
an approved process to produce/transport the identical reviewed wheel manifest
and current source-matching app wheel. This task creates no artifact registry or
CI pipeline. Reproducibility means rebuilding from those verified artifacts and
pinned base digests; it does not mean an arbitrary machine needs no inputs, nor
that source-to-wheel byte reproducibility or default online TLS is proven.

Keep artifact provenance, hashes, preparation commands and build/runtime logs in
the local validation report directory. Do not commit wheel binaries, private CA
material or credentials. Actual Firebase/IAM/Cloud Run, deployment, approved
Hosting/CORS domains, Android and Git publication remain separate decisions.

## Account onboarding candidate supersedes direct claim writers

24 November 2026: the user approved an independently privileged, coordinated
claims boundary for the local account-registration candidate. The earlier direct
SDK provisioning steps above describe the historical C1 workflow; **do not run
that workflow concurrently with the new onboarding writer**. Before activating
this candidate, all manual/automatic claim writers must use the same UID lock,
existing role histories/eligible roleless accounts must be reviewed, and the
ordinary API must retain read-only Auth rights. No Console/IAM/cloud action is
authorized by this note. See [account authentication](accounts/ACCOUNT_AUTHENTICATION.md)
for migration, uncertainty recovery and approval requirements.
