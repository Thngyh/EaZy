# C1 backend cloud adapters — implementation review

Status: C1 code-only implementation authorized by the user on 16 November 2026
(Asia/Kuala_Lumpur), with C0-D1–D8 approved subject to
EAZY-CLOUD-C1-HANDOFF-001. Commit, push, PR, merge, provisioning and deployment
remain separately gated. This document does not authorize C2.

Baseline: main `15037f05be3bf746e841bfebe6fafb9a3f7cad0f`.
Working branch: `feat/c1-cloud-adapters`.
PR #9/#10/#11 are not imported.

## Implemented boundaries

- Development/test remain Local, using demo projects and loopback emulators.
  Local adapters never discover cloud credentials.
- Staging explicitly selects cloud Auth, Firestore and RTDB adapters in the
  composition root. Production is unsupported.
- Staging rejects inherited emulator switches, credential-file overrides,
  Local configuration, finance/test-verifier enablement and device ingress.
  A process must run one profile; do not initialize Local SDKs in a Staging process.
- Cloud runtime ADC must resolve to the configured project and an attached
  compute/Cloud Run service-account credential matching the configured dedicated
  account. User ADC, anonymous credentials, JSON-key credentials and impersonated
  credential types are unsupported. Credentials are refreshed through the SDK;
  missing/mismatched credentials fail startup without a Local fallback.
- Auth signature/time/project validation and revoked/disabled-account checks
  use Firebase Admin. Current roles still come from Auth, not stale token claims.
- Firestore reuses the existing transaction and buffered UnitOfWork code.
  Ownership/tenancy, create preconditions and financial immutability rules remain.
- RTDB uses OAuth Authorization headers over HTTPS, the configured instance URL
  and the same bounded sequence/ETag CAS algorithm. It follows no redirects.
  No access token is placed in a URL. Projection recovery remains backed by
  Firestore pending intents; no in-memory recovery queue or background timer is added.
- Stage 4's existing emulator-only guard is unchanged. Authenticated Staging
  finance requests return SIMULATION_DISABLED before repository work, including
  discovery GETs. Preview remains non-posting. Disabled finance is not zero credit.
- Startup closes owned runtime/SDK resources even when later adapter construction fails.

## Configuration contract

No real project, database, service account or approved origin is supplied or
created by C1. C2 must explicitly configure and independently verify these values.

| Variable | Staging requirement |
| --- | --- |
| EAZY_ENV | staging |
| EAZY_USE_EMULATORS | false; must agree with the profile |
| FIREBASE_PROJECT_ID | Selected non-demo project ID |
| EAZY_STAGING_PROJECT_ID | Explicit approved-project pin, equal to FIREBASE_PROJECT_ID |
| EAZY_RTDB_PROJECT_ID | Database project association declaration, equal to that pin |
| EAZY_RTDB_URL | Exact configured Firebase HTTPS origin, no path, query, port or trailing slash |
| EAZY_RUNTIME_SERVICE_ACCOUNT | Dedicated account in the selected project's iam.gserviceaccount.com domain |
| EAZY_WEB_ORIGINS | Comma-separated exact HTTPS DNS origins, no wildcards or paths |
| EAZY_FINANCIAL_SIMULATION | false (default); true is rejected |
| EAZY_TEST_VERIFIER_UIDS | Empty (default) |
| EAZY_DEVICE_TELEMETRY_ENABLED | false (default); true is rejected |

The RTDB URL must use the Firebase database domains supported by this adapter
(firebaseio.com or a regional firebasedatabase.app origin). Its instance name is
never inferred from a project ID. C1 verifies explicit configuration consistency,
not the actual control-plane ownership of that database. C2 must verify that
the configured URL genuinely belongs to the selected project.

In Staging, FIREBASE_*_EMULATOR_HOST, FIRESTORE_EMULATOR_HOST,
DATASTORE_EMULATOR_HOST, GOOGLE_APPLICATION_CREDENTIALS and
CLOUDSDK_AUTH_CREDENTIAL_FILE_OVERRIDE must be absent, including empty bindings.
They are rejected, never silently removed. Guards are rechecked before SDK use.
The startup loader ignores the checkout's Local .env when the process explicitly
selects staging. Existing Local .env.example remains unchanged.

## API and compatibility

Local /api/v1/health retains its exact existing fields and emulator mode.
Staging returns environment=staging and firebase_mode=cloud, with its configured
project ID. Both are liveness only, not database readiness.

Flutter is unchanged. Its Local configuration and health checks still reject
cloud mode; Staging Flutter configuration/compatibility belongs to C3.

No service calculations, wallet rules, pricing policy, schema migrations,
database rules, indexes, dependency declarations or lockfiles were changed.
No public device route is introduced.

## Validation and evidence limits

Run the existing frozen Python installation, Ruff, mypy, non-emulator pytest,
repository safeguards and full Firebase emulator script from the repository root.
The new test modules cover configuration rejection, cloud SDK/HTTP contracts,
real SDK JWT cryptography with synthetic keys, Staging API finance denial and
non-posting previews. Their resource names and identities are synthetic.

These are NOT genuine Firebase Staging, IAM, network or Cloud Run tests.
Local regression evidence and cloud contract evidence must be reported separately.
Flutter, Windows contention and physical ESP32/cloud transport are not validated
by C1's backend tests.

For this environment the Local emulator subprocess uses cached verified artifacts
and inherited writable UV/XDG/Firebase cache locations. First run frozen uv sync
with the normal proxy. Then run npm run test:emulators with UV_NO_SYNC=1 and
HTTP_PROXY/HTTPS_PROXY/ALL_PROXY plus their lowercase equivalents removed only
from that test subprocess. This avoids routing local emulator administration
through the CLI's proxy dispatcher. Do not globally change networking or disable
TLS/artifact verification.

## Changed-file rationale

| File | Purpose |
| --- | --- |
| backend/src/eazy/config.py | Validate profiles, explicit target pins, CORS and forbidden ambient configuration |
| backend/src/eazy/cloud.py | Keyless runtime identity and Staging Auth/Firestore/RTDB adapters |
| backend/src/eazy/firebase_identity.py | Share token/current-role semantics while retaining explicit Local initialization |
| backend/src/eazy/management/firestore.py | Add a configuration guard hook; reuse transaction and UnitOfWork logic |
| backend/src/eazy/telemetry/rtdb.py | Parameterize authentication/instance selection; reuse Local CAS behavior |
| backend/src/eazy/main.py | Select adapters once; close owned resources on successful or partial startup |
| backend/src/eazy/api.py | Truthful Staging health response with unchanged Local response |
| backend/tests/cloud_support.py | Synthetic configuration and metadata-credential doubles |
| backend/tests/test_cloud_config.py | Configuration acceptance/rejection and Local adapter isolation |
| backend/tests/test_cloud_adapters.py | Crypto/role/revocation, runtime identity, atomic repository/replay, RTDB failure/recovery contracts |
| backend/tests/test_staging_api.py | Staging health/CORS, finance no-work/no-write denial, non-posting preview and composition contracts |
| docs/C1_CLOUD_ADAPTERS.md | Configuration, evidence boundaries, review manifest, C2 gates and rollback |

## Executed evidence

Linux x86_64; Python 3.12.14, uv 0.13.6, Node 24.22.1, Java 21.0.13,
Firebase CLI 15.34.1. Node satisfies the manifest range but differs from the
24.19.0 version pin; uv differs from CI's 0.12.23. No SDK upgrade was performed.

Before editing the baseline: 118 non-emulator tests passed (6.84 s), and the
16-test real-emulator suite passed (38.02 s). Baseline format/lint, mypy and
repository safeguards also passed.

Post-change non-emulator run: 219 passed, 16 emulator tests deselected (10.94 s).
This includes 101 added configuration/contract cases. Format/lint, strict mypy
(36 source files) and repository safeguards pass.

Full real-emulator run after the main changes: 16 passed (34.21 s).
A repeat after the final Local error-message compatibility adjustment returned
15 passed / 1 failed (33.47 s). The unchanged
test_real_auth_concurrent_transfers_approvals_and_reconciliation expected two
simultaneous approval responses [200, 200] but observed [200, 503]. Emulator logs
contain transaction lock timeouts; the precise cause of that response has not
been conclusively attributed. Do not classify this run as passing or claim that
the historical Windows issue is fixed.

A bounded comparison alternated three targeted runs on the untouched baseline
source and three on C1, using the same emulator instance and locked dependencies.
All six passed. The baseline was a disposable git-archive source directory,
not a new Git checkout/worktree; import paths were verified. No assertions or
retry behavior were changed. This establishes intermittent behavior, not a fix
or proof that the failure is pre-existing. C1-specific attribution remains
unconfirmed, and emulator-suite repeatability remains an acceptance limitation.

Commands from the repository root (U means uv run --project backend --frozen):

```text
uv sync --project backend --frozen
U ruff format --check backend simulator scripts/check_repository.py
U ruff check backend simulator scripts/check_repository.py
U mypy --config-file backend/pyproject.toml backend/src simulator
U pytest -c backend/pyproject.toml backend/tests -m 'not emulator'
python3 scripts/check_repository.py
git diff --check
npm run test:emulators  (subprocess-only proxy/cache settings described above)
```

During development two initial projection contract tests failed because the
HTTP double returned an empty body instead of RTDB's JSON null for an absent
node. The double was corrected and both passed; no assertions were weakened.
New-code formatting/type-check findings were corrected before final validation.
Existing dependency deprecation/query-style warnings remain, with no disabled tests.

## Targeted CORS follow-up — 17 November 2026

The user separately authorized this narrow validator correction, regression tests
and review-document update. Wallet/transaction behavior and all publication,
provisioning and deployment gates remain outside this change.

The URL parser returns empty components for explicit empty query/fragment
delimiters and an empty port. The previous truthiness checks therefore accepted
https://staging.example.test?, https://staging.example.test# and
https://staging.example.test:. Those exact strings fail to match the canonical
browser origin and can cause preflight HTTP 400.

The Staging branch now rejects raw query/fragment delimiters and a netloc ending
in a colon. It does not normalize them into another allowed origin. The Local
branch, exact HTTPS allowlist and other environment guards remain unchanged.

Three parameterized regressions exercise the actual startup configuration loader
and composition-root entry, plus direct Settings construction. Each requires
rejection before any Local/cloud adapter constructor is called. All three failed
before the correction and passed afterward. Existing valid Staging preflight,
HTTP/localhost rejection, mixed-profile and Local foundation cases remain.

Validation on the uncommitted C1 tree: 222 non-emulator tests passed (7.33 s),
16 emulator tests deselected; focused config/API/foundation run: 107 passed.
Ruff format/lint, mypy and repository safeguards passed. Cloud configuration/API
checks use synthetic doubles; they are not genuine Staging execution.

The prior stabilization evidence remains: baseline targeted runs 6 passed / 2
failed, C1 7 passed / 1 failed, with the same Aborted lock-timeout mapped to
DATABASE_UNAVAILABLE, retryable=true, HTTP 503. These bounded counts are not
failure-rate estimates. The precise failing RPC phase was not established there.
The older full-suite 15-pass/1-fail outcome is retained above, not relabelled.

This follow-up does not change wallet code, the expected concurrent [200, 200]
responses, SDK retry limits, transaction semantics, dependencies, rules or Flutter.
A small temporary diagnostic probe observes existing emulator tests and, only
after an actual matching approval incident, can retry the original idempotency
key and inspect committed wallet/ledger evidence. Its original failing test
outcome remains a failure even when the subsequent diagnostic replay succeeds.

Fresh emulator evidence: the full 16-test suite passed (26.94 s). The first
additional targeted concurrency run failed (5.18 s), with concurrent approval
responses [503, 200]. The probe then stopped; no further targeted runs were needed.
The original assertion was retained and the diagnostic command exited nonzero.

The failed response was DATABASE_UNAVAILABLE, retryable=true, caused by SDK
Aborted / Transaction lock timeout. The captured traceback for this incident
shows WalletService.decide's callback reading financialDecisions (service.py,
line 410), through FirestoreUnitOfWork.get and batch_get_documents, inside
the SDK's _pre_commit. That read-phase abort is outside the SDK loop's inner
commit-only Aborted catch. This identifies the failing RPC phase in this capture;
it does not establish the precise phase of every historical incident.

After both original requests completed, while the original fixtures were still
alive, the probe retried the original decision body/idempotency key through the
unchanged approval endpoint. The retry returned 200 with the winner's transaction
ID. Direct emulator inspection before and after found exactly one top-up credit
of 10,000 sen, one ledger transaction with signed-entry sum zero, and one history
projection. The ledger, wallet and operation records were unchanged by replay.
This is genuine Local emulator evidence for one observed incident, not a claim
of universal financial correctness or genuine Staging validation.

Sanitized correlation IDs: failed approval 3f4875f440bf4dd7a05289c8bdc47c68;
successful concurrent peer 89fb647268de490fab8e32bf22997ba1;
same-key retry db62e0ee227a478381a577cbac20c545. No credentials, raw request body,
idempotency key or account identity is included in the evidence artifact.

Disposition: C1 is ready for separately authorized Draft PR review with the
pre-existing concurrency acceptance risk disclosed. Do not call the concurrency
test fixed or silently waive its [200, 200] expectation. Hold merge pending an
explicit risk disposition or a separately approved focused correction.
Track read-phase transaction-abort handling as an independent review item;
any future proposal must retain fresh scope checks, atomicity, stable operation
identity and replay/ledger reconciliation tests. No retry or wallet correction
was made in this CORS patch. C2 remains separately gated below.

## C2 prerequisites and rollback

Before any separately authorized cloud execution, settle project ownership and
resource locations, billing/budget approval, least-privilege runtime/deployment
IAM, controlled Auth role provisioning, exact CORS origins, SDK egress,
database ownership, indexes, retention/backup, recovery operations and rollback.
Cloud Run HTTP/container settings remain C2 work. Deny-all client rules must
remain, and privileged SDK access requires IAM review because it bypasses rules.

Run real signed-token negative cases, current-role/tenancy revocation,
transaction/replay tests, RTDB CAS/outage recovery and financial no-write tests
against isolated Staging. Define durable recovery invocation independent of
request lifetime before claiming unattended operation. Linux passes do not
resolve the historical Windows contention question.

Code/config rollback restores the prior compatible adapter composition and
Local configuration. Preserve and review the complete C1 diff, including new files,
before discarding only C1 changes; preserve unrelated user work. A later deployed
revision rollback requires separate authorization. Do not delete databases,
rewrite ledgers, import emulator exports or erase pending projection evidence.
