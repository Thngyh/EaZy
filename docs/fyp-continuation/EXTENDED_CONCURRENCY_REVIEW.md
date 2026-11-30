# Extended join, property-edit and pricing contention

30 November 2026, Asia/Kuala_Lumpur. **OPEN — bounded mitigation, not closure.**
Historical Wallet and Device Binding risks remain OPEN independently.

## Trigger and limits of the failed-run evidence

After genuine firmware compilation and an independently passing portable C++/TLS
contract test, one complete local emulator suite produced39 passed/2 failed:

- `test_real_firestore_concurrent_approval_edits_and_assignment`: duplicate join
  approvals returned[503,503], expected[200,200], before edits/binding were reached.
- `test_real_pricing_preview_isolation_concurrency_and_tenant_revocation`:
  competing price updates returned[503,503], expected[200,409].

All original assertions remain unchanged. This run was not an emulator-startup
failure. Provider logs contain43 `Transaction lock timeout` exception lines;
the phrase occurs86 times across duplicated stack/message contexts, not86 distinct
RPCs. Individual failed HTTP requests were not phase-instrumented in this run.
Its fixture cleanup preceded detailed DB/Auth export, so no full pre-cleanup state
can be reconstructed. Logs/JUnit are retained; do not invent missing snapshots or
claim a subsequent passing run closes those failures.

## Predetermined bounded follow-up, all outcomes retained

The observer executes the unchanged original tests, wraps real SDK phases only to
record/rethrow their results, and captures minimal Auth plus normalized hashed
Firestore records **before fixture cleanup**. Fresh actors/resources per trial,
separate genuine emulator sessions and current frozen SDK2.34.1 are used.
It neither injects aborts nor modifies retry eligibility/budget. These small
nonrandom samples are not controlled performance comparisons or incidence rates.

| Source / patch | Combined join→edit→binding trials | Pricing-CAS trials |
| --- | --- | --- |
| Candidate before extension |3/3 pass|3/3 pass|
| PR17 source32c6f87, same current SDK |3/3 pass|3/3 pass|
| Join/pricing pacing only |1 pass,2 fail at later property edits|3/3 pass|
| Add only reproduced PROPERTY_EDITED pacing |3/3 pass|Not repeated; pricing unchanged|

All21 trial records include pre-cleanup DB/Auth capture and unchanged financial
fingerprints. Original assertions include single tenancy, identical duplicate
approval ID, CAS loser409 and active-binding uniqueness where execution reaches
those checks. No missing failure is replaced by a passing sample.

The two intermediate failures are precisely phase-classified: both competing
property PATCH requests exhausted **five commit Aborted callbacks each**, returning
DATABASE_UNAVAILABLE503. Begin/read completed successfully; no sixth attempt,
begin failure or rollback failure was observed. Property version remained1;
one approved request and one ACTIVE tenancy remained. This is separate from the
historical Device Binding[503,503] issue: these trials failed before binding ran.
All snapshots and original failure rows remain preserved.

Initial sampled candidate naturally recorded13 commit aborts; PR17 recorded16.
After the first extension the sample exposed property-edit exhaustion rather
than proving a global cure. Final combined3 trials still naturally recorded14
aborts while meeting the original contracts. Exact phase counts are retained in
the [sanitized summary](Extended_Concurrency_Summary.json); no causal efficacy or
permanent reliability claim follows from these small samples.

## Exact correction and permanent regression scope

The existing pre-read pacing is opted into only JOIN_DECISION and PROPERTY_EDITED
in ManagementService.run, and the non-posting PricingService.configure write
callback. Wallet/device behavior and the pacing algorithm itself are unchanged.
Other management/read callbacks remain unchanged. Four bounded waits total at
most750ms; the repository/SDK still owns the original five transaction attempts.
There is no outer retry, exception suppression or retry of an uncertain commit.

No pricing algorithm, future-MYT-effective-month rule, ROUND_HALF_UP/Decimal
semantics, immutable rate history, CAS condition, permission, wallet, financial
posting, account-onboarding helper, CORS, security header, dependency or lockfile
changes. Approved management/firestore.py and original39 Wallet P1 tests retain
their exact hashes.

Twenty-one new actual-service regression cases exercise read/commit/mixed aborts,
whole-DB no-op on budget exhaustion, owner-scope revocation, Tenant denial before
transaction/backoff and unchanged uncertain-commit503 behavior for all three
paths. The group plus existing pacing and original Wallet P1 tests executed
**81 passed**. This is injected transport evidence, separate from natural trials.
The final full emulator/unit runs are recorded in the continuation checkpoint;
their outcomes must be reported even if they fail. No rerun-until-green policy.

## Evidence and remaining risk

Private evidence root `/tmp/eazy-fyp2-continuation-20261130` retains:
`m2-complete-emulators.xml`, original command/provider logs,
`extended-candidate-concurrency.json`, `extended-pr17-concurrency.json`,
`extended-mitigated-concurrency.json`, `extended-property-concurrency.json`,
predeclared source-hashed plans and injected-regression JUnit.
The sanitized summary includes exact file hashes; private actors/credentials and
raw provider records stay out of Git. The diagnostic supervisor can exit0 even
when retained original assertions fail; consult each row and failed count.

Remaining blockers: worst-case contention can still exhaust a valid bounded
budget; original failed-run per-request phase/DB capture is absent; samples do
not cover all scheduler/interleaving/load conditions or a historical SDK stack.
No unsafe financial invariant was observed. Green CI, bounded samples or local
backoff do not establish Staging/Production or permanent concurrency readiness.


## Subsequent alert-evaluation failure and final bounded gate

After the property correction, the once-planned full run returned40 pass/1 fail
in the original concurrent AlertService.evaluate test. It raised the same visible
DATABASE_UNAVAILABLE503. That failed run did not have pre-cleanup DB/Auth export;
provider/JUnit evidence is retained and this limitation remains explicit.

A separately predeclared3 unpaced-candidate /3 PR17 /3 paced-candidate alert sample
executed unchanged original assertions. All9 passed, each with real pre-cleanup
Auth/DB capture, exactly2 immutable alert events/evaluation states and unchanged
financial fingerprint. Natural commit aborts remained (3 candidate,5 PR17,4 paced).
This is not proof the failed scenario is permanently resolved or a comparative
performance result. Total extended observations are30, including the earlier21;
the two original whole-suite failures and intermediate property failures remain.

Only AlertService.evaluate opts into the same pre-read pacing. Configuration,
rule thresholds, cooldown, quality, source/epoch, event identity, scope, history
and read-only methods are unchanged. Seven new actual-callback fault cases prove
one immutable event/replay suppression, five-attempt exhaustion/no partial state,
revocation, unchanged uncertain-commit503 and unjoined-Tenant denial. These plus
the prior81 cases executed **88 pass**.

The once-planned final full suite executed **41 pass,0 fail,0 skip**; published
scope non-emulator regression executed **806 pass**. A paused, unpublished M4
control model's28 separate cases were explicitly ignored in that806 count.
No existing test or assertion was changed, skipped or weakened to achieve this.
A later C++ ACK-only enum guard was verified with49 native tests and the genuine
C++/TLS/emulator contract test; it does not change backend transaction source.
The next actual published head must independently execute its complete CI.

The conclusion remains **OPEN / LOCALLY MITIGATED**, not permanent reliability,
Staging acceptance or release readiness. New source manifests identify the exact
selectively published code; all earlier evidence and source versions are retained.
