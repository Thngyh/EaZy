# EaZy A1 Public API Security Hardening and Cost Review

**DETERMINATION: PARTIAL. Proposed security implementation and local validation PASS; real public exposure, current official IAM/pricing verification and complete RTDB integration remain BLOCKED.**

Prepared 2026-11-23 21:19 +08 (Asia/Kuala_Lumpur). This is the single consolidated review report, including exact code scope, failures/fixes, evidence correction, IAM/cost review and future operator requirements. The patch remains uncommitted in `/workspace/EaZy-a1-hardening` on `review/a1-public-api-hardening-20261123`. No push or PR mutation is authorized or performed.

## 1. Preserved architecture and source pins

A1 remains Public Cloud Run + direct HTTPS FastAPI, one backend shared by Flutter Web/future Android, NEW independent Firebase/GCP Staging project, Singapore `asia-southeast1`, RM30/month planning objective (not a guaranteed cap). Financial simulation, public device ingress, physical control, Auto Transfer/Billing and AI execution remain disabled. Architecture selection does not authorize a public endpoint or charge.

Fresh GitHub read verified:

| PR / branch | Exact remote head | State / base |
| --- | --- | --- |
| [#13](https://github.com/Thngyh/EaZy/pull/13), feat/cloud-staging-integrated-c1-c3 | `b6e67dea18b014e2e702a56fd939c33260067a4b` | Draft/open; main `15037f05be3bf746e841bfebe6fafb9a3f7cad0f`; 31 inherited integrated files |
| [#14](https://github.com/Thngyh/EaZy/pull/14), feat/eazy-full-owner-tenant-ui | `236a441236bc0ab2d63874f1ef5087dcb811d241` | Draft/open; base #13 branch; 15 UI/report files |

Review worktree starts at #14 head (includes #13/backend and approved Wallet P1), not main. Current patch is not in either remote head, and existing old-head CI must not be represented as validation of this uncommitted patch. No Windows CI or workflow rerun was triggered.

## 2. Exact proposed scope

| File | Purpose |
| --- | --- |
| `backend/src/eazy/main.py` | Staging docs/schema disabled; install Staging ingress bounds; response cache/basic security headers; bounded Staging operational request logging/shutdown summary; preserve Local path |
| `backend/src/eazy/staging_security.py` (new) | 64-KiB ingress, total body-read deadline, active-request capacity, standardized early errors and bounded operational log samples/counts |
| `backend/src/eazy/logging.py` | Allowlisted summary event/fields; no headers/body/query/exception text logged |
| `backend/tests/test_staging_security.py` (new) | 59 permanent valid/malicious, transport, privacy, cache/CORS, deadline/capacity and schema regressions |
| `docs/a1-readiness/EaZy_A1_Readiness_Report.md` (new isolated corrected copy) | Correct four historical artifact expressions from verified manifests; preserve original dates/evidence and original worktree file |
| `docs/a1-hardening/EaZy_A1_Security_Hardening_and_Cost_Review.md` | This consolidated report and future approval requirements |

No existing test file or assertion was weakened. No config/CORS validator, Wallet/ledger/transaction retry, roles/current-scope code, dependency/lock, Dockerfile, Firebase rule/index, Flutter source or UI behavior was edited. The approved Wallet repository source hash remains `ee92b2c3124762a19343480b40078173b7eaf2c0b5874c7272d14bc34fcc52c8`. Source controls still select current user/role and transactional current tenancy for protected data. All real-domain operations remain separately gated.

## 3. Implemented public API protections

### 3.1 Docs, cache and minimal headers

Staging `/docs`, `/redoc`, `/openapi.json` and Swagger OAuth redirect are not registered: anonymous and authenticated requests return ordinary 404. Local docs remain available. Programmatic Staging vs Local OpenAPI business `paths` and `components` are unchanged in a permanent test; closing public schema does not remove app endpoints.

Staging application responses receive:

| Response | Policy |
| --- | --- |
| Protected successes and errors, unmatched routes, disabled docs, preflight and ingress rejection | `Cache-Control: private, no-store` |
| Anonymous GET `/api/v1/health`, including its ingress failures | `Cache-Control: no-store`; same liveness-only body contract |
| All above | `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, server-generated `X-Request-ID` |

Covered application errors include 400/401/403/404/405/408/409/413/422/429/500/503. Existing domain statuses/error codes/retryable flags are preserved. No HSTS, browser-wide CSP, new auth policy, role selector or client cache implementation is assumed/tested into existence. Actual Google TLS-edge/platform-generated errors and Hosting CSP/HSTS remain future operator/UAT concerns; malformed transport rejected before ASGI may not have app JSON/headers. Hosting headers cannot fix a direct Run API response.

Existing `CORSMiddleware` settings and raw-origin validation are unchanged. The Staging ingress layer is outside it to catch oversized OPTIONS too. Its early rejection adds only the same exact configured-Origin/no-credentials simple-response policy and X-Request-ID exposure; unlisted Origin gets no allow-origin. Permanent tests cover early errors, normal Web/native requests and preflight. CORS is not authentication: an allowed origin without identity still fails; native/raw HTTP can ignore browser CORS and must still satisfy Firebase/current-scope checks.

### 3.2 Body and active-request bounds

| Bound | Defined behavior |
| --- | --- |
| Body bytes | **65,536 bytes** maximum, measured as raw bytes rather than characters; exact boundary accepted |
| Total receipt deadline | **5 seconds** around acquisition of the complete body, not a reset-per-fragment timer; 408 JSON on expiry |
| Active admitted requests | **16 per application instance/worker**, checked without a queue; 503 `REQUEST_CAPACITY`, retryable=true, `Retry-After: 1` on capacity exhaustion |
| Oversize declared length | 413 `REQUEST_TOO_LARGE` before reading body or calling identity/business code, including Expect:100-continue |
| Chunked/unknown-length overflow | Incremental count, stop application buffering at limit and return413 before downstream processing |
| Framing anomalies | Duplicate/invalid Content-Length, CL+TE, unsupported/multiple coding, inconsistent body length or disconnect rejected400; chunked coding is case-insensitive |
| Replay | One bounded body delivered to existing FastAPI parser; no JSON/auth/domain processing of rejected bodies |

Budget covers admitted requests through the downstream response and always releases on return/error/cancellation. Core body storage is at most16×64KiB (1MiB) per app/worker plus bounded copies/framework overhead, not a total process/RAM/socket limit. Invalid/incomplete framing400 and body deadline408 close HTTP/1 connections. **Valid-framed413/503 do not forcibly close:** the HTTP server may discard remaining upload bytes and manage keep-alive, so clients can read the error reliably. Application byte bounds do not bound all network ingress/discard traffic or edge billing.

No overall handler cancellation was added. Cancelling a thread/transaction after an HTTP timeout cannot undo a committed write; preserving existing transaction/retry semantics is deliberate. One test proves a handler can finish after the body deadline once acquisition has completed. Existing SDK/transport limits still govern those operations; Cloud Run deadlines/concurrency/worker count need measured future review. These are single-worker application safety controls, **not a distributed limiter, global connection cap or spend cap**.

### 3.3 Operational logs and abuse analysis

Staging samples at most **2 routine + 8 error request records per60-second live app/worker window**, then emits aggregate HTTP status counts with sampled/suppressed totals on next request/window rollover or graceful shutdown. Server-error samples/summaries have ERROR severity. Unknown route logs use `<unmatched>`, never raw arbitrary URL/query. Allowlisted fields exclude bearer values, passwords, bodies, query values and SDK exception messages. Local logging path is preserved.

The 300-request mixed-status test proves10 samples, exact200/401/500 counts and290 suppressed events; integration verifies no private header/body/query/path strings appear and shutdown emits pending counts. This is operational sampling, not durable security audit. The last unflushed interval can be lost on abrupt process death; not all request IDs are retained. Existing domain/financial audit behavior is untouched. Platform request logs, SDK logs, startup/restarts and multiple workers are outside this sampler and may still incur volume/cost. It does not establish a universal Cloud Logging cap.

Current join limit remains the existing Firestore-backed5 attempts/account/10minutes, not general/per-IP protection. Current hardening introduces no stateful cloud quota collection, paid edge, new package or IAM permission. Trusting arbitrary X-Forwarded-For would be unsafe: current runtime has proxy-header interpretation disabled, and trusted client-address semantics must be verified before per-IP policies.

**Concrete low-cost release options, not implemented or approved:**

| Option | Mechanism / tradeoff | Approval requirement |
| --- | --- | --- |
| L0 bounded demonstration | Current body/deadline/capacity/log controls + reviewed Run min0/max1/request billing + controlled operator-provisioned accounts, short documented demo windows, project-only alerts and named manual withdrawal owner | Explicit residual anonymous/valid-user abuse/cost acceptance; no claim it makes RM30 safe or prevents DDoS |
| L1 distributed verified-UID quota | Proposed60 protected requests per fixed UTC minute per verified UID, atomically counted in Firestore after current user/role validation and before expensive handler work; hashed UID keys and retention review | Separate schema/policy/cost approval. Roughly12 protected monitoring calls/min/user fits normally; pagination/bursts and boundary doubling need tests. Adds counter reads and admitted writes/possible contention; denied traffic and Auth lookups still cost. No anonymous protection implied |
| L2 paid edge/network control | Approved load-balancer/edge/WAF rate control with origin/Run ingress bypass prevention and real trusted-source-address design | Separate architecture/infrastructure/IAM/price approval. Adds components and possible fixed cost; cannot be silently inserted into A1 or called zero-cost |

No in-memory per-instance bucket is presented as distributed protection. Release remains blocked on explicit selection/acceptance of the abuse posture and actual service limits, or a separately approved stronger mechanism. Cloud Run public invocation does not authorize business data; Firebase/current roles/current tenancy remain mandatory for Web and Android.

## 4. Regression and compatibility results

| Check | Actual final result |
| --- | --- |
| Ruff check / format | PASS;62 Python files formatted |
| Mypy backend + simulator | PASS;38 source files |
| Final non-emulator backend suite | **522 passed,16 deselected**, zero failures/errors/skips in its JUnit |
| New permanent security suite | **59 passed**; included in522 |
| Fixed wire trials | Fixed3 chunked +3 Content-Length cases, each retaining valid request200, oversized413, subsequent health200 and Expect:100-continue header-only413 |
| Genuine Auth/Firestore relevant suite | **10 passed**, including current-role/disabled user, management tenancy/revocation, original concurrent Wallet approvals/reconciliation and failed-commit/race cases |
| Full16 Auth/Firestore/RTDB attempt | **BLOCKED before pytest** at RTDB initial rule load (`Request was cancelled`); not a test pass |
| Flutter | **77 passed**:75 unchanged original tests +2 temporary shared-backend Web/Android probes; offline enforced lock |
| Windows/new CI | NOT RUN for this unpublished patch; existing remote-head green CI is older source evidence |
| Real cloud/hosted browser/Android device UAT | NOT EXECUTED; no real accounts or cloud services |

Tests cover docs denial/Local docs preservation, same programmatic API schemas, health cache policy, protected success/domain/unhandled errors, exact-origin early rejection, no identity work on oversize,0/1/64KiB boundaries, malformed length/coding, chunked/unknown-length overflow, Unicode byte accounting, disconnect, a single total receipt deadline, no cancellation of started handler, capacity reject/recovery, handler-exception slot release, privacy/log budget/summary and real TCP requests. Old `[200,200]` and competing-transfer `[200,409]` assertions remain unchanged; no HTTP503 is hidden.

All original59 Flutter source/lock files in the temporary test copy remain byte-identical. Web and Android still use the same absolute HTTPS `/api/v1`, platform-specific Firebase IDs and shared bearer/current-role/current-scope backend. Client health/project check precedes bearer release; redirects and finance requests remain blocked as before. New ingress errors use the existing JSON error envelope; unknown statuses remain ordinary ApiFailure responses rather than fake success. Native Android does not use browser CORS. No mobile SDK/account registration or genuine live login is claimed.

## 5. Real transport defect found and corrected; all evidence retained

The first broadened final suite exposed a real problem: **1 failed /516 passed**. Server logged413, but a client sometimes raised `Connection reset by peer` reading the error. The new ingress layer forced `Connection: close` while an oversized upload could still have unread TCP bytes. The pinned Uvicorn h11 send path closes its transport for MUST_CLOSE/non-keepalive, consistent with this reset mechanism. An application-level test/one earlier smoke pass had not proven reliable wire behavior.

Correction: keep400/408 unsafe/incomplete framing closure, but let the HTTP server manage valid-framed413/503 without forced early close. No size, receipt deadline, capacity, denial-before-auth or 413 assertion was relaxed. The test never catches/accepts a reset as success. Added the predetermined six wire cases (two body framings×three trials) and Expect:100-continue / subsequent-health assertions. Final59 security and522 full non-emulator cases pass. This is a code-path correction plus regression evidence, not a successful rerun declared permanent proof. Initial failed log/XML/source/wheel/image metadata are kept under `pre-transport-fix`.

After rebuilding, the first installed-image audit correctly failed because its **mounted diagnostic hash map still described pre-fix staging_security.py**. Current worktree and new wheel independently agreed on all34 hashes. The stale expected map differed only for that file; it was preserved and refreshed from that independently verified source/wheel manifest. The SHA equality assertion was retained and final image validation reran against the corrected expectation. No app/image/source was changed merely to satisfy that audit.

RTDB startup cancellation is distinct: it happened before any pytest in the full-suite attempt. No proxy/TLS/rule/dependency workaround or CI push was used. The separate10-case Auth/Firestore run is not relabeled as the full16-case suite. Existing Starlette/httpx, positional Firestore filter and Docker legacy stop-option warnings remain visible.

## 6. Current-source wheel/container — local PASS after transport fix

| Artifact | Verified final value |
| --- | --- |
| Wheel | eazy_backend-0.1.0-py3-none-any.whl |
| Final wheel SHA-256 | `cc22d90b7718efe3e12289650491c687ce469bbe483aa88222a5ac2edfaec2d9` |
| Packaged source | All34 Python files match final worktree bytes, including unchanged approved Wallet P1 |
| Wheel integrity | Exact source file set; METADATA requirements/name/version match unchanged pyproject; purelib py3-none-any; all RECORD names/digests/lengths; no pth/entrypoint injection |
| Dependencies | 46 runtime wheels hash-matched to current unchanged uv.lock;47 installed packages including app; `uv pip check` passed |
| Builder | Verified prior cached Hatchling1.33.0 and its dependency RECORD/file manifests; no new package/version/source substitution |
| Local image tag | `eazy-a1:public-api-hardening-fixed` |
| Final local image ID | `sha256:4ed69150ae20cd4d030709bbb9eab8dd7d5978c47b668ec82389df2a04395400` |
| Image size / platform | 184577522 bytes;Linux amd64 |
| RepoDigests | None, because not published; local config ID is not a registry manifest digest |
| Base tags | python:3.12.14-slim-bookworm and ghcr.io/astral-sh/uv:0.12.23; cached canonical inputs, no pull/trust change |
| Runtime | UID/GID65532,0.0.0.0,PORT8080 and9123, no reload; all task containers removed |

The earlier pre-transport-fix wheel/image were `ec7bb03792f3c5e4825f67241165edaa2abe6a9a00e7ccbef5b4de788dc5e72b` / `sha256:0b26ce930f5a17fb626b5b90e70281c777eecbc1805f42384c9a27f8b2f345ec`; retained as earlier candidate evidence, not final artifacts. Application version0.1.0/filename remain unchanged; use hash/source to distinguish artifacts.

Build used the unchanged Dockerfile's offline target, `--pull=false --network=none`, a read-only `verified_wheels` named context, frozen/hash-required/no-index/no-dev dependencies and current-source app wheel. Installed image audit checks all34 source hashes and exact47 distributions, imports, credential-file absence, no checkout/wheelhouse/build-tool leftovers, and locked-wheel certificates. OS CA bundle/fingerprint set equals the cached canonical Python base. No trust store/CA/proxy/package registry change or online-build-success claim was made. No vulnerability scanner/new tool was installed; supply/scan review remains independent.

Final runtime is actual installed app/HTTP stack with explicit synthetic Firebase/identity/repository boundaries, `--network=none --read-only --cap-drop=ALL --security-opt=no-new-privileges:true`, one read-only helper mount and no host-published ports. A root-only filesystem absence inspection did not start the app; actual app/audit/HTTP processes ran non-root. Seven actual-entrypoint startup negatives produced expected generic exit2: missing config, Local profile, invalid PORT, finance enabled, credential override, ASCII-control CORS, Unicode-whitespace CORS. Both ports passed liveness/Auth/finance/ingress/CORS plus hardened404 docs, no-store/security headers, valid Android-shaped chunked body200 and oversized chunked413. Synthetic positive identity is not real Firebase token/IAM acceptance.

The code is uncommitted; final source-manifest and review-patch hashes identify it in addition to baseSHA. No registry publication, Cloud Run exposure, hosted readiness or independently reproducible clean-CI artifact supply is asserted.

## 7. Historical A1 report artifact correction

[Corrected historical A1 report](../a1-readiness/EaZy_A1_Readiness_Report.md) is a new isolated copy. Original worktree report/dates remain unchanged. Only four raw Python artifact interpolation expressions were replaced using agreement of prior `a1-final-result.json`, `artifact-provenance.json`, actual wheel bytes and `built-image.json`, then a dated correction note was appended.

| Historical field | Verified original A1 value (not this hardening artifact) |
| --- | --- |
| Filename | eazy_backend-0.1.0-py3-none-any.whl |
| Wheel SHA | `218c058eb8a5ddf3679453ded2135ed1598d818f45b3bdf68bb1a9460e4a1812` |
| Image ID | `sha256:9f528a283fae644b78661ca3c220a95ada30ba123f40c33120ab8b5344bc74c6` |
| Bytes |184567569 |

Original report hash verified: `1acb0ea32e64774f091d57cb238e2f6b956609e79066d3b7c3b7519df0401175`. These historical artifacts predate security hardening and are not promoted to current release candidates. Existing dates, failed/blocked checks and lack of cloud acceptance were not rewritten. Future actual project/IAM/URL/registry placeholders remain unresolved because they are not known; no plausible identifiers or registry digest were invented.

## 8. Dated IAM permission matrix and source verification

**Checked23 November2026, Asia/Kuala_Lumpur.** New public HTTPS read attempts to Cloud Run public invocation/pricing, Firebase Auth verify-id-token, Firestore IAM and RTDB REST Auth official pages all failed ProxyError through the enforced network. Therefore current role catalog/prices/eligibility remain **UNVERIFIED**. No authenticated GCP/Firebase/Billing discovery or cloud write was used to resolve them.

| Principal / resource | Exact operational need from current design/code | Candidate permission/role and live gap |
| --- | --- | --- |
| Browser/native user | Firebase sign-in; bearer app APIs; current Owner/Tenant/current tenancy | No server IAM; direct DB denied. Need real registered app/current claims/revocation UAT |
| Public Run callers | Anonymous platform invocation of exactly approved Run service, not anonymous business records | Service-scoped Invoker/public-IAM-check mechanism must be officially verified and explicitly approved; no project-wide anonymous grant |
| Attached dedicated runtime SA → Auth | Firebase verify_id_token(check_revoked=True), get_user/current role/disabled status | Candidate `firebaseauth.users.get`; current catalog/effective rights UNVERIFIED. No create/update/delete/claims-writing runtime privileges |
| Runtime → Firestore | Document/query reads, business atomic creates/updates and begin/rollback/metadata as required | Candidate datastore.entities.get/list/create/update plus required database transaction capabilities. datastore.user breadth not minimum by assumption; current definitions and method-level allow/deny tests PENDING |
| Runtime → RTDB | OAuth GET of approved projection if an accepted reading exists | Current REST data-read authorization/instance-scope rights UNVERIFIED. Viewer/instance.get names do not prove data access; no write/recovery role solely because shared class has advance() |
| New hardening | Local memory/thread lock/clock and stdout logs only | **No new cloud IAM capability** or quota collection introduced; no app Logging API writer is needed merely to emit stdout. Platform collection/retention identity is a separate operator concern |
| Deployer | Exact Run revision/config, Hosting/rules/index release and image selection | Narrow resource roles and `iam.serviceAccounts.actAs` only intended runtime SA; no Owner/Editor shortcut; exact current role sets PENDING |
| Image publisher/pull agent | Upload only approved image/repo; managed Run pull needs actual documented principal | Artifact Registry upload/download candidates, real service-agent identity PENDING project number; do not blindly grant runtime broad registry rights |
| Claims/operator | Controlled user creation, readback, exact eazy_role, disable/revoke | Candidate users.create/get/update individually reviewed; isolated from runtime due broad update authority; real accounts NOT CREATED |
| Project/Billing owner | New isolated project, consented Billing/Blaze, project-only alerts | Exact creation/link/assignment/budget rights UNVERIFIED; no runtime Billing rights or payment/trial activation |
| Optional future deploy CI | Keyless OIDC/WIF restricted repo/workflow/ref, deployer-only rights | No current deployment CI or new id-token permissions; new pipeline requires separate approval |

Server SDK IAM and client deny-all rules are separate. App ownership/tenancy enforcement cannot be replaced by a database-wide server role. New code does not change scopes, credentials, role writers, financial privilege or effective policies. Actual attached-SA/project/instance ownership, denied admin writes, product-specific service agents and least-privilege grant scopes remain live-validation gaps.

Official references (dated access failures, not verified content):

- https://docs.cloud.google.com/run/docs/authenticating/public
- https://cloud.google.com/run/pricing
- https://firebase.google.com/docs/auth/admin/verify-id-tokens
- https://firebase.google.com/docs/firestore/security/iam
- https://firebase.google.com/docs/database/rest/auth
- https://firebase.google.com/docs/hosting/cloud-run

Still UNVERIFIED current sources to complete before approval: Firebase pricing plans `https://firebase.google.com/docs/projects/billing/firebase-pricing-plans`; Firestore prices `https://firebase.google.com/docs/firestore/pricing`; RTDB `https://firebase.google.com/docs/database/usage/billing`; Hosting `https://firebase.google.com/docs/hosting/usage-quotas-pricing`; registry `https://cloud.google.com/artifact-registry/pricing`; logging `https://cloud.google.com/stackdriver/pricing`; network `https://cloud.google.com/vpc/network-pricing`; budgets `https://docs.cloud.google.com/billing/docs/how-to/budgets`; product role definitions `https://firebase.google.com/docs/projects/iam/roles-predefined-product`. Displayed currency/FX: NOT OBSERVED. Existing pinned official SDK/wheel source proves packaged methods/hashes, not the current cloud IAM catalog or invoice.

## 9. RM30 model and concrete cost guardrails

**RM30 ASSESSMENT: INDETERMINATE.** No verified current price, free-tier eligibility/remaining allowance, billing currency, FX, tax, quota or account balance. Ordinary budget alerts do not stop charges and may lag. Max1/min0 and app safety bounds are not a hard spending cap. Actual Billing usage was NOT CHECKED; task initiates no billable cloud actions, which is not a claim of an actual RM0 bill.

Hypothetical30-day planning month,1vCPU/0.5GiB only as prior sizing input (not benchmarked/applied):

| Scenario | Explicit usage assumptions | Monthly workload model |
| --- | --- | --- |
| Idle/unavailable |0 users/requests, no scheduled health probe; retained Firestore10MiB plus index factor2(total20MiB), RTDB1MiB, Hosting20MiB, registry0.5GiB |0 app requests, but storage/retention may bill. One optional health probe/min would add43,200 requests; no probe created |
| Planned FYP demonstration |10 active days,10 DAU,15min monitoring/user/day,100 protected management requests/day |2 protected monitoring calls/10s plus health before each→9,000 cycles×4 +1,000×2=38,000 HTTP requests;19,000 protected calls×assumed10 docs=190,000 reads; assumed50 mutations/day×10×4 docs=2,000 writes; API egress≈74.22MiB at2KiB/HTTP request; Hosting200 visits×10MiB=2,000MiB; Firestore0.1GiB×2index factor |
| Adverse public traffic/loops |30 days,100 DAU,60min monitoring/day;1,000 protected management/day;100,000 raw anonymous requests/day |7,380,000 offered HTTP;2,190,000 protected calls×assumed10 docs=21,900,000 reads; up to120,000 writes if admitted; API egress≈14.08GiB at2KiB/request; Hosting30,000 visits×10MiB=300,000MiB; Firestore1GiB×2index factor |

Offered differs from admitted; capacity503 and ingress rejection avoid some expensive app work but still may incur Run/network/platform log costs. No real telemetry means RTDB may be unexercised, not free/permission-proven. Auth current-user/revocation lookups can add calls per protected request, including requests later quota-denied. No simple “one request=one read” cost guarantee.

At a hypothetical0.2 active-instance sec/offered HTTP (not measured), demo input7,600vCPU-s/3,800GiB-s and adverse1,476,000vCPU-s/738,000GiB-s if admitted, plus startup/idle/granularity. Concurrent requests overlap; this is a sensitivity, not a computed bill or hard upper bound.

App log sampling reduces the previous one-event-per-request model. For one continuously live app/worker,11 events per60s window is about475,200 records/30days (~464MiB at a hypothetical1KiB/event), plus partial shutdown windows. Routine-only is2 samples+summary/window. This is not a deployment-wide bound: replicas/workers/restarts reset counters, abrupt termination loses unflushed counts, and platform/SDK logs are not sampled here. No monetary logging figure follows without verified SKU/retention/actual byte size.

| Service | Required price/units/source | Source-currency monthly formula (all prices/allowances PENDING) | Guardrail / residual risk |
| --- | --- | --- | --- |
| Run request-based compute/requests | Current Singapore CPU/memory/request/granularity/idle rates | `(C-Fcpu)+*pCPU + (M-Fmem)+*pMem + (N-Freq)+/1e6*pReq + startup/idle` | Propose min0/max1/concurrency≤reviewed app capacity, measured deadlines. Not global cap; repeated cold starts and rejected requests cost |
| Firestore Native | Current read/write/index-entry/storage/backups/PITR price | `R/1e5*pRead + W/1e5*pWrite + storedGiB*pStore + backup/restore`, subtract only verified allowances | Transaction retries/queries/index reads; L1 counters would add IO and retention/deletion cost |
| RTDB | Storage/download/overhead/connections by plan/region | `storedGB*pStore + downGB*pDownload + verified tier terms` | No direct client subscription/ingress; empty UI may skip RTDB; no writer/seed enabled |
| Hosting/global CDN | Storage/bandwidth/release retention | `storage*pHstore + servedGB*pHband`, eligible allowances only | Global delivery not a Singapore CDN database; repeated app bundle downloads/retained releases |
| Logging | Ingest/retention/metrics, actual platform/app bytes | `GiBingest*pLog + GiBretained*pRetention + metrics` | App sampler saves volume; platform request logs and managed collection remain; avoid dropping required audit data |
| Artifact Registry | Compressed billed storage/egress/optional scan rates | `GiBmonth*pAR + egress + scan terms` | Local image size is not exact compressed registry bill; retain reviewed rollback images only after approval |
| Network | Destination-specific internet/cross-region/Run-to-Firebase/Hosting traffic | `sum(GBdestination*pEgressDestination)` less verified exemptions | Co-location preference; do not assume free ingress/egress or double-hop exemption |
| Auth/optional builds/backups | Applicable provider/MAU/lookup quotas; explicitly approved build tier/minutes and retained data | Verified operation/tier + build/storage/backup/restore terms | No SMS/MFA/build API/scan/backup activation assumed; additional components can dominate RM30 |

`(x)+=max(x,0)`; assume no free allowance until verified eligibility/account sharing. `RM = X * Total_source_currency` only after an actual dated quote/currency/FX source and tax basis. No USD/SGD/MYR conversion invented. Alerts should be project-only50/80/100% (RM15/24/30 planning equivalents), in actual supported billing currency using approved conversion; recipient/owner/month/expiry pending. A named operator must review costs/abuse during demo and have a non-destructive withdrawal procedure. No automated budget-kill resources or permission grants are activated.

## 10. Remaining blockers and exact future approvals

| Gate | Required decision/evidence | Status |
| --- | --- | --- |
| Code review/publication | Review exact six-path delta, final patch hash/manifest and chosen64KiB/5s/16 +2/8/60 policy; separately authorize any commit/push/stacked PR update | NOT APPROVED; no publication here |
| Full emulator/Windows | Resolve RTDB startup failure without weakening rules/assertions; full16 suite and Windows validation of unpublished patch still need actual execution | BLOCKED/NOT RUN; old CI is not patch proof |
| Abuse posture | Approve L0 bounded-demo residual exposure or separate L1/L2 implementation/infrastructure policy, including quota/log audit tradeoffs | PENDING_EXPLICIT_APPROVAL |
| Official IAM/pricing | Dated actual role definitions, method permissions, region support, currency/SKUs/allowances/FX and adverse sensitivity | BLOCKED by documentation access; no invented values |
| Target identities/config | NEW actual project ID/number/owner, exact region/DB instance ownership, runtime/deployer/claims identities, Hosting origin/API URL and app registrations | PENDING_OPERATOR_INPUT |
| Billing/Blaze/cost | Exact account eligibility/currency/consent, project-only alerts/recipient/expiry, acknowledgment RM30 is not a cap | NOT APPROVED |
| Artifact supply/publication | Approve trusted clean artifact transfer/scan/base digest policy; authorized registry target; actual manifest digest after approved push | NOT APPROVED; local image ID is not registry digest |
| Real security/operations UAT | Actual attached-SA IAM, signed-token/revocation/current tenancy, direct DB deny-all, real CORS/HTTPS/cache, persistence/cold start, abuse/limits, log redaction/retention, backup/rollback/withdrawal and second device | NOT EXECUTED |
| Device Binding / Wallet residual | Device Binding concurrency remains OPEN; Wallet P1 original code/assertions preserved and relevant real tests pass, no permanent-closure claim | No implicit risk waiver; finance/ingress stay disabled |

Future operation order, all **NOT APPROVED**, with no real target values fabricated:

1. Resolve/approve source patch and hardening policies, true external documentation and exact operator/resource manifest. This does not authorize Git publication or cloud writes by implication.
2. Separately approve creation of one NEW independent project under the named owner/org and confirmed supported Singapore resource locations. Project creation itself is a write even if initially free.
3. Billing owner separately approves exact account link/Blaze transition if required, project-only budget/notifications, currency and cost-risk assumptions; no trial/payment activation to discover prices.
4. Approve exact product API/resource list, Firestore Native/RTDB instance names/locations, Hosting/Auth Web registration and rules/index targets. Never deploy Local demo configuration.
5. Approve method-level resource-scoped IAM for dedicated attached runtime/deployer/managed agents and separate claims operator; no keys/Owner/Editor shortcuts or runtime user/claim write.
6. Approve controlled account issuance/role readback and future Android registration when in scope. Credentials use a secure operator channel, never chat/report; no accounts provisioned now.
7. Approve repository/image publication of reviewed current-source artifact, validate immutable registry manifest/config identity/provenance/scan and rollback retention; no mutable-tag-only deployment.
8. Approve the exact Run service/revision/digest, environment pins, worker/scaling/request/billing/ingress parameters and **per-service A1 anonymous platform invocation mechanism** after official/org-policy verification. Firebase bearer does not satisfy a still-private IAM Invoker gate.
9. Approve actual Web configuration/Hosting site release with direct HTTPS backend, exact CORS origin, no API rewrite or untested browser-wide CSP/HSTS. Native clients use the same API and mandatory Auth.
10. Approve concrete real UAT mutations/faults, retention/backup/restore/cold-start and rollback/withdrawal rehearsal. Preserve backend evidence; no project/DB deletion or ledger rewrite as ordinary rollback.

Operators must fill actual project/number, billing account/currency, SA and deployer/claims identities, permissions, API/site/DB URLs, exact invocation policy variant, quotas/worker count, alert destination, image manifest digest, data retention/rollback owner and execution expiry before any future authorization can be concrete. Current selection of A1 does not re-authorize public exposure or charges. There is no approval request to execute these steps during this task.

## 11. Evidence and final status

Exact commands, exit codes, source/wheel/image manifests, all initial failure logs/XML, final results and public-response observations are in the sanitized review evidence bundle. Current-source hashes include the approved Wallet P1 file; all dependency/source invariants are checked. Patched code is only in the isolated review worktree. Original reports/worktrees/CORS are preserved; the historical report correction is an isolated dated copy.

Final preservation comparison PASS: all six original worktree snapshots match byte-for-byte, including HEAD/branch/status/index, tracked diffs and all selected tracked/untracked file hashes. The original three-file CORS patch SHA-256 remains `87d7fa2074af8751140cbad364ed2b67f966cbe6e9387e9fc2ad1963ebd6144a`. The review branch HEAD remains `236a441236bc0ab2d63874f1ef5087dcb811d241`; its index is empty. Of169 original tracked files,167 remain byte-identical, including all20 existing backend test files and all59 Flutter files. Only the two existing files declared above changed; the two new Python files and two review documents are untracked. All34 packaged Python source hashes match the final worktree; all14 final container checks passed.

Code-only review patch: `/tmp/eazy-a1-hardening/A1_Public_API_Hardening_Code_Only.patch`, SHA-256 **`dede9b4008bc10e909fe3d2cee763480ec8ea456371795fa4c8c2d541bd91a20`**; applies to the exact base above. This patch includes only four Python implementation/test files; the complete six-file patch, exact commands, failures, wheel/container results and preservation snapshots are in the accompanying evidence bundle. Patch and file manifests are external so the consolidated report need not contain its own recursive hash.

| File | SHA-256 |
| --- | --- |
| `backend/src/eazy/main.py` | `36bfb3d0de314c70433337d7dfd945e63b7d8c4b72f13b8e90f52924793e39ab` |
| `backend/src/eazy/logging.py` | `47fc61d01f6983fc155eabcd319fb28a9e4f4862ccfae0b01def30898022df82` |
| `backend/src/eazy/staging_security.py` | `81c1b15c9fb567106ce96db0ca401c52762eae5aca82b54b273c0b46ee43db37` |
| `backend/tests/test_staging_security.py` | `ec97f21b97e8357eea53552320942e631f6fd527538ffbe920db80c484199455` |
| `docs/a1-readiness/EaZy_A1_Readiness_Report.md` | `9a9c6b0378e1f11b48e78301276a932fac3aab8f8678eef3b1e30d2a7826e629` |

The consolidated report itself is the sixth path; its final hash and the complete six-file patch hash are recorded in `review-manifest.json` in the bundle. No source approval/publication is implied by these review artifacts. No commit, push, PR mutation/merge, registry upload, Firebase/GCP resource creation, Billing activation, IAM grant, real account provisioning, Cloud Run exposure or deployment occurred. Tests used only synthetic SDK/HTTP fixtures or isolated local demo emulators.

```text
DETERMINATION: PARTIAL
PROPOSED SECURITY CODE / LOCAL REGRESSIONS: PASS
FINAL WHEEL / OFFLINE CONTAINER: PASS (local synthetic cloud boundaries)
FULL AUTH/FIRESTORE/RTDB SUITE: BLOCKED before pytest
CURRENT OFFICIAL IAM / PRICE VERIFICATION: BLOCKED
RM30 FEASIBILITY: INDETERMINATE
REAL CLOUD ACCEPTANCE: NOT EXECUTED
CLOUD WRITES / BILLING / IAM GRANTS / REAL ACCOUNTS / IMAGE PUSHES / DEPLOYS: 0
GIT COMMITS / PUSHES / PR MUTATIONS / MERGES: 0
PR #13 / #14: Draft/open, remote heads unchanged
NEXT STEP: Review proposed patch and residual-risk/operator requirements; no live action authorized
```
