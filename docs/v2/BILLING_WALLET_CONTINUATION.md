# Billing, wallets and consumer UI continuation

**V2.0 update (23 December 2026):** the subsequent Spark Staging integration
and month rollover/concurrent bill payment regressions were merged in PR #22
and PR #23. Native Android FCM registration and bounded Spark jobs are now
implemented for the dedicated project; Local inbox simulation remains separate.
See [current status and evidence](CURRENT_STATUS.md) and the
[Spark presentation runbook](SPARK_PRESENTATION_RUNBOOK.md). The dated checks
below are retained as their original evidence.

21 December 2026 (Malaysia). Official `feat/eazy-v2-implementation`, PR #21.
The user-confirmed decisions are recorded in the
[Master Specification amendment](MASTER_SPECIFICATION.md#approved-billing-and-ui-amendments--21-december-2026).
Scope is the isolated Local Demo ledger and the official Flutter application.

## Charging and manual payments

The first effective price can start during the current month. Telemetry records
the first eligible checkpoint as an immutable activation baseline inside the
existing acceptance transaction. Subsequent eligible cumulative usage is billed.
Prior readings and the delta crossing activation are excluded. Rate changes
continue to start at a future Malaysian month boundary. Previously unverified
TNB selections can be activated by the Owner with a verified revision when no
bill or earlier activation exists. Historical billed periods remain immutable.

The aggregate keeps recorded usage for monitoring and gap-free, wholly allocated
usage for billing. Cross-boundary readings and gap usage stay visible as excluded
evidence. Historical aggregates whose gap amounts cannot be separated remain
blocked for review. Quarantine and unverified meter provenance remain enforced.

The Home Wallet pays newly assessed current electricity charges. Month close
adds the final differential assessment and creates any remaining outstanding
balance with a seven-day due date. It performs no additional debit. Verified
same-period excess collection may still be credited back to Home under the
existing refund rule. Personal and Home top-ups and manual transfers only fund
their selected wallet. Manual adjustment is disabled for V2 Properties and
removed from normal Flutter navigation. The historical legacy-schema adjustment
contract and its audit records are retained for compatibility.

`POST /api/v1/properties/{id}/bills/pay` accepts distinct closed unpaid `bill_ids`
(1–50), the displayed integer `expected_total_sen` and an `idempotency_key`.
The backend verifies current Property access and the exact selected total inside
the transaction. Tenant payments debit the current actor's Personal Wallet.
Owner payments debit the Property Home Wallet. All selected debts are paid in
one balanced posting or the request fails with no debt settlement. Replay uses
the same transaction ID. Shared bill details retain payment amounts and dates;
other Tenants' private payment and wallet information stay filtered.

## TNB tariff evidence

The internal Domestic General calculator has the following verified RP4 sources.

- [Energy Commission tariff schedule, July 2025–December 2027](https://myenergystats.st.gov.my/documents/d/guest/tariff-tnb-pdf-1)
  establishes the energy, capacity, network and retail rates.
- [Energy Commission EEI table](https://www.st.gov.my/sites/default/files/2026-10/Q19---Insentif-cekap-tenaga-%28Final%29.pdf)
  and the [Malaysia Energy Literacy training material](https://www.melp.my/sites/default/files/2025-09/Tariff-Literacy.pdf)
  verify the whole-month usage band incentive, including the 240 kWh example.
- [TNB protection announcement](https://www.tnb.com.my/announcements/peningkatan-aras-perlindungan-hingga-800kwj-pelanggan-terima-kredit-pro-rat)
  specifies the temporary 800 kWh exemption for September–December 2026.
- [Energy Commission December AFA notice](https://www.st.gov.my/sites/default/files/2026-12/Notis-Kadar-AFA-bagi-Bulan-Disember-2026.pdf)
  specifies RM0.0379/kWh for December and RM0.0360/kWh for November.
- [TNB renewable-energy fund](https://www.tnb.com.my/kumpulan-wang-tenaga-boleh-baharu-kwtbb)
  describes the contribution and usage exemption. [Royal Malaysian Customs
  electricity guidance](https://mysst.customs.gov.my/assets/document/Industry%20Guides/GI/PERKHIDMATAN%20PENGHANTARAN%20DAN%20PENGAGIHAN%20ELEKTRIK%2027022024.pdf)
  describes service tax and taxable usage. The training material includes itemized
  electricity calculation examples.

Live assessments use energy, capacity, network and EEI. Close includes applicable
retail, AFA, KWTBB and SST. EaZy uses a separate calendar-month internal bill and
rounds a cumulative amount to whole sen using Decimal HALF_UP; displayed
components reconcile with the total. Actual utility billing cycles, external
account adjustments and special location/tax categories may differ. This is
independent project billing, with no official utility account or tax remittance.

The runtime AFA table contains only the two months supported by the cited notice.
When AFA applies in another month, close explicitly reports unverified AFA; the
worker continues independent current-period assessment. Maintain this table
centrally with each new official monthly notice and a checked calculation vector.
The current temporary protection ends in December 2026. Review subsequent
official notices before changing the dated tariff or protection rules.

## Consumer experience

Official EaZy keeps the shared yellow/white Material theme, native Flutter
widgets and role workspace. The outstanding payment view uses closed-bill
checkboxes with the wallet source, running total and a deliberate confirmation.
Bill summary and itemized components have distinct frames. Pricing and usage
show plain values and explanatory status; engineering provenance is available in
advanced details. Help, draft terms and privacy are grouped into readable cards
with a restrained gold introduction. The supplied prototype and payment reference
images informed the display hierarchy. The design-taste-frontend principles
were applied to the existing app; its static marketing-website HTML gate does not
describe a Flutter-rendered authenticated application.

## Local verification and remaining decisions

- The targeted Firebase Auth, Firestore and RTDB emulator scenario passed with
  synthetic Owner and Tenant identities. It verifies independently funded
  wallets, an explicit Personal-to-Home transfer, cumulative TNB usage
  charging, month close, a Home top-up that leaves debt outstanding, and a
  Personal Wallet repayment with exactly-once posting on repeated submission.
- The Flutter suite passed 261 tests. The final focused mobile-width review
  passed three tests and visually checked the outstanding payment screen and
  framed terms at a 390-pixel viewport with illustrative data. Flutter analysis
  and the development JavaScript web build passed. The wasm dry-run reported
  the existing Firebase Database web interop incompatibility and the build
  emitted a Cupertino font warning.
- The final non-emulator backend suite passed 1,011 tests (62 emulator tests
  deselected). Ruff, mypy and repository safeguards passed. The targeted backend
  billing and supply-worker suite passed 36 tests after
  adding prior-month recovery for an aggregate that had never been assessed.
  Full emulator contention acceptance and Windows native compilation remain
  open. No live wallet, utility account, cloud or physical device was used.
- The user approved archiving Properties with remaining Home Wallet credit.
  The exact retained balance, monthly bills and transaction history remain
  visible to the Owner in Archived Properties. The Owner makes any refund
  arrangements independently. Outstanding debts and active dependencies must
  still be resolved before archiving. Archived wallets are unavailable for new
  postings and are excluded from the active wallet list. Existing open
  assessments remain available as the last recorded assessment; archiving
  stops subsequent billing assessments. The archived finance view is read-only.
  Verification: 94 focused backend tests, 17 V2 Flutter widget tests (including
  a retained balance and bill history at 390-pixel width), Flutter analysis,
  Ruff, mypy and the targeted Firebase funding/archiving race passed.

## Consumer navigation and receipt update — 22 December 2026

The user approved simultaneous rental memberships, including Properties owned
by different Owners. The per-Property membership guard still prevents duplicate
active tenancies. Ending one tenancy immediately revokes access for that
Property; remaining memberships and the Personal Wallet stay accessible.

The Owner Home contains property cards and Add Property. Wallet and Tenants
are primary destinations. Tenant Property lists joined properties and supplies
an Add Property / Join Code flow. The Tenant Wallet exposes independent Personal
and named Home Wallet destinations. At desktop widths starting at 720 logical
pixels, the header menu provides all role destinations without a persistent
navigation rail. The Home title uses 28 logical pixels with weight 900.

The receipt success page uses the posted ledger receipt, shows the selected
Property, amount, date/time and transaction reference, and downloads a locally
generated PDF. Transaction history displays date/time above the transaction purpose, signed amount on the right and wallet/charge type beneath. Tap the entire entry to open its receipt.
The PDF uses a locally bundled Noto Sans SC regular instance from the OFL-licensed
[Google Fonts source](https://github.com/google/fonts/tree/main/ofl/notosanssc)
for Chinese and Latin Property names. The license accompanies the asset.
Profile updates are revision-checked and self-only; gender, birth date and a
bounded JPEG/PNG photo are optional. Owners see only the photo, display name
and Property of active tenants in the directory.

The notification inbox now hosts attention notices. Its per-account push consent
endpoint and authorized payload preview cover all available notification
categories; actual FCM registration and external sending remain pending the
approved future Firebase setup. Local preview does not claim delivery.

Validation: 1,014 non-emulator backend tests and 263 Flutter tests passed, with
the additional final-width navigation, receipt and rendered Chinese-name PDF
review. All checks use local synthetic data.

The subsequent transaction-history reference was applied with a compact Malaysian
date/time heading, a named transfer and right-aligned signed amount, and a wallet
type subtitle. The 60-test focused UI/presentation/receipt suite passed.

The targeted genuine Firebase emulator test passed for cross-Owner memberships, named Home Wallet transfer, receipt history, local push preference and independent tenancy revocation. The updated local app was restarted after exporting and restoring the existing emulator data.
