# Shared Flutter design system

Stage 3 monitoring reuses the existing theme unchanged: responsive metric cards,
text-labelled freshness/simulation, observed-usage history cards and a Material 3
Hourly/Daily/Monthly selector. Unknown supply, unverified coverage and partial data
are explicit. No new asset, chart dependency, financial or switching control is
introduced. See [implemented UI behavior](STAGE_3_TELEMETRY.md).

Stage 1 sources implement the verified palette, Material 3 theme, shared panels/
states and a minimal responsive development shell. Review follow-up validates the
SDK, analysis and existing widget tests through GitHub Actions; platform font
availability and a full accessibility review remain separate unverified work. No
FYP1 application source/assets or new business UI were imported.

## APPROVED REQUIREMENTS

Preserve the existing Flutter yellow/white Material 3 design language, Arial,
responsive layouts and reusable widgets for Owner Web, planned Owner Android and
Tenant Android. Product status must distinguish estimates, test top-ups and
unconfirmed physical control. See [flows](FRONTEND_SCREEN_FLOW.md).

## Verified source and tokens

Read-only source:
[FYP1 theme.dart](https://github.com/Thngyh/eazy-local/blob/codex/property-tenant-management/mobile/lib/src/theme.dart)
on `codex/property-tenant-management`; fetched blob
`1e66bc1871d4f93e27d959d156121473a610eb0c`. It confirms `useMaterial3: true`,
`fontFamily: 'Arial'`, white surfaces and the following literal tokens. No source
code or assets are imported into FYP2 at Stage 0.

| Token | Verified value | Intended use |
| --- | --- | --- |
| Gold | `#F4B400` | Brand accents, focus border |
| Gold Dark | `#DFA400` | Darker brand accent |
| Gold Soft | `#FFF1BF` | Selected navigation indicator |
| Gold Pale | `#FFF9E8` | Gentle highlight surface |
| Warm Background | `#FFFDF7` | Scaffold background |
| Ink | `#1F2328` | Primary text, primary filled-button background |
| Secondary ink | `#434A54` | Secondary text |
| Muted | `#6C7480` | Muted labels |
| Border | `#E3E6EA` | Card/input boundaries |
| Muted surface | `#F5F6F7` | Neutral surface |
| Success / soft | `#18794E` / `#E7F6EE` | Positive status |
| Danger / soft | `#C23838` / `#FCEAEA` | Errors and stop actions |
| Warning / soft | `#B86500` / `#FFF0DC` | Warnings |
| Surface | `#FFFFFF` | Cards, inputs and app bars |

Additional verified source styles: cards have 16px radius, border, zero elevation;
inputs have 12px radius, 14px horizontal/vertical padding and a 2px gold focused
border. Navigation bar height is 72px with a Gold Soft selection indicator and
11px labels. Filled buttons are Ink with white text, 18×14 padding and 11px
radius; outlined buttons use Ink, Border, 16×13 padding and 11px radius. App bars
are white with Ink foreground. These are verified reference styles, not permission
to reuse unrelated FYP1 behaviors or assume every token meets accessibility goals.

## IMPLEMENTATION PROPOSALS

Stage 1 review follow-up re-fetched the same verified FYP1 theme blob and restored
all 16 literal color tokens, explicit light scheme, app-bar scrolled elevation,
surface tints, input border, navigation label selection/weights, filled/outlined
button configuration and divider color. Literal token parity is checked against
the read-only reference; runtime/format validation remains reported separately.
This restores the approved reference design without importing business behavior.

Expose semantic Flutter theme extensions and shared components, avoiding copied
literal colors in screens. Use a spacing scale of 4/8/12/16/24/32 logical pixels,
subject to responsive review. Propose phone bottom navigation, wider navigation
rail/sidebar and content-width constraints; breakpoints should follow measured
layout needs rather than device names. Preserve feature parity where platforms
are approved without claiming Owner Android is already implemented.

Reusable components: account/scope switcher without role switching, metric card,
usage chart with accessible data table, credit meter, wallet transaction row,
estimate label, tenancy status, device connectivity badge, desired/actual control
panel, confirmation dialog, empty state, validation summary and retry indicator.

Money is formatted as RM from integer sen. Percentages are display-only and
capped at 100%; exact balance remains visible. Include the refill-cycle context
and pending/outstanding charges where applicable. Never infer credit or electrical
state from a color alone. Use status text and icons alongside color.

Monitoring Point form asks for Owner-entered name and relevant configuration,
without a required circuit-type selection. Coverage information describes verified
installation scope separately. No Both-role action, Emergency Override or payment
gateway success screen may appear.

Show device connectivity and confirmed electrical state separately. Example:
“Device offline · Last confirmed supply on at …”; for an unanswered stop,
“Stop requested · awaiting device confirmation.” Command acceptance is never
presented as confirmed disconnection. Test top-ups say “FYP test credit”. TNB
screens say “TNB-based estimate — not an official TNB bill”. Predictions identify
their horizon and confidence/data limitations.

## UNVERIFIED TECHNICAL ASSUMPTIONS

Arial is declared in the historical theme but availability/redistribution on
Android and web is not proven. Validate licensed font delivery or obtain approval
for a documented fallback. No logos, illustrations, screen assets or complete
components beyond the theme above have been audited for reuse. Contrast, keyboard
focus, screen-reader semantics and text scaling need actual rendered checks.

## FUTURE DEPLOYMENT VALIDATION

Check color contrast, 200% text scaling, narrow/wide layouts, keyboard navigation,
screen readers, date/money formatting and slow/offline states on supported web
and Android devices. Any reused asset needs provenance and a recorded review.
