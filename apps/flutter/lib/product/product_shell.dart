import 'package:flutter/material.dart';

import '../auth/identity_gateway.dart';
import '../core/api_client.dart';
import '../design/components.dart';
import '../design/states.dart';
import '../design/theme.dart';
import '../management/management.dart';
import '../wallets/wallets.dart';
import 'capabilities.dart';
import 'feature_pages.dart';
import 'scope_guard.dart';

/// Removing the identity subtree also removes its Navigator, including open forms/dialogs.
class ProductSession extends StatefulWidget {
  const ProductSession({
    required this.api,
    required this.identity,
    required this.profile,
    this.initialPage = ProductPage.overview,
    super.key,
  });
  final ApiClient api;
  final IdentityGateway identity;
  final IdentityProfile profile;
  final ProductPage initialPage;
  @override
  State<ProductSession> createState() => _ProductSessionState();
}

class _ProductSessionState extends State<ProductSession> {
  late ScopeGuardApi scoped;
  late IdentityProfile profile;
  ApiFailure? denial;
  int epoch = 0;
  bool verifying = false;
  @override
  void initState() {
    super.initState();
    profile = widget.profile;
    scoped = ScopeGuardApi(widget.api, invalidate);
  }

  void invalidate(ApiFailure failure) {
    if (!mounted) return;
    setState(() {
      denial = failure;
      epoch++;
    });
  }

  Future<void> verify() async {
    if (verifying) return;
    setState(() => verifying = true);
    try {
      final result = await widget.api.me();
      if (!mounted) return;
      scoped.close();
      setState(() {
        profile = result;
        scoped = ScopeGuardApi(widget.api, invalidate);
        denial = null;
        epoch++;
      });
    } on ApiFailure catch (failure) {
      if (mounted) setState(() => denial = failure);
    } finally {
      if (mounted) setState(() => verifying = false);
    }
  }

  @override
  void dispose() {
    scoped.close();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    if (denial != null) {
      return ProductBody(
        children: [
          const PageHeading(
            'Access changed',
            'Protected pages, forms and previous data have been cleared.',
          ),
          Notice(denial!.message, icon: Icons.lock_outline),
          const SizedBox(height: 24),
          Wrap(
            spacing: 12,
            runSpacing: 12,
            children: [
              FilledButton(
                onPressed: verifying ? null : verify,
                child: Text(verifying ? 'Verifying…' : 'Verify current access'),
              ),
              OutlinedButton(
                onPressed: () async {
                  try {
                    await widget.identity.signOut();
                  } on Exception {
                    if (mounted) {
                      setState(
                        () => denial = const ApiFailure(
                          'Sign-out failed. Previous data remains cleared.',
                        ),
                      );
                    }
                  }
                },
                child: const Text('Sign out'),
              ),
            ],
          ),
        ],
      );
    }
    return ProductShell(
      key: ValueKey(epoch),
      api: scoped,
      identity: widget.identity,
      profile: profile,
      initialPage: widget.initialPage,
    );
  }
}

class ProductShell extends StatefulWidget {
  const ProductShell({
    required this.api,
    required this.identity,
    required this.profile,
    this.initialPage = ProductPage.overview,
    super.key,
  });
  final ApiClient api;
  final IdentityGateway identity;
  final IdentityProfile profile;
  final ProductPage initialPage;
  @override
  State<ProductShell> createState() => _ProductShellState();
}

class _ProductShellState extends State<ProductShell> {
  final navigator = GlobalKey<NavigatorState>();
  final scaffold = GlobalKey<ScaffoldState>();
  ProductPage selected = ProductPage.overview;
  late final ProductPage initialPage;
  bool signingOut = false;
  @override
  void initState() {
    super.initState();
    selected = widget.initialPage.allowed(widget.profile.role)
        ? widget.initialPage
        : ProductPage.overview;
    initialPage = selected;
  }

  bool get owner => widget.profile.role == 'OWNER';
  List<ProductPage> get pages =>
      ProductPage.values.where((p) => p.allowed(widget.profile.role)).toList();

  void navigate(ProductPage page) {
    if (!page.allowed(widget.profile.role)) return;
    scaffold.currentState?.closeDrawer();
    // No hidden screens kept alive between areas; returning performs fresh authorized reads.
    navigator.currentState?.pushNamedAndRemoveUntil(page.route, (_) => false);
    setState(() => selected = page);
  }

  Widget content(ProductPage page) => switch (page) {
    ProductPage.overview => OverviewPage(
      api: widget.api,
      profile: widget.profile,
      navigate: navigate,
    ),
    ProductPage.properties => Padding(
      padding: const EdgeInsets.all(16),
      child: ManagementHome(api: widget.api, profile: widget.profile),
    ),
    ProductPage.monitoring => PointPickerPage(api: widget.api, owner: owner),
    ProductPage.pricing => PointPickerPage(
      api: widget.api,
      owner: owner,
      pricing: true,
    ),
    ProductPage.devices => DeviceCatalog(api: widget.api),
    ProductPage.tenancies => MyTenanciesPage(api: widget.api),
    ProductPage.join => JoinPage(api: widget.api),
    ProductPage.finance =>
      widget.api.environment.isStaging
          ? const FinanceUnavailablePage()
          : WalletHome(api: widget.api, profile: widget.profile),
    ProductPage.reports => PointPickerPage(
      api: widget.api,
      owner: owner,
      reports: true,
    ),
    ProductPage.alerts =>
      widget.api.environment.isStaging
          ? FutureFeaturePage(key: ValueKey(page), page: page, owner: owner)
          : PointPickerPage(api: widget.api, owner: owner, alerts: true),
    ProductPage.notifications =>
      widget.api.environment.analysisEnabled &&
              !widget.api.environment.isStaging
          ? PointPickerPage(api: widget.api, owner: owner, notifications: true)
          : widget.api.environment.isStaging
          ? FutureFeaturePage(key: ValueKey(page), page: page, owner: owner)
          : PointPickerPage(api: widget.api, owner: owner, alerts: true),
    ProductPage.insights =>
      widget.api.environment.analysisEnabled &&
              !widget.api.environment.isStaging
          ? PointPickerPage(api: widget.api, owner: owner, analysis: true)
          : FutureFeaturePage(key: ValueKey(page), page: page, owner: owner),
    ProductPage.account => AccountPage(
      api: widget.api,
      profile: widget.profile,
      identity: widget.identity,
      staging: widget.api.environment.isStaging,
    ),
    ProductPage.help => const HelpPage(),
    ProductPage.supply =>
      widget.api.environment.controlDemoEnabled &&
              !widget.api.environment.isStaging
          ? PointPickerPage(api: widget.api, owner: owner, controlDemo: true)
          : FutureFeaturePage(key: ValueKey(page), page: page, owner: owner),
    _ => FutureFeaturePage(key: ValueKey(page), page: page, owner: owner),
  };
  Future<void> signOut() async {
    if (signingOut) return;
    setState(() => signingOut = true);
    try {
      await widget.identity.signOut();
    } on Exception {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Sign-out failed. Try again.')),
        );
      }
    } finally {
      if (mounted) setState(() => signingOut = false);
    }
  }

  Widget menu({bool compact = false}) => Container(
    width: compact ? 80 : 232,
    decoration: const BoxDecoration(
      color: Colors.white,
      border: Border(right: BorderSide(color: EaZyColors.border)),
    ),
    child: Material(
      color: Colors.white,
      child: SafeArea(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            if (!compact)
              Padding(
                padding: const EdgeInsets.fromLTRB(24, 0, 24, 20),
                child: Text(
                  owner ? 'Owner workspace' : 'Tenant workspace',
                  style: const TextStyle(color: EaZyColors.ink2, fontSize: 13),
                ),
              ),
            Expanded(
              child: NotificationListener<ScrollNotification>(
                onNotification: (notification) {
                  if (notification is ScrollUpdateNotification ||
                      notification is OverscrollNotification) {
                    Tooltip.dismissAllToolTips();
                  }
                  return false; // Keep scrollbar/refresh/accessibility notifications.
                },
                child: ClipRect(
                  key: const ValueKey('navigation-scroll-clip'),
                  child: Material(
                    color: Colors.white,
                    child: ListView(
                      clipBehavior: Clip.hardEdge,
                      padding: const EdgeInsets.symmetric(horizontal: 12),
                      children: [
                        for (final page in pages)
                          Padding(
                            padding: const EdgeInsets.only(bottom: 4),
                            child: compact
                                ? Tooltip(
                                    message: page.label,
                                    excludeFromSemantics: true,
                                    child: IconButton.filledTonal(
                                      key: ValueKey('nav-${page.name}'),
                                      onPressed: () => navigate(page),
                                      isSelected: selected == page,
                                      style: IconButton.styleFrom(
                                        backgroundColor: selected == page
                                            ? EaZyColors.goldSoft
                                            : Colors.white,
                                        foregroundColor: EaZyColors.ink,
                                      ),
                                      icon: Icon(
                                        page.icon,
                                        semanticLabel: page.label,
                                      ),
                                    ),
                                  )
                                : ListTile(
                                    key: ValueKey('nav-${page.name}'),
                                    selected: selected == page,
                                    selectedTileColor: EaZyColors.goldSoft,
                                    selectedColor: EaZyColors.ink,
                                    shape: RoundedRectangleBorder(
                                      borderRadius: BorderRadius.circular(10),
                                    ),
                                    minTileHeight: 48,
                                    leading: Icon(page.icon, size: 21),
                                    title: Text(
                                      page.label,
                                      style: TextStyle(
                                        fontSize: 14,
                                        fontWeight: selected == page
                                            ? FontWeight.w700
                                            : FontWeight.w500,
                                      ),
                                    ),
                                    onTap: () => navigate(page),
                                  ),
                          ),
                      ],
                    ),
                  ),
                ),
              ),
            ),
            Padding(
              padding: const EdgeInsets.all(12),
              child: compact
                  ? IconButton(
                      onPressed: signingOut ? null : signOut,
                      tooltip: 'Sign out',
                      icon: const Icon(Icons.logout),
                    )
                  : OutlinedButton.icon(
                      onPressed: signingOut ? null : signOut,
                      icon: const Icon(Icons.logout, size: 18),
                      label: Text(signingOut ? 'Signing out…' : 'Sign out'),
                    ),
            ),
          ],
        ),
      ),
    ),
  );

  @override
  Widget build(BuildContext context) => LayoutBuilder(
    builder: (context, box) {
      final wide = box.maxWidth >= 1100;
      final rail = box.maxWidth >= 720;
      return Scaffold(
        key: scaffold,
        drawer: rail ? null : Drawer(child: menu()),
        body: Row(
          children: [
            if (rail) menu(compact: !wide),
            Expanded(
              child: Column(
                children: [
                  Container(
                    constraints: const BoxConstraints(minHeight: 72),
                    padding: EdgeInsets.symmetric(
                      horizontal: wide ? 32 : 12,
                      vertical: 12,
                    ),
                    decoration: const BoxDecoration(
                      color: Colors.white,
                      border: Border(
                        bottom: BorderSide(color: EaZyColors.border),
                      ),
                    ),
                    child: Row(
                      children: [
                        if (!rail)
                          IconButton(
                            onPressed: () =>
                                scaffold.currentState?.openDrawer(),
                            tooltip: 'Open navigation',
                            icon: const Icon(Icons.menu),
                          ),
                        Expanded(
                          child: Text(
                            selected.label,
                            style: const TextStyle(
                              fontWeight: FontWeight.w700,
                              fontSize: 18,
                            ),
                          ),
                        ),
                        Tooltip(
                          message: widget.api.environment.isStaging
                              ? 'Staging · finance and device ingress disabled'
                              : 'Local development · simulated data only',
                          child: StatusPill(
                            widget.api.environment.isStaging
                                ? 'Staging'
                                : 'Local',
                            icon: Icons.circle_outlined,
                          ),
                        ),
                        const SizedBox(width: 4),
                        IconButton(
                          onPressed: () => navigate(ProductPage.notifications),
                          tooltip: 'Open notifications',
                          icon: const Icon(Icons.notifications_none),
                        ),
                        if (wide)
                          IconButton(
                            onPressed: () => navigate(ProductPage.account),
                            tooltip: 'Open account',
                            icon: const Icon(Icons.account_circle_outlined),
                          ),
                      ],
                    ),
                  ),
                  Expanded(
                    // Contain the nested route's modal semantics so it cannot
                    // hide the surrounding account navigation/sign-out controls.
                    child: Semantics(
                      container: true,
                      explicitChildNodes: true,
                      child: NavigatorPopHandler<void>(
                        onPopWithResult: (_) => navigator.currentState?.pop(),
                        child: Navigator(
                          key: navigator,
                          onGenerateInitialRoutes: (_, _) => [
                            MaterialPageRoute<void>(
                              settings: RouteSettings(name: initialPage.route),
                              builder: (_) => content(initialPage),
                            ),
                          ],
                          initialRoute: initialPage.route,
                          onGenerateRoute: (settings) {
                            final page = ProductPage.values
                                .where(
                                  (p) =>
                                      p.route == settings.name &&
                                      p.allowed(widget.profile.role),
                                )
                                .firstOrNull;
                            return MaterialPageRoute<void>(
                              settings: settings,
                              builder: (_) => page == null
                                  ? const EmptyView(
                                      title: 'Page unavailable',
                                      message: 'This route is unavailable for your current account. Choose an area from navigation.',
                                    )
                                  : content(page),
                            );
                          },
                        ),
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ],
        ),
        bottomNavigationBar: rail
            ? null
            : NavigationBar(
                selectedIndex:
                    [
                      ProductPage.overview,
                      ProductPage.properties,
                      ProductPage.monitoring,
                      ProductPage.finance,
                    ].contains(selected)
                    ? [
                        ProductPage.overview,
                        ProductPage.properties,
                        ProductPage.monitoring,
                        ProductPage.finance,
                      ].indexOf(selected)
                    : 4,
                onDestinationSelected: (index) => index == 4
                    ? scaffold.currentState?.openDrawer()
                    : navigate(
                        [
                          ProductPage.overview,
                          ProductPage.properties,
                          ProductPage.monitoring,
                          ProductPage.finance,
                        ][index],
                      ),
                destinations: const [
                  NavigationDestination(
                    icon: Icon(Icons.space_dashboard_outlined),
                    label: 'Overview',
                  ),
                  NavigationDestination(
                    icon: Icon(Icons.apartment_outlined),
                    label: 'Properties',
                  ),
                  NavigationDestination(
                    icon: Icon(Icons.bolt_outlined),
                    label: 'Monitoring',
                  ),
                  NavigationDestination(
                    icon: Icon(Icons.account_balance_wallet_outlined),
                    label: 'Finance',
                  ),
                  NavigationDestination(icon: Icon(Icons.menu), label: 'More'),
                ],
              ),
      );
    },
  );
}
