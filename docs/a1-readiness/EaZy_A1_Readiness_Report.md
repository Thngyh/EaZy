# EaZy A1 Readiness Report and Future Operations Approval Sheet

**A1 ARCHITECTURE: FINALIZED FOR REVIEW. LOCAL APPLICATION WHEEL / OFFLINE CONTAINER: PASS. OVERALL CLOUD READINESS: PARTIAL — LIVE PUBLIC DEPLOYMENT BLOCKED.**

Prepared 2026-11-23 18:13 +08. This is the consolidated A1 report, exact future-operation specification and human console-action list. It builds on the existing Cloud Staging Preparation and Approval Pack, preserved at `/workspace/EaZy-staging-preparation/docs/staging-preparation/EaZy_Cloud_Staging_Preparation_and_Approval_Pack.md`. That preparation file is not changed or treated as an executable release instruction.

The user has selected **A1: Public Cloud Run with Direct HTTPS API**. Do not re-ask A/B architecture choice. The selection fixes the intended request architecture; it does **not** authorize opening a real public service, creating a project, linking Billing/Blaze, issuing accounts/claims/IAM, publishing an image or deploying. Every future action below remains **NOT APPROVED**.

## 1. Result, fixed decisions and blockers

Fixed: NEW independent Firebase/GCP Staging project; preferred `asia-southeast1`; RM30/month planning target, not an enforceable cap; Flutter Web and future Flutter Android share this FastAPI backend; Firebase Auth/current Owner/Tenant/current property-tenancy scope mandatory; finance simulation, device ingestion, physical control and AI execution disabled. No Production/FYP1/Local project reuse.

Completed now:

- Fresh PR/CI/source verification and isolated local worktree, with all five pre-existing worktrees preserved.
- A1-specific platform/application authorization, browser/native compatibility, CORS, security headers, logging, request-limit and cost review.
- New application wheel matching all 33 current backend Python source files, including the exact approved Wallet P1 change; 46 runtime dependency wheels reverified against unchanged lock hashes.
- Offline Docker build and actual isolated container checks, with non-root execution, two ports, seven startup negatives, exact installed source/dependencies, HTTP Auth/feature/CORS checks and public-route/header observations.
- 463 backend non-emulator tests and 77 Flutter tests: 75 unchanged existing tests plus two temporary A1 shared-backend probes. No repository source/test/lock changes.
- Updated A1 IAM/cost matrices, explicit unresolved external evidence, one operation sheet and a console checklist.

**Remaining release blockers:** actual project/owner/URLs/identifiers and financial consent absent; current official pricing/permissions/region material inaccessible; exact public invocation mechanism/org policy and effective IAM unverified; public API abuse controls, protected no-store/header policy and docs exposure need a concrete approved security disposition or separately authorized hardening; clean portable artifact supply/registry publication/scan and all real cloud UAT still pending. Local source-matching image availability removes the stale-wheel blocker, not these release gates.

## 2. Fresh provenance and unchanged Draft PRs

| Item | Exact head / relationship | Fresh evidence |
| --- | --- | --- |
| [PR #13](https://github.com/Thngyh/EaZy/pull/13) | `b6e67dea18b014e2e702a56fd939c33260067a4b`; base main `15037f05be3bf746e841bfebe6fafb9a3f7cad0f` | Draft/open; 31-file full integrated diff |
| [PR #14](https://github.com/Thngyh/EaZy/pull/14) | `236a441236bc0ab2d63874f1ef5087dcb811d241`; base #13 branch at above head | Draft/open; 15-file UI/report diff |
| A1 reviewed composition | #14 head contains #13 ancestry and Wallet P1 correction | Source is this stacked composition, not main alone |
| A1 local worktree / branch | `/workspace/EaZy-a1-readiness`; `docs/a1-staging-readiness-20261123` at #14 head | New report only; no stage/commit/push/PR update |

- PR #13: [workflow 45133659669](https://github.com/Thngyh/EaZy/actions/runs/45133659669), attempt 1, exact head `b6e67dea18b014e2e702a56fd939c33260067a4b`, conclusion **success**; windows-timezone=success, foundation=success.
- PR #14: [workflow 45133717111](https://github.com/Thngyh/EaZy/actions/runs/45133717111), attempt 1, exact head `236a441236bc0ab2d63874f1ef5087dcb811d241`, conclusion **success**; foundation=success, windows-timezone=success.

These are freshly re-read existing exact-head CI job/step conclusions, not newly triggered workflows. Windows, full emulator, Flutter analysis/tests/Web and conditional Android steps are green in metadata. No raw workflow logs/JUnit/APK were fetched in this task; do not turn a conditional Android step into independently verified APK/device E2E evidence. Fresh local Flutter count is independently 77 as detailed below.

## 3. Final A1 request architecture

```mermaid
flowchart LR
  W[Flutter Web: approved Hosting HTTPS origin] -->|Sign in| A[Firebase Auth]
  N[Future Flutter Android] -->|Sign in: same project, Android app registration| A
  W -->|Direct absolute HTTPS /api/v1; Firebase bearer| R[Public Cloud Run platform entry]
  N -->|Same HTTPS /api/v1; same API contract| R
  R --> H[FastAPI public liveness and reviewed docs policy]
  R --> P[Protected routes: verify Firebase token/current user/current role]
  P --> S[Transactional current ownership/tenancy authorization]
  S --> D[Firestore Native via dedicated keyless runtime SA]
  S --> T[RTDB read only when approved observation exists]
  W -. Direct database access denied .-> D
  W -. Direct database access denied .-> T
```

A1 uses a direct absolute API URL such as the **placeholder** `https://PENDING_APPROVED_RUN_HOST/api/v1`. No same-origin Hosting API rewrite, identity gateway, IAP, proxy or separate mobile backend is introduced. Hosting serves only the Web SPA. Both clients use the same project pin and API base; their actual Firebase app IDs are platform-specific. Region `asia-southeast1` applies to approved regional products after actual UI/support verification; Hosting's CDN is global, not a Singapore regional database.

**Two authorization layers:** making Run platform invocation public removes the requirement for a Cloud Run Invoker identity token; it does not authenticate any Firebase user or authorize any business record. Every protected FastAPI request still validates the Firebase ID token/project/time/revocation, reads current user/current role and authorizes current scope inside the sensitive data transaction. Firebase tokens cannot satisfy a still-private Run IAM gate just because they are bearer tokens. Public invocation must be an explicit, separately approved service-level cloud operation; no such operation occurs here.

The current runtime uses attached Compute/Run credential type, exact project and dedicated same-project service-account email. WIF/short-lived CI identity may be used by a future deployer outside the app, but the application must not receive JSON keys/user ADC/impersonated credential-file overrides. Client Firestore/RTDB rules remain deny-all; server libraries bypass client rules and require independently reviewed IAM. IAM does not replace row/property/tenancy enforcement.

Liveness is **GET `/api/v1/health`**, not a root `/health`. It returns status/environment/firebase_mode/project_id, not DB readiness. Client verifies this contract before each authenticated API request, with no bearer on the health call. Correct echoed project fields are not cryptographic proof of a trustworthy endpoint: the configured destination, TLS and project ownership still require operator verification. Current backend role/scope checks remain authoritative even if UI state is stale. The fresh local OpenAPI inventory contains 52 API operations: 51 declare HTTPBearer security and only `/api/v1/health` omits it. Framework docs/schema are outside that business inventory. Schema declaration supports the source review; it is not independent proof of live role/scope or IAM enforcement.

No new real Auth users, test claims, financial postings, hardware readings, device credentials, power commands or cloud resources were generated. Empty monitoring/RTDB is not populated live-feed evidence. Logical Device Binding API/catalog is distinct from disabled public ingestion; its historical concurrency issue remains OPEN.

## 4. Web and future Android compatibility

| Contract | Web | Android | Readiness evidence / limit |
| --- | --- | --- | --- |
| Common backend | Approved absolute HTTPS `/api/v1`, absent port or 443 | Same base/path/port restrictions | Actual environment/API code and two new temporary shared-backend probes pass |
| Firebase registration | Actual `:web:` app ID required | Actual `:android:` app ID required | Bootstrap rejects platform mismatch before initialization; actual registrations PENDING |
| Auth/role | Firebase ID token; backend current role/scope | Same bearer and backend checks | Does not use role selector, UID header trust or third app role |
| Session persistence | Web uses Persistence.NONE | SDK's normal Android persistence | Signout/revocation and real mobile behavior require live UAT |
| Destination guard | Health/cloud/project check before token; redirects disabled | Same ApiClient checks | Wrong/missing pins, wrong project, redirects/HTTP/non443 rejected in existing tests |
| Database wiring | Staging initializes Auth, no Local DB hooks | Same; no emulator hooks | Synthetic bootstrap tests verify calls; no real Firebase initialization in this task |
| CORS | Browser must use exact approved Hosting Origin | Native HTTP is not protected by browser CORS | No origin-as-identity policy; Firebase Auth/current scope required for both |
| Network | Hosting HTTPS → direct Run HTTPS | Main manifest has INTERNET; no new main cleartext exception | Debug Local network templates are not Staging allowance; real device TLS/E2E not run |
| Finance/control | UI and API gates remain disabled | Same environment/client gate | Finance blocked before client token/network in contract probes; backend finance 403 with valid synthetic identity |

The existing examples for Web/Android intentionally contain blank/invalid real app settings and are not a deployment config. Actual project ID, sender/project number, API key, app IDs, auth domain and service URL must be supplied from the approved new project, never fabricated. Firebase Web identifiers are client-visible configuration, not server keys, but their restrictions and project association still need verification. Android app package/provider/signing settings must be reviewed before future device testing; current debug/CI builds are not release signing or phone E2E certification.

Fresh Flutter execution used an isolated copy of all 59 app files. `flutter pub get --offline --enforce-lockfile` used cached pinned packages; 59 original file bytes and lockfile match after the run. All **75 existing tests plus two temporary Web/Android A1 probes = 77 passed**. The added probes each confirm same HTTPS host/path, platform-correct Auth bootstrap with no emulator, health before Firebase bearer, redirect disabled, `/me` decoding, and finance rejection before extra token/network calls. They use synthetic HTTP/Auth SDK boundaries; no real sign-in, browser Hosting access or Android hardware was exercised. The temporary probes are evidence artifacts, not changes to repository tests.

## 5. Public API security review — current versus required release posture

The following observations come from actual installed source and HTTP inside a network-none container with **synthetic Firebase/identity/repository boundaries**. They are not observations of a live Google edge, genuine Firebase IAM or a public internet endpoint.

| Area | Current verified behavior / observation | A1 release policy / remaining action |
| --- | --- | --- |
| Protected API identity | Anonymous `/api/v1/me` 401; valid synthetic Owner/Tenant accepted; source uses real Firebase verifier/current user outside harness | Real signed-token, disabled/revoked/wrong-project and role-negative UAT mandatory; no auth-policy relaxation |
| Current scope | Existing code enforces transactional ownership/active tenancy; UI ScopeGuard discards denied/late state | Same-token revocation, deep-link/Back and in-flight browser tests on real Staging before acceptance |
| Public entry/invocation | No Cloud Run service or policy exists in this task | Per-service anonymous platform invocation requires explicit release approval; verify current public-access mechanism/org policy first |
| Public surface | `/api/v1/health`, `/docs`, `/redoc`, `/openapi.json` each returned 200 without identity in the installed local app | Preserve minimal unauthenticated liveness; decide docs/schema exposure. Recommendation: disable or separately restrict interactive/schema routes before public release, via a separately authorized change; no existing config flag is claimed |
| CORS | Exact allowed preflight 200 with exact origin; unlisted preflight 400 without allow-origin; allowed credentials false; GET/POST/PATCH, Authorization/Content-Type | Exact real Hosting origin(s), no wildcard. Source permits some explicit non443 origin ports; operator spec uses canonical HTTPS/443. Native Android needs no CORS exception |
| CORS vs auth | Allowed Origin without identity still 401; unlisted Origin + valid synthetic identity returns 200 but no allow-origin on raw HTTP | Expected CORS behavior, not a demonstrated authorization bypass. Direct clients ignore browser CORS, so Auth/scope cannot depend on Origin |
| Protected response caching | App middleware does not set explicit private/no-store policy; local health and API observations have no Cache-Control | Before public use, approve API JSON/error `Cache-Control: no-store` (private where applicable), health no-store and cache/Vary behavior. Hosting headers cannot set direct Run response headers; source hardening needs separate approval |
| Other security headers | Local app lacks X-Content-Type-Options, Referrer-Policy, CSP and HSTS in probe | Propose nosniff, suitable referrer policy; real HTTPS/edge HSTS reviewed with domain owner; Web CSP on Hosting tested against Flutter renderer/Auth. JSON API and docs/Web HTML need different treatment. Do not assume these headers are absent at Google's actual edge or apply untested blanket CSP |
| General abuse controls | No general distributed API/per-IP/anonymous limiter or established gateway/WAF | Approve concrete per-identity/anonymous request, body, timeout and abuse controls; no public endpoint until security owner accepts the mechanism and residual cost risk |
| Join attempts | Source uses Firestore `joinAttempts`, at most 5 attempts/account/10 minutes | This is persistent per-account join policy, not global or per-IP anti-abuse; do not describe it as universal protection |
| Input/request limits | Pydantic bounds, strict versions/IDs/bools, field sizes and bounded pagination; no explicit app-wide byte limit/overall Uvicorn concurrency limit configured | Verify platform request limits and set approved body/concurrency/time budgets where supported; byte/CPU parse cost exists before field rejection |
| Retry/deadline | Wallet P1 shares total five callbacks per repository.run; legitimate 503 remains; client send/read bounds 10s, SDK calls/retries can outlast a request | Measure cold start and transaction latency; no blanket HTTP retry of mutations, no suppression of 503, no current retry/dependency change. Management create after timeout can be ambiguous |
| Logs | App JSON formatter allowlists time/level/event/request_id/method/route/status; Uvicorn access log disabled | App log fields do not establish platform/gateway log redaction. Review actual platform request URLs/query, retention, access and costs; never log tokens/passwords/claims bodies/keys |
| Financial/device/physical | Finance startup enablement rejected; authenticated wallet GET 403; device telemetry POST absent/404; feature flags false | No finance, Auto Transfer, billing worker, public ingestion, physical command, AI inference or live-control success claim |

These are concrete **pre-public-release gaps**, not permission to edit unrelated source. This task has not added headers, disabled docs, installed rate limiting or changed API semantics. Public-exposure readiness is BLOCKED until the corresponding security policy is approved and implemented/validated, or a named reviewer provides an explicit acceptable alternative. Selecting A1 does not waive that gate.

### 5.1 Target operational controls — proposals, not applied values

Propose request-based Run billing, min instances 0/max instances 1, initial review inputs 1 vCPU/512 MiB/concurrency 8/request timeout 30s. Actual values require measured resident memory/startup/deadline/load and current product support/cost verification. No setting was applied; 30s is not a proven match for the 10s client transport or Firestore retry envelope. Max1/min0 are not an enforceable monetary cap, can have revision/burst semantics and do not limit all storage/egress/log/Firestore costs. General throttling and bounds are not implemented by those numbers.

No extra load balancer/Cloud Armor/IAP/second backend is included in A1 by default. If public-abuse control requires an edge component, its architecture/cost/identity impact needs a separate design decision rather than silently changing A1. A client-visible Firebase API key is not an API-abuse credential or authorization policy. Alerts can lag and do not stop charges. Named operator, expiry, withdrawal procedure, log policy and response-to-abuse owner must be set before exposure.

## 6. Trusted current-source wheel and offline image — PASS locally

| Artifact/input | Exact value |
| --- | --- |
| Source | UI composition `236a441236bc0ab2d63874f1ef5087dcb811d241`, Wallet fix `b6e67dea18b014e2e702a56fd939c33260067a4b` |
| Application wheel | `eazy_backend-0.1.0-py3-none-any.whl` |
| New wheel SHA-256 | `218c058eb8a5ddf3679453ded2135ed1598d818f45b3bdf68bb1a9460e4a1812` |
| Wallet source SHA-256 in archive and installed image | `ee92b2c3124762a19343480b40078173b7eaf2c0b5874c7272d14bc34fcc52c8` |
| Source coverage | All 33 eazy Python files exact; exact packaged file set and no pth/entry-point injection |
| Wheel metadata/integrity | Name/version/Requires-Dist equal unchanged pyproject; purelib py3-none-any; RECORD covers entire archive, hashes/lengths verified |
| Build backend | Existing Hatchling 1.33.0 cache plus five dependencies; each RECORD/file manifest reverified against prior trusted cache evidence; no new download/version change |
| Runtime closure | 46 dependency wheels freshly match current unchanged uv.lock SHA values; one new app wheel = 47 installed packages |
| Local image tag | `eazy-a1:wallet-p1-reviewed` |
| Local image ID | `sha256:9f528a283fae644b78661ca3c220a95ada30ba123f40c33120ab8b5344bc74c6` |
| Local image size / platform | 184567569 bytes; Linux amd64 |
| Registry RepoDigests | none — no publication; local image config ID is not an Artifact Registry manifest digest |
| Runtime identity/command | UID/GID 65532:65532; `/app/.venv`; `python -m eazy.staging_runtime`; no reload |

The old wheel's filename/version are the same; **hash/source bytes**, not that filename, distinguish this corrected artifact. Prior stale application wheel SHA was `3bd92df1941f59ec69d0e0c25cc018913175d75710a1b220ca21ad5f3b92bf4c`; it was not reused for the application. No project version/dependency/lockfile was bumped. Local artifact paths: `/tmp/eazy-a1-readiness/application-wheel/` and `/tmp/eazy-a1-readiness/verified-artifacts/`; manifests carry every wheel's SHA and source provenance.

| Cached canonical base | Local observed repository digest |
| --- | --- |
| `python:3.12.14-slim-bookworm` | `python@sha256:392307d22300de8b5986851a12d9176dfc0fc073e65bf6523ebd7dcbeb23564e` |
| `ghcr.io/astral-sh/uv:0.12.23` | `ghcr.io/astral-sh/uv@sha256:61d393e44e249f2e4b526b6c7ddcecce245946826e608e11c93ad4f5bba55b21` |

The unchanged Dockerfile pins version tags, not digest syntax. These base digests are observed cached input evidence, not a current upstream pull/attestation. A future digest-pin recipe change needs separate approval. Offline build used the current unchanged Dockerfile and:

```sh
# ACTUALLY EXECUTED LOCALLY; not a cloud deployment or registry push:
docker --host=unix:///var/run/docker.sock build --pull=false --network=none \
  --target offline --build-context verified_wheels=/tmp/eazy-a1-readiness/verified-artifacts \
  -f backend/Dockerfile -t eazy-a1:wallet-p1-reviewed backend
```

The named wheel context is read-only inside the build. The build rechecked app source, used frozen locked hash-checked offline/no-index installation, and `uv pip check` confirmed all 47 packages compatible. Only the virtualenv is copied into runtime. Installed-source/import/package audit passed; build tools/wheelhouse/source checkout and credential-like files are absent from runtime. Bundled certificate files match those of the locked wheels, and OS CA bundle/fingerprint-set hashes match the canonical Python base. No trust/CA/proxy/lock/package-source change was made. Default online TLS/UnknownIssuer history is not relabeled as a successful online build.

Runtime checks used `--network=none --read-only --cap-drop=ALL --security-opt=no-new-privileges:true --pull=never`, no host port publishing, no real credentials, one read-only synthetic harness mount. A root-only **filesystem inspection** checked root-owned cache path absence without starting the app; actual installed-app audit and HTTP processes ran as 65532. Startup negatives execute the actual entrypoint; positive HTTP exercises the actual installed runtime/HTTP stack with cloud SDK/identity/repository boundaries replaced by explicit doubles. No assertion of real metadata ADC, IAM, Firebase or Cloud Run health follows.

| Local container check | Actual result |
| --- | --- |
| Source/package/import/filesystem and base CA audits | PASS |
| Missing Staging config / Local profile / invalid PORT | Expected sanitized exit 2 for each |
| Finance enablement / credential-file override | Expected sanitized exit 2 for each |
| Raw ASCII control / Unicode whitespace CORS inputs | Expected sanitized exit 2 for each |
| Default PORT 8080 / injected PORT 9123 | PASS; listens 0.0.0.0 internally, non-root, no host ports |
| Health / anonymous /me / synthetic Owner/Tenant | 200 / 401 / expected roles |
| Disabled finance / absent telemetry ingress | 403 SIMULATION_DISABLED / 404 |
| Allowed / unlisted preflight | 200 exact Origin / 400 no allow-origin |
| Docs/schema/headers and CORS-vs-auth observations | Completed, current gaps recorded in section 5 |
| Cleanup | All task image containers stopped/removed; no lingering task container |

There are 14 distinct completed runtime/audit cases (15 PASS records because default HTTP was repeated when resuming the extra probe). The first combined validation exited 1 only because the newly written extra probe was host-readable mode 0600 and the non-root container could not read it; default HTTP and seven negatives had already passed. Only that non-secret temporary probe's mode became 0644; the app/image/tests/security boundaries were unchanged. Initial failure/logs are preserved. Completion resumed the two HTTP/PORT/public-observation cases without rebuilding the image or repeating all earlier negatives. An initial Flutter-copy launch also failed before any process started because its target cwd did not yet exist; creation was repeated from an existing temporary directory, then tests ran once. Docker stop's legacy `--time` deprecation warning and the existing Starlette/httpx warning are recorded.

No image push, registry creation, vulnerability scan or portable clean CI build pipeline was executed. Supply review still needs an approved transport/build context, platform/license/vulnerability review and registry publication approval. Local source equivalence is proven; byte-identical wheel reproducibility across clean independent machines is not claimed.

## 7. IAM review updated for A1 — grant-ready permissions remain BLOCKED

Current official documentation access was attempted again on 23 November 2026 via existing networking: Firebase Hosting/Run documentation, Cloud Run pricing and public-authentication documentation each failed with ProxyError. Displayed currency, role catalog and current API/console settings were NOT OBSERVED. Same-host IAM references are retained as **UNVERIFIED**, not silently marked reviewed. Source-verified SDK method usage is not verified cloud permission availability.

| Principal / resource | Required capability for A1 | Permission/role candidate, NOT a grant prescription | Evidence/approval before any grant |
| --- | --- | --- | --- |
| Browser/Web/Android | Firebase user authentication and protected API invocation | No server IAM; no Firestore/RTDB client read/write; public Run platform entry is separate | Real Auth tokens/current scope and deny-all client rule tests |
| Public callers → exactly named Run service | Anonymous **platform** invocation only, not app-record authorization | Candidate service-scoped `roles/run.invoker` to `allUsers` if current policy-supported method is chosen; alternative supported Invoker-IAM-check setting must be verified explicitly | Official public invocation guidance + org constraints + user public-exposure approval; never project-wide broad grants |
| Runtime dedicated attached SA → Auth | Verify/revocation check and current `get_user` lookup | Candidate `firebaseauth.users.get`; role/custom scope needs current catalog review; no create/update/delete/claims write | Method-level real lookup and denied mutation evidence; runtime/claims admin separated |
| Runtime SA → Firestore Native | Document get/query and atomic management create/update, transaction begin/rollback | Candidates `datastore.entities.get/list/create/update` and necessary database/transaction metadata operations; candidate datastore.user is broader and not automatically minimum | Current method/role/condition support and effective data-plane allow/deny tests; no Rules/index/schema administration by default |
| Runtime SA → RTDB | Approved projection GET only when accepted reading exists | Current REST/OAuth read capability unresolved; Viewer/instance.get role names do not prove data access under deny-all rules | Official REST/IAM verification and separately approved real read probe; no writer/recovery role just because shared class has advance() |
| Human deployer | Approved Run revision/config and Hosting/rules/index release, image selection | Narrow service/repository/site capabilities; `iam.serviceAccounts.actAs` only dedicated runtime SA; exact deploy method list pending | No Owner/Editor shortcut; exact identity/resource and current role definitions |
| Image publisher / future CI | Upload exact reviewed image to approved repo | Candidate Artifact Registry upload/write capabilities only that repository; reader role to actual image-pull principal as documented | Provenance + repository scope + separate publish/cost approval |
| Claims/test-user operator | Controlled account provisioning, exact eazy_role assignment, offboarding | Candidate users.create/get/update, isolated due to broad user-update authority; no runtime claim mutation | Named human, UID/project/person consent, claim readback and audit; no passwords/tokens in chat/report |
| Human Billing/project owner | Project/billing lifecycle, eligibility/currency and alerts | Current project creation and billing-assignment permissions individually reviewed | Separate charge/Blaze/project approvals; no runtime billing privileges |
| Future deploy CI identity | Keyless short-lived OIDC/WIF under exact repo/workflow/ref trust | Federation and optional deployer impersonation + minimum deploy scope; not app runtime credential substitution | New pipeline/permissions not present in validation workflow; separate review |
| Google/Firebase service agents | Managed image pull/service operations as documented | Actual service-agent identities and mandatory roles PENDING project number/current official guidance | Do not invent emails, grant broad defaults or assume runtime SA is the pull principal |

IAM data/control plane and client Rules are separate. A privileged server identity may access all permitted DB resources; do not claim tenant-row restrictions are automatically enforced by IAM. Runtime Auth-only reading must not become claims/user creation. OAuth scopes in code do not grant IAM privileges. No grants, policy changes, service-account creation, org-policy change or real permission probes occurred. Exact resource-scoped effective permissions remain a blocking operator input.

## 8. A1 RM30 cost-readiness assessment — INDETERMINATE

A1 removes the unselected gateway's fixed component from the baseline estimate; it does not make anonymous traffic, storage, logs or Auth free. Current official rates/currency/allowances/tax/FX are unverified due to network blocks. All money totals remain formulas. RM30 is a planning objective, not a claim of actual cost, an enforced cap, a billing authorization or a guarantee. No current billing account/usage was queried.

Source-derived request multiplier: monitoring refreshes live and usage every 10 seconds; each protected request first sends health. Normally 4 offered Run requests/cycle, before CORS preflight, pagination, Auth lookups, retries and initial workspace reads. Native Android skips browser preflight but shares the health multiplier. Current revocation/current-role SDK lookups may add multiple user-record calls per protected request; actual operations/latency must be measured in approved UAT. When no accepted reading exists, live() may not call RTDB at all; empty UI does not certify RTDB permission or feed cost.

| Hypothetical scenario | Usage assumptions (30-day planning month) | Offered HTTP and datastore inputs | Monetary conclusion |
| --- | --- | --- | --- |
| Idle/unavailable | 0 active users, no probe; retained Firestore 10 MiB, RTDB1 MiB, Hosting20 MiB, registry0.5 GiB | 0 app requests; optional one probe/min would add 43,200/month; retained resources can cost | PENDING rates; not automatically zero |
| Small FYP demo | 10 active days, 10 DAU, 15 min monitoring/user/day; 100 protected management actions/day | 9,000 polling cycles×4 +1,000×2 =38,000 requests; assume10 docs/protected call→190,000 reads; 50 mutations/day×10×4 docs→2,000 writes; ~74.22 MiB API egress at2KiB/request | Cannot verify RM30 feasibility without SKU/allowance/FX |
| Adverse traffic/loop | 30 days,100 DAU,60 min monitoring/day;1,000 protected management/day;100,000 raw anonymous requests/day | 7,380,000 offered requests; 2,190,000 protected×10docs→21,900,000 reads; up to120,000 writes if assumed mutations admitted; ~14.08 GiB API egress at2KiB/request | High risk of exceeding a tiny target; admission/rejections and cost unknown |

These are hypothetical inputs, not measured usage or failure-rate estimates. A1-public callers can generate CPU/log costs without Firebase data access. For sensitivity only,0.2 active-instance sec/request at effective concurrency1 gives7,600s demo/1,476,000s adverse, plus startup/idle; at proposed1vCPU/0.5GiB this is7,600/1,476,000vCPU-s and3,800/738,000GiB-s if admitted. Not a benchmark or billing upper bound. Approx1KiB app log/request gives37.11MiB/7.04GiB, before platform logs and retention. Shared concurrency, over-limit requests, platform granularity, quotas and multiple revisions alter billing.

| Service | Region / volume to price | Dated official unit price/currency | Source-currency formula / missing inputs |
| --- | --- | --- | --- |
| Run compute/requests | Preferred Singapore; admitted vCPU-s C, GiB-s M, N requests, startup/idle | PENDING; Cloud Run pricing | `(C-Fc)+*pCPU + (M-Fm)+*pMem + (N-Fn)+/1e6*pReq + startup/idle`; billing model/allowance/rounding |
| Run network | Destination-specific GB; colocated DB and internet egress | PENDING; Run/VPC pricing | `sum(GBdest*pEgressDest)` minus only verified exemptions; no assumed free double-hop |
| Firestore | Reads/writes/index-entry reads, average data/index storage, backups/PITR | PENDING; Firestore pricing | `R/1e5*pRead + W/1e5*pWrite + storedGiB*pStore + backup/restore`; empty queries/retries/transaction overhead |
| RTDB | Storage/download/overhead/connections | PENDING; RTDB billing | `storedGB*pDBstore + downGB*pDBdown + verified tier terms`; read-only/no ingress is not unlimited/free |
| Hosting global CDN | Stored bytes and delivered Web bundles/releases | PENDING; Hosting pricing | `storage*pHstore + bandwidth*pHbw`; demo example200 visits×10MiB=2,000MiB; adverse30,000×10MiB=300,000MiB |
| Artifact Registry | Compressed retained GiB, repo/egress/optional scans | PENDING; Registry pricing | `GiBmonth*pAR + egress/scan`; local image184,567,569 uncompressed bytes is not exact registry billed size |
| Optional build service | Explicitly approved tier/region/minutes, storage/log/egress | PENDING; Build pricing | `minutes*pBuild + artifacts/logs`; no build API/pipeline enabled here |
| Logging | Ingest/retained GiB, platform request logs, metrics | PENDING; Logging pricing | `ingest*pLog + retention/metric terms`; sampling/exclusions/retention not configured |
| Auth | Provider/MAU/lookup/quotas/plan and optional feature tiers | PENDING; Firebase/Identity Platform pricing | Verified tier/operation charges only; no SMS/MFA/upgrade assumed |
| Backup/retained rollback | Retained GiB, exports/PITR/restore and region egress | PENDING; Firestore/Storage pricing | `retention*pBackup + restore/export`; shutdown does not erase retained-resource charges |

`(x)+=max(x,0)`, `F` allowances are zero in a conservative model until verified remaining eligibility/account sharing is known. `Total_RM=X*Total_verified_source_currency` only after dated official prices, actual account currency, taxes and dated cited FX. **No price currency/FX was observed; no numerical RM invoice estimate is asserted.** Firestore storage sensitivities in the earlier pack use index factor2 as total stored bytes twice primary bytes; actual index size/price must be measured.

Future project-only alert plan:50/80/100% of RM30=RM15/RM24/RM30 planning thresholds, notification owner PENDING. Use actual supported billing currency (`30/X_account` budget if necessary), billing period and verified conversion; do not assume MYR input is supported. Ordinary budgets/alerts do not stop charges and can lag. Proposed min0/max1, quotas/throttling where supported, log retention/exclusions, demo expiry and manual access withdrawal all need explicit review. Disabling Billing can disrupt services/data and is not an automatic safe cost cap. No Billing, alert, budget-kill function, payment method or trial was activated.

**RM30 PLAN: INDETERMINATE. Adverse/public-abuse sensitivity: HIGH RISK.** This assessment remains blocked on current official price/permission/region verification and actual deployment/runtime/traffic assumptions.

## 9. Official reference/evidence ledger

Checked date:23 November2026, Asia/Kuala_Lumpur. The three representative HTTPS attempts listed below failed through the configured proxy without changing trust/CA/proxy policy. No authenticated GCP/Firebase management/billing API was called. Other same-host source links are intended official references and remain UNVERIFIED; they were not repeatedly fetched after bounded host failures.

| Official URL | Intended evidence / current status |
| --- | --- |
| https://docs.cloud.google.com/run/docs/authenticating/public | Current public invocation methods/org policy; ATTEMPTED ProxyError |
| https://firebase.google.com/docs/hosting/cloud-run | Product integration/routing boundary, not used as an A1 bridge; ATTEMPTED ProxyError |
| https://cloud.google.com/run/pricing | Current Singapore prices/currency/allowances; ATTEMPTED ProxyError |
| https://docs.cloud.google.com/run/docs/authenticating/overview | Platform vs application identity; UNVERIFIED current content |
| https://docs.cloud.google.com/run/docs/securing/service-identity | Attached identity/service agents; UNVERIFIED |
| https://docs.cloud.google.com/run/docs/locations | Singapore support/endpoint/ingress options; UNVERIFIED |
| https://docs.cloud.google.com/run/docs/configuring/min-instances and https://docs.cloud.google.com/run/docs/configuring/max-instances | Scaling/burst/revision cost behavior; UNVERIFIED |
| https://firebase.google.com/docs/projects/locations | Product location dependencies; UNVERIFIED |
| https://firebase.google.com/docs/firestore/locations and https://firebase.google.com/docs/database/locations | Native/RTDB regional choices and URL formats; UNVERIFIED |
| https://docs.cloud.google.com/iam/docs/roles-permissions/firebaseauth | Method-level Auth roles/users.get/update; UNVERIFIED |
| https://firebase.google.com/docs/projects/iam/roles-predefined-product | Firebase product roles/service agents; UNVERIFIED |
| https://firebase.google.com/docs/database/rest/auth | RTDB data/OAuth permissions, separate from management plane; UNVERIFIED |
| https://firebase.google.com/docs/firestore/security/rules-conditions | Client Rules vs server IAM; UNVERIFIED |
| https://firebase.google.com/docs/projects/billing/firebase-pricing-plans | Spark/Blaze/Billing prerequisite and upgrade effects; UNVERIFIED; explicit future consent gate |
| https://docs.cloud.google.com/billing/docs/how-to/budgets and https://docs.cloud.google.com/billing/docs/how-to/modify-project | Account currency, project budgets/lag, link/disable consequences; UNVERIFIED |
| https://firebase.google.com/docs/firestore/pricing | Reads/index/storage/backups; UNVERIFIED |
| https://firebase.google.com/docs/database/usage/billing | RTDB storage/traffic/connections; UNVERIFIED |
| https://firebase.google.com/docs/hosting/usage-quotas-pricing | Global Hosting storage/bandwidth; UNVERIFIED |
| https://cloud.google.com/artifact-registry/pricing and https://cloud.google.com/build/pricing | Registry/scan and optional build; UNVERIFIED |
| https://cloud.google.com/stackdriver/pricing and https://cloud.google.com/vpc/network-pricing | Current Logging/network SKU URL and rates; UNVERIFIED |
| https://cloud.google.com/identity-platform/pricing and https://firebase.google.com/docs/projects/api-keys | Auth tiers and public configuration/API restrictions; UNVERIFIED |

Verified local official-SDK artifacts are the unchanged lockfile wheels with actual package versions (Firebase Admin7.7.0, Firestore2.34.1 etc.). That supports exact packaged SDK/source provenance and local method behavior, not a verified current IAM catalog or live provider price. An operator may re-open official public docs in an approved browser or provide a dated authoritative quote/role-definition record; no allowlist/proxy workaround or cloud activation is performed here.

## 10. Exact future cloud-operations approval sheet — ALL NOT APPROVED

This is a concrete operation specification with unresolved operands explicitly blocked. It is **not executable authority**. A1 architecture is selected; actual service exposure/spend/IAM actions are not. Do not start even project creation from this sheet. No real project/service account/email/URL is invented.

### 10.1 Required bindings before any execution authorization

| Binding | Required exact value / evidence |
| --- | --- |
| PROJECT_ID / PROJECT_NUMBER / org / project owner | PENDING_OPERATOR_INPUT; NEW independent project, actual IDs and accountable human; no prod/demo selection |
| Billing account / currency / cost/FX record / approver | PENDING; eligible account and explicit link/Blaze/spend consent; RM30 planning target acknowledged non-cap |
| RUN_REGION / Firestore Native / RTDB / registry region | Preferred asia-southeast1 fixed; product support/current UI and irreversible choices verified before creation |
| Runtime SA / deployer / claims operator / service agents | Exact principal identifiers PENDING; method-level policy matrix and scope evidence PENDING |
| Run service name / public invocation setting / ingress | PENDING; logical A1 intent public; exact supported per-service mechanism and org-policy compatibility must be pinned in approval |
| Hosting site / canonical Origin / Auth domain / API base | Actual verified values PENDING; API absolute HTTPS/443 ending `/api/v1`; Auth domain per current project pin |
| Web and future Android registrations | Actual platform app ID/key/sender/pins PENDING; no Android backend fork |
| RTDB instance / exact URL / rules/index targets | PENDING; independently prove same project/region, not guessed from project ID; no demo namespace |
| Registry/repository / reviewed build inputs / future image manifest digest | Target PENDING; local image ID is known but not a registry manifest digest; upload authorization and digest verification required |
| Security hardening / abuse / docs / headers / deadlines | Concrete reviewed changes or acceptable controls PENDING; no implicit source implementation approval |
| Retention/backup / rollback / shutdown / audit owner | PENDING; approved non-destructive procedures and residual storage costs |
| Console operator / approver / expiry / exact allowlist | PENDING; named operator, audit record, action window and approved resource set |

### 10.2 Ordered operations — each requires resolved operands and explicit authorization

| ID | Exact future effect / scope | Preconditions / expected proof / stop condition | Current approval |
| --- | --- | --- | --- |
| OP00 | Resolve official docs, IAM methods, quote/currency/FX and org policy; approve security hardening separately | No cloud mutation needed merely to read docs; no price/permission guesses. Preserve this image or rebuild/revalidate if approved source changes | NOT APPROVED for any new code/cloud changes |
| OP01 | Create ONE NEW Firebase/GCP project with approved PROJECT_ID under approved owner/org | Verify unique ID/display name/project number and isolation; record immutable identifiers; stop if target not new isolated Staging | NOT APPROVED |
| OP02 | Human Billing owner links approved account / authorizes required Blaze transition and project-only alerts | Exact currency and account eligibility; separate payment/spend consent; recipient/thresholds/lag accepted; no free-trial shortcut | NOT APPROVED |
| OP03 | Enable only the reviewed required product APIs and create approved product resources | Exact API identifier list must be confirmed from current official requirements; Run/Firestore/RTDB/Hosting/Auth/AR only as reviewed; optional build/scanning excluded unless specifically approved | NOT APPROVED |
| OP04 | Create dedicated runtime SA and apply exact reviewed resource-scoped IAM; configure managed service-agent image access where required | No keys, runtime user/claims/Billing rights, Project Owner/Editor or blind Admin grants; verify allow/deny matrix | NOT APPROVED |
| OP05 | Register actual Web app/provider/authorized domains; issue controlled separate Owner/Tenant accounts and exact claims via claims operator | Readback exact project/UID/current role; no public role signup; credentials through secure operator channel, never reports/chat | NOT APPROVED |
| OP06 | Create default Firestore Native and actual RTDB instance in approved location; release exact deny-all client rules and approved indexes | Verify irreversible choices/instance ownership; no local Firebase demo config; record rule/index hashes and readiness | NOT APPROVED |
| OP07 | Create approved registry repository; upload ONLY reviewed current-source image under approved provenance | Validate source/app/dependency/base hashes and any later hardening rebuild; confirm registry manifest/config identity; no mutable-tag-only deployment | NOT APPROVED |
| OP08 | Create/update exact Run service with reviewed image digest, attached SA and environment/scaling/billing/ingress fields | Backend staging/project/RTDB/SA pins exact; finance=false, ingress=false, verifier empty, no emulator/credential overrides; real metadata/IAM preflight must pass | NOT APPROVED |
| OP09 | Apply the separately reviewed per-service A1 public invocation policy to exactly that service | Official method/org policy verified; if IAM method, only intended Invoker access on service, no project-wide role. If supported check-disabled mechanism chosen, record exact different service-field mutation. Never leave private Run and assume Firebase bearer works | NOT APPROVED |
| OP10 | Build actual approved Web config and release only the named Hosting site with reviewed headers/SPA routing | Direct API URL, no Hosting API rewrite; exact Origin CORS verified before users; client app IDs/pins agree | NOT APPROVED |
| OP11 | Run approved real Staging Auth/scope/CORS/IAM/persistence/feature/security/cost tests; controlled data only | All future actuals currently NOT EXECUTED; stop on leaked scopes, unexpected role, financial/device/power effect, bad target or excessive cost | NOT APPROVED |
| OP12 | Rehearse approved withdrawal/rollback/restore and record operations owner | Compatible known-good Run/Hosting release; preserve DB/audit evidence; no project/DB deletion, ledger rewrite or destructive ordinary rollback | NOT APPROVED |

No operation is inferred from another. Project creation is a write even if initially free. API activation, IAM, budgets, accounts, rules, repository/image storage and every release are writes that may initiate charges or access. A future consolidated execution approval must specify exactly which OP IDs, resolved values, policy variants, cost bounds/acknowledgments and risk dispositions it covers; unresolved placeholders block execution. This task requests no live-action approval now and does not merge either PR.

## 11. Required human console actions — list only, DO NOT EXECUTE now

| Console/owner | Action to perform only after the corresponding approval | Return non-secret evidence / human decision |
| --- | --- | --- |
| Public official docs / environment operator | Read current sources above through permitted access; do not activate cloud services to find prices | Dated URLs/content/region/SKU/currency and role definitions; current network block resolved by approved access, not trust bypass |
| GCP/Firebase project owner | Create the approved new project, confirm actual ID/number/org and Firebase association | PROJECT_ID/NUMBER/owner; project-isolation screenshot/text without credentials |
| Billing owner | Check eligibility/currency, approve/link Billing/Blaze if required, project-scoped alerts and recipient | Explicit spend/plan consent, supported-currency thresholds, actual quote/FX and monthly risk acknowledgment; no card details in chat |
| Firestore operator | Select Native/default DB and independently verify Singapore location before irreversible creation; inspect rules/index targets | Database ID/location, index manifest/status and exact deny-all rules hash |
| RTDB operator | Select supported Singapore region and actual instance name, copy authoritative URL, inspect effective permissions/rules | Exact instance URL and project ownership; no invented project-to-instance mapping |
| IAM/release owner | Create/attach dedicated SA, review effective roles and service-agent/image-pull requirements; assign only approved capabilities | Principal/resource/role/permission records, audit/revocation owner; no service-account key download |
| Auth/claims operator | Register Web app, enable reviewed Email/Password/domain/signup/recovery policy, provision only consented people and exact claims | Client-visible Web config, eazy_role readback and offboarding ownership; never passwords or tokens |
| Future Android operator | When separately in scope register the actual Android app/package/provider/signing requirements in same project | Platform-specific app ID/options and controlled-device plan; same A1 API URL; not required to fork or expose a second backend |
| Registry/artifact owner | Create approved repository and authorized upload/provenance/scan/retention workflow | Immutable manifest digest matching reviewed image/config and input/source evidence; billing/storage approval recorded |
| Cloud Run operator | Select approved region/service/image/SA/env/scaling/ingress; apply explicitly approved public-invocation mechanism | Actual HTTPS service URL, exact public-policy field/IAM diff, revision digest and config without tokens |
| Hosting/DNS operator | Select approved site/canonical Origin, Auth authorized domain, actual Web config and reviewed headers/SPA release | HTTPS Hosting URL and exact CORS Origin; no guessed custom domain or same-origin API rewrite |
| Operations/security owner | Approve log access/retention, abuse limits, budgets, backup/withdrawal/rollback and expiry; execute approved UAT | Sanitized real observations, named risk owner and next release decision |

Do not ask a human to paste credentials, ID/refresh tokens, passwords, billing-card details or JSON keys into this chat. Public configuration still must come from the approved project, not plausible-looking sample IDs. All real console actions above remain NOT EXECUTED.

## 12. Real Staging acceptance and risk disposition — not local smoke

All future live test actual results are **NOT EXECUTED**. Required before public user access/acceptance:

| Test family / actor | Exact expected observable outcome | Evidence / stop condition | Actual |
| --- | --- | --- | --- |
| Target/runtime/SA negative / release+security | Demo/Local/emulator/key override/wrong attached SA/project rejected; no fallback | Config and metadata/deny results; stop on bad target/identity accepted | NOT EXECUTED |
| Public entry / operator | Only approved Run service reachable under exact A1 policy; no accidental extra service/domain | Policy/revision/URL evidence; stop on private-IAM/Firebase-token confusion or excessive exposure | NOT EXECUTED |
| Real Auth / O,T,X | Real separate roles; expired/revoked/disabled/wrong-project denied; unprovisioned account403 | Sanitized status/role outcomes; stop on client role control or wrong identity | NOT EXECUTED |
| Property→join→approval / O,T | Pending no access; only approved exact current scopes visible; cross-owner/tenant denied | Scoped before/after records; stop on unauthorized data/mutation | NOT EXECUTED |
| Same-token revocation / O,T | Backend next request denied after end; browser Back/deep link/dialog/late result cannot restore revoked scope after detected denial | Real browser and token-correlated evidence without tokens; stop on stale privilege | NOT EXECUTED |
| Direct Firebase Rules and server IAM / security | Client read/write denied under actual rules; runtime only reviewed data operations | Effective permission/rules hashes and allow/deny tests, not empty UI | NOT EXECUTED |
| Browser/Android contract / O,T | Real Web reaches direct API with exact Origin; Android same backend and auth if separately in scope | Actual devices/browser HTTPS/Auth/persistence; no localhost dependency | NOT EXECUTED |
| CORS/cache/headers/docs / security | Exact preflight/Origin; identity still required; no shared protected cache; reviewed headers/docs exposure at actual TLS edge | Redacted HTTP/browser headers; stop on token leak, wildcard auth assumption or unapproved public docs | NOT EXECUTED |
| Cold start/timeout/limits/abuse / operations | Bounded user-visible errors, no blind mutation replay; reviewed body/concurrency/rate/log cost behavior | Latency/request counts and state fingerprints; stop on unsafe duplicate or uncontrolled cost | NOT EXECUTED |
| Finance/device/physical / security | Valid-role finance calls403 before finance work; ingress flag rejected/routes absent; no commands or real monetary effect | No-write snapshots/feature flags/UI truth; stop on any unintended effect | NOT EXECUTED |
| Monitoring provenance / product | Empty/unknown/synthetic never becomes zero/physical/official bill; populated live-feed proof NOT EXERCISED without separate ingress approval | Actual provenance and code-path evidence; stop on fabricated measurement | NOT EXECUTED |
| Withdrawal/rollback/backup / recovery owner | Reviewed access withdrawal and compatible revision/Hosting rollback preserve DB/audit evidence; isolated approved restore only | Revision/digest/backup/retention logs; stop on deletion, ledger rewrite or data loss | NOT EXECUTED |

Backup/RPO/RTO/retention and their prices remain human decisions. Manual access withdrawal (not min0 alone), controlled-user offboarding and retention-aware shutdown are required proposals. Do not treat Billing disablement, database/project deletion or ledger mutation as routine rollback. Original Wallet P1 confirmed retry-gap correction is included and validated locally; residual legitimate503 and acceptance review remain. Historical Device Binding concurrency remains OPEN; no risk is silently waived by green tests or A1 selection.

## 13. Failures, preservation and audit trail

- Current official Google/Firebase doc access remains blocked (ProxyError), so exact current IAM grants/prices/region-console support and spend feasibility are not verified. No pricing or permission was invented.
- Initial scratch Flutter command could not start due to missing cwd; no process/action ran. Prepared the scratch directory then ran the unchanged source and two temporary tests once.
- Extra installed-app HTTP probe initially unreadable to65532; fixed only its temporary file read permission; preserved initial failed logs and resumed checks. No production image/source/assertion/security boundary was changed.
- Expected negative startup exit2 is a successful fail-closed result, not a hidden test failure. Final runtime completion exit0 and both PORT observations are recorded separately.
- Existing Starlette/httpx and Docker legacy stop-option warnings remain; no dependency/tool upgrades were used to silence them.
- No current live IAM, real provider accounts, actual billing usage, vulnerability scan, registry push, public URL, cloud UAT or phone E2E was performed. These remain independent gates.

Final executed preservation/verification:

| Worktree | Tracked/nonignored file hashes preserved | HEAD/status/index/diff |
| --- | --- | --- |
| `/workspace/EaZy` | 150 identical | Identical |
| `/workspace/EaZy-c2-c3` | 160 identical | Identical |
| `/workspace/EaZy-integrated-review` | 161 identical | Identical |
| `/workspace/EaZy-full-ui` | 169 identical | Identical |
| `/workspace/EaZy-staging-preparation` | 173 identical | Identical |

The new A1 worktree's 169 existing files match the reviewed #14 head, its index is empty and its HEAD unchanged; only `docs/a1-readiness/EaZy_A1_Readiness_Report.md` is untracked. Original three-file CORS patch SHA-256 remains `87d7fa2074af8751140cbad364ed2b67f966cbe6e9387e9fc2ad1963ebd6144a`. Repository safeguards passed: 170 selected files, 168 local Markdown links, secret-pattern checks. All 59 original Flutter files in the temporary test copy and its dependency lock remain unchanged. The 463-backend-test JUnit has zero failures/errors/skips (16 emulator tests deselected); fresh Flutter output confirms 77 passed. No claim of fresh genuine emulator/cloud/Windows/device UAT is made.

Artifact input fingerprints:

| Input | SHA-256 |
| --- | --- |
| `backend/Dockerfile` | `91e36bbd73b407bddea262ab924fa950b7127efaff73a71f80b6b666c52d1173` |
| `backend/.dockerignore` | `d2c5341a495f262c009033846a8e65a9dcdbb84e58fc58d57afb6be097952edd` |
| `backend/uv.lock` | `0d36ead8b6e0550f03b5333f1c407434db619ab01d6250d81c8a69dcde21a16f` |
| `backend/pyproject.toml` | `a35f444cd6321418eb2fb1236b8d8b2ba08a0ef12b0fbce05c097d2abef092be` |
| Current source-manifest JSON | `74f552610f59b9e504be3bef45c7ce6e7423fd81b1853629be26e87ac0fbadc4` |

The mounted harness has historical “proposed/not executed” authorship comments inherited from its earlier preparation copy; the actual commands/container IDs/results in this report establish its execution in this gate. No production source is supplied through that harness mount.
 All original source/lock/Docker/rules/CI/API semantics and the prior preparation pack are preserved. Only this new report is written in the new A1 worktree; artifact/test/helper outputs remain under `/tmp/eazy-a1-readiness`. Runtime task containers are removed; local wheelhouse/image are retained for review, without publication.

Exact command argument arrays, cwd, duration, exit codes and logs are in `commands.json`; cached backend, artifact, source, image, Flutter copy and runtime manifests accompany the report. Commands involving Docker build/run are local authorized checks, not future cloud execution. The future OP00–OP12 sheet is documentation only. All synthetic fixture IDs/tokens in helper source are test doubles; no real credentials or private certificate bytes are included.

```text
A1 ARCHITECTURE: SELECTED / FINALIZED FOR REVIEW
OVERALL READINESS: PARTIAL — PUBLIC CLOUD RELEASE BLOCKED
SOURCE-MATCHING APPLICATION WHEEL: PASS
OFFLINE CONTAINER BUILD AND LOCAL RUNTIME: PASS
WEB / ANDROID SHARED API CONTRACT: PASS (synthetic/local only)
OFFICIAL PRICE / EFFECTIVE IAM VERIFICATION: BLOCKED
RM30 COST ASSESSMENT: INDETERMINATE
CLOUD RESOURCES CREATED: 0
BILLING / BLAZE ACTIVATED: NO
IAM GRANTS / REAL ACCOUNTS CREATED: 0
IMAGE PUSHES / CLOUD DEPLOYS: 0
GIT COMMITS / PUSHES / PR MUTATIONS / PR MERGES: 0
REAL CLOUD EXPOSURE / CHARGES AUTHORIZED BY THIS TASK: NONE
ACTUAL BILLING USAGE CHECKED: NOT PERFORMED
PR #13: b6e67dea18b014e2e702a56fd939c33260067a4b — Draft/open
PR #14: 236a441236bc0ab2d63874f1ef5087dcb811d241 — Draft/open
NEXT HUMAN STEP: Review this report, security blockers and the unresolved operation-sheet fields; no real cloud action is approved
```

Stop at review. This task does not assert an actual cloud bill of RM0, close Device Binding risk, merge either PR, or approve future public exposure/spend.


## Dated artifact-evidence correction — 2026-11-23 21:06 +08

This isolated correction replaces four unexpanded artifact expressions with the historical A1 manifest values, after verifying the prior report hash, application-wheel hash and image manifest agreement. Original dates, observations and limitations above remain historical. The original A1 worktree/file is untouched. These are the PRE-HARDENING A1 artifacts; they do not contain this new security patch. Current hardening artifacts, validation and blockers are in [the consolidated hardening report](../a1-hardening/EaZy_A1_Security_Hardening_and_Cost_Review.md). No prior failed/blocked check is rewritten as a pass.
