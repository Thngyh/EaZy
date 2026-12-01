# Assistance, implementation explanation and review limits

1 December 2026 (Asia/Kuala_Lumpur). This is an engineering assistance record,
not a claim of independent human authorship or university/supervisor approval.

The user assigns GPT Work planning and Codex implementation. The user supplied
the v2.0 scope and restrictions, selected A1 direct-HTTPS architecture earlier,
approved immutable registration intent and a separate sole claims writer, retained
English/common-punctuation display names, and allowed explicitly unverified board/
GPIO assumptions while hardware outputs remain disabled. These are user decisions;
the model did not approve financialP01–P11, actual cloud access or mains switching.

Codex assisted repository/PR reconciliation, bounded genuine concurrency diagnosis,
the narrow five-budget contention pacing, Local telemetry composition, Python
device queue/client, portable/Arduino firmware, isolated fictional control UI,
ridge/baseline forecasting, statistical review, grounded observed-use advice,
durable mock notifications, test adapters, regression tooling and this evidence
pack. Existing working sources/tests, Wallet P1, CORS, account security, rules,
dependency locks and the Material3 design were preserved rather than reimplemented.

Human review is still needed. The root agent's code inspection, tests and visual
review are **not an independent security review**. No new independent reviewer
was delegated for M4/M5/M6. Historical reviews cover their recorded sources only.
The user must understand the design, review the code and follow university AI-use
disclosure requirements. No participant study, supervisor sign-off, physical test
or actual cloud UAT is fabricated.

## Explain the design in a presentation

```mermaid
flowchart LR
  UI[Flutter Owner / Tenant] --> API[FastAPI: current identity and point scope]
  UI --> AUTH[Local Firebase Auth in this demo]
  API --> DB[Firestore: accepted evidence / ledgers / scoped records]
  WORKER[Independent privileged onboarding worker] --> AUTH
  API --> WORKER
  SIM[Synthetic Python client / software firmware tests] --> TLS[Dedicated Local verified TLS ingress]
  TLS --> DB
  DB --> PROJ[RTDB projection and recovery]
  DB --> ANALYSIS[Bounded point analysis: baselines / ridge / statistics]
  ANALYSIS --> API
  DB --> INTENT[Committed per-recipient notification intent]
  INTENT --> MOCK[Mock delivery after transaction commit]
  HW[Actual hardware validation: pending] -.-> TLS
  FCM[Actual FCM / Cloud: pending approval] -.-> INTENT
```

- Authentication is distinct from authorization: verified claims identify Owner
  or Tenant, while the backend rechecks the current resource/tenancy in operations.
  A stale token is not a permanent access grant. Normal API Auth access is read-only.
- Accepted readings, source/epoch, cumulative energy and quality are separate from
  projection freshness. Missing/offline does not mean zero consumption or supply Off.
  Pilot and simulator evidence cannot silently become billable verified usage.
- A retryable transaction callback has no external delivery. The original adapter
  keeps five attempts; bounded pacing adds no outer retry or uncertain-commit replay.
  Immutable ledger evidence and idempotent financial operation IDs remain separate.
- Forecasting is actually learned ridge regression alongside three simpler baselines.
  Explain the three lag features, training-only scaling, chronological selection,
  rolling one-day observed lags and separate final refit. A baseline can win.
- The target is partial observed allocation, not total household electricity. A
  missing day breaks eligibility; model uncertainty and real-world accuracy remain
  unvalidated. Statistical median/MAD with past-week checks is not an ML fault detector.
- Observed-week/peak advice names this point's actual available observations and
  limitations. It does not identify appliances, promise savings or initiate control.
- Fictional credit and30/10 message examples do not implement a denominator,
  financial cycle or threshold crossing. Desired/pending/delivered/fictionally
  observed states remain distinct from physically confirmed supply, which is UNKNOWN.
- Native/target firmware compilation proves software compatibility, not PZEM/RTC/
  SD/Wi-Fi calibration or physical power-loss durability. No hardware was uploaded.

## Failures to disclose

Preserve original matrix Wallet/Binding503s, intermediate Join/Pricing/Property/
Alert contention failures, initial CI lint failures, firmware original-quality
contract mismatch, browser observer timing issues, M4 layout/schema/semantic
failures, M5 component/type warnings and the original statistical method's16 benign
weekly false positives. Later passing samples do not erase these observations.
Container audit's first mount-permission failure was a test-fixture access issue;
only nonsensitive fixture access was corrected, not the image's non-root boundary.

The known missing pre-cleanup exports/overwritten temporary startup-log directory
are documented in the earlier concurrency report. New targeted critical tests save
sanitized state in `finally`. Full CI log/JUnit downloads remain network-blocked;
exact-head check annotations and local JUnit are available. These limits constrain
the claims that can be made in the FYP report.
