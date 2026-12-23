# Spark Staging and HTTPS presentation runbook

23 December 2026. The dedicated Spark project runs real Firebase Auth,
Firestore, RTDB and native Android push while the operator's PC runs FastAPI
and bounded simulated jobs. The temporary Web link is for a controlled FYP
presentation with two pre-provisioned test identities. Standard cloud Staging
packaging is documented in the [historical C2/C3 runbook](../STAGING_RUNBOOK.md).

## Configuration and trust boundaries

Use only the dedicated approved Spark project (`eazy-staging-4aca4`). Check its
Spark plan and current usage in Firebase Console before the demonstration. The
architecture does not require Cloud Run or paid Hosting. It depends on internet
access, free-plan quotas and the operator's running computer. The API and claims
worker use separate impersonated service accounts through operator Application
Default Credentials (ADC); jobs use a separate identity. Retain the existing
deny-all direct database rules and independent onboarding boundary.

| Process | Endpoint | Responsibility |
| --- | --- | --- |
| Private API | HTTPS loopback 18443 | Normal authenticated V2 API and business transactions |
| Claims worker | HTTP loopback, configured port | Independent verified account onboarding |
| Bounded jobs | No inbound listener | Simulated demo payment, billing, notification and optional synthetic readings |
| Presentation gateway | HTTP loopback 18445 | Flutter Web and same-origin scoped /api/v1 proxy |
| Operator-started Quick Tunnel | Temporary HTTPS trycloudflare.com origin | Remote mobile-browser access to gateway |

The gateway verifies signed Firebase ID tokens and requires the exact host and
origin, verified email and an allowlisted UID with the matching OWNER/TENANT role.
It blocks direct administration, onboarding, push-device registration and join
codes that were not generated during the current presentation session. The
existing backend enforces current resource authorization. Gateway invite state
resets on restart; generate a new code if demonstrating a new tenancy.
The Web profile disables self-registration and push-device registration. The
separately configured private Spark Staging app supports account registration
and Android push subject to the approved local configuration.

Actual credentials, service-account identifiers, certificate private keys,
verifier passwords, UID allowlists, compiled configuration and operator logs
remain private and outside Git. Keep the private API, claims worker and emulator
ports away from the public tunnel.

## Prepare the approved operator PC

From the repository root install dependencies:

```powershell
uv sync --project backend --frozen
npm ci --ignore-scripts --no-audit --no-fund
```

The operator needs the existing Firebase configuration, approved service-account
impersonation, private TLS server certificate and matching CA, and two demo
accounts created and verified through the usual Staging onboarding flow. Use
operator ADC with short-lived impersonated credentials. The source rejects
emulator and credential-file environment overrides and the production project.
Use the operator's existing private provisioning files; obtain approved
configuration separately when setting up a new PC.

Configure these process environment variables in the private operator launch
configuration. The same project and correct runtime identity are required.

| Variable | Value / scope |
| --- | --- |
| EAZY_ENV, EAZY_USE_EMULATORS, EAZY_SPARK_LOCAL | staging, false, true |
| FIREBASE_PROJECT_ID, EAZY_STAGING_PROJECT_ID, EAZY_RTDB_PROJECT_ID | Same approved dedicated Spark project |
| EAZY_RTDB_URL | Exact HTTPS Firebase database origin |
| EAZY_RUNTIME_SERVICE_ACCOUNT | API, writer or jobs identity for that process |
| EAZY_SPARK_API_SERVICE_ACCOUNT, EAZY_SPARK_WRITER_SERVICE_ACCOUNT | Distinct approved API and writer service accounts |
| EAZY_SPARK_JOBS_SERVICE_ACCOUNT | Dedicated jobs identity |
| EAZY_ONBOARDING_LOCAL_CALLER_TOKEN | Same private ephemeral secret in API and claims worker |
| EAZY_ONBOARDING_LOCAL_WORKER_URL | Exact HTTP loopback worker endpoint |
| EAZY_ONBOARDING_REGISTRATION_EPOCH | Existing approved registration-cutover epoch (positive Unix seconds) |
| EAZY_WEB_ORIGINS | Exact approved Staging HTTPS origins including the current tunnel origin |
| EAZY_FINANCIAL_SIMULATION, EAZY_TEST_VERIFIER_UIDS | Enable only for the explicit simulated-money profile and approved independent verifier IDs |
| EAZY_CONTROL_DEMO_ENABLED, EAZY_ANALYSIS_ENABLED | Enable for the approved simulation/advisory demonstration as needed |
| EAZY_DEVICE_TELEMETRY_ENABLED | false for Spark Staging |

In separate configured terminals start the claims worker and private API using
`python -m eazy.spark_runtime worker --port <configured-worker-port>` and
`python -m eazy.spark_runtime api --host 127.0.0.1 --port 18443 --cert <server-cert> --key <server-key>`
inside the backend's locked Python environment.

Start bounded jobs with `backend/tools/spark_jobs.py --credentials <private-verifier-json> --minutes 120`.
The private verifier JSON holds its own API key, email and password. For an
authorized test Property, the jobs identity can run
`backend/tools/spark_meter.py --owner-uid <uid> --property-id <id> --power-w 1800 --minutes 120`.
Use the designated synthetic meter binding. Job sessions permit 1–480 minutes;
the presentation example uses 120.

## Build the Web presentation

Create a private Dart-defines JSON file outside the checkout. The relevant
fields are shown with placeholders that the operator must fill with the actual
approved Firebase Web app values:

```json
{
  "EAZY_ENV": "staging",
  "FIREBASE_PROJECT_ID": "eazy-staging-4aca4",
  "EAZY_STAGING_PROJECT_ID": "eazy-staging-4aca4",
  "EAZY_SPARK_TUNNEL": "true",
  "EAZY_API_BASE_URL": "same-origin",
  "EAZY_ACCOUNT_REGISTRATION_ENABLED": "false",
  "EAZY_CONTROL_DEMO_ENABLED": "true",
  "EAZY_ANALYSIS_ENABLED": "true",
  "FIREBASE_API_KEY": "<approved Web API key>",
  "FIREBASE_APP_ID": "<approved Web app ID>",
  "FIREBASE_MESSAGING_SENDER_ID": "<approved sender ID>",
  "FIREBASE_AUTH_DOMAIN": "eazy-staging-4aca4.firebaseapp.com"
}
```

No Local emulator flags or native Spark CA are valid in this Web profile.
From `apps/flutter`, use the pinned SDK:

```powershell
flutter pub get --enforce-lockfile
flutter build web --release --no-pub --dart-define-from-file=<private-defines-json>
```

The default generated Web directory is `apps/flutter/build/web`. The browser
derives the API URL from its actual HTTPS page origin, so the same build can
serve a new temporary hostname.

## Presentation day: launch, verify and stop

On the configured Windows presentation PC use the private Desktop shortcuts
**EaZy Presentation - Start.cmd** and **EaZy Presentation - Stop.cmd**. They were
prepared and tested in read-only live-check mode on this PC; their local files
and credentials are intentionally outside Git. The start helper brings up the
private services, temporary tunnel, scoped gateway and bounded simulation jobs,
then prints the current URL.

For manual operator recovery, start the trusted Cloudflare Quick Tunnel in a
separate terminal targeting `http://127.0.0.1:18445`. Record its generated exact
HTTPS origin and include it in the private API's approved origins. Start the
gateway with the locked Python environment and the following arguments:

```powershell
uv run --project backend --frozen python backend/tools/spark_presentation_gateway.py --origin <exact-https-origin> --web-dir apps/flutter/build/web --allowlist <private-uid-map> --ca <private-ca-cert>
```

The private allowlist JSON maps exactly two verified Firebase UIDs to OWNER and
TENANT. The CA must trust the private API. Use the real origin from the current
operator-owned tunnel. Then:

1. Verify the HTTPS landing page and `/api/v1/health` succeed. Sign in as both
   designated roles and check property scope, simulated credit posting, transfer
   receipt, fresh simulated readings, current cost and responsive layouts.
2. Verify anonymous API requests, admin routes and outside accounts are denied.
3. Share the current link and designated account credentials privately with the
   moderator. Keep the PC and internet connection active. Restarting the
   temporary tunnel can change its URL; share the new one.
4. After the presentation, sign out and stop the owned gateway, synthetic meter,
   jobs and tunnel. Stop the private API/worker separately if no longer needed.

## Verification and troubleshooting

The December 23 rehearsal exercised local and public HTTPS sign-in with real
Firebase identities, request boundary denials, transfer and replay, synthetic
1.8 kW readings and a decreasing Home Wallet balance. The Windows helper's
read-only checks and URL parser passed. A full cold reboot launch and the
moderator's handset still need an event-day check. Current running URLs and
account details are intentionally omitted from Git.

If the API is unreachable, check the PC and network, private API/claims
listeners, TLS CA, exact origin, service-account impersonation and Firebase
quota. An expired worker may leave an operation Pending until the independent
verifier processes it. Preserve authentication and posting rules when retrying.

See [current V2 status](CURRENT_STATUS.md), the
[gateway source](../../backend/tools/spark_presentation_gateway.py),
[gateway tests](../../backend/tests/test_spark_presentation_gateway.py) and
[Staging runtime](../../backend/src/eazy/spark_runtime.py).
