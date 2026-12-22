import 'package:flutter/material.dart';

import '../auth/identity_gateway.dart';
import '../core/api_client.dart';
import '../design/components.dart';
import '../design/states.dart';
import 'capabilities.dart';
import 'scope_guard.dart';
import 'navigation.dart';
import 'property_pages.dart';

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
  ProductPage selected = ProductPage.overview;
  AppNavigationController? controller;
  bool get owner => widget.profile.role == 'OWNER';
  List<ProductPage> get primary => [
    ProductPage.overview,
    ProductPage.properties,
    ProductPage.finance,
    if (owner) ProductPage.tenants,
    ProductPage.account,
  ];
  @override
  void initState() {
    super.initState();
    if (primary.contains(widget.initialPage)) selected = widget.initialPage;
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    controller = AppNavigationScope.maybeOf(context);
    controller?.home = home;
    controller?.notifications = notifications;
    controller?.navigate = navigate;
    controller?.owner = owner;
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) controller?.destinations.value = primary;
    });
  }

  void home() => navigate(ProductPage.overview);
  void notifications() {
    navigator.currentState?.pushNamed(ProductPage.notifications.route);
  }

  void navigate(ProductPage page) {
    if (!primary.contains(page)) return;
    if (selected == page) {
      navigator.currentState?.popUntil((r) => r.isFirst);
      return;
    }
    navigator.currentState?.pushNamedAndRemoveUntil(page.route, (_) => false);
    setState(() => selected = page);
  }

  @override
  void dispose() {
    if (controller?.home == home) controller?.home = null;
    if (controller?.notifications == notifications) {
      controller?.notifications = null;
    }
    if (controller?.navigate == navigate) {
      controller?.navigate = null;
      final destinations = controller?.destinations;
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (controller?.navigate == null) destinations?.value = [];
      });
    }
    super.dispose();
  }

  Widget content(ProductPage page) => switch (page) {
    ProductPage.overview =>
      owner
          ? V2Properties(api: widget.api, home: true)
          : TenantProperty(api: widget.api),
    ProductPage.properties =>
      owner
          ? V2Properties(api: widget.api)
          : TenantProperty(api: widget.api, usage: true),
    ProductPage.monitoring when !owner => TenantProperty(
      api: widget.api,
      usage: true,
    ),
    ProductPage.finance => V2WalletDirectory(api: widget.api, owner: owner),
    ProductPage.tenants when owner => V2TenantDirectory(api: widget.api),
    ProductPage.account => V2Account(
      api: widget.api,
      identity: widget.identity,
      profile: widget.profile,
    ),
    ProductPage.notifications => V2Inbox(api: widget.api, owner: owner),
    _ => const EmptyView(
      title: 'Page unavailable',
      message: 'Open a function from its current Property context.',
    ),
  };
  Route<void> route(RouteSettings settings) {
    final page = ProductPage.values
        .where(
          (p) => p.route == settings.name && p.allowed(widget.profile.role),
        )
        .firstOrNull;
    return PageRouteBuilder<void>(
      settings: settings,
      pageBuilder: (_, _, _) => content(page ?? ProductPage.overview),
      transitionDuration: Duration.zero,
      reverseTransitionDuration: Duration.zero,
    );
  }

  @override
  Widget build(BuildContext context) => LayoutBuilder(
    builder: (context, box) {
      final wide = box.maxWidth >= 720;
      return Scaffold(
        appBar: wide && controller == null
            ? AppBar(
                leading: PopupMenuButton<ProductPage>(
                  tooltip: 'Menu',
                  icon: const Icon(Icons.menu),
                  onSelected: navigate,
                  itemBuilder: (_) => [
                    for (final page in primary)
                      PopupMenuItem(
                        key: ValueKey('nav-${page.name}'),
                        value: page,
                        child: Text(
                          page == ProductPage.properties && !owner
                              ? 'Property'
                              : page.label,
                        ),
                      ),
                  ],
                ),
              )
            : null,
        body: Row(
          children: [
            Expanded(
              child: Semantics(
                container: true,
                explicitChildNodes: true,
                child: NavigatorPopHandler<void>(
                  onPopWithResult: (_) => navigator.currentState?.pop(),
                  child: Navigator(
                    key: navigator,
                    initialRoute: selected.route,
                    onGenerateInitialRoutes: (_, _) => [
                      route(RouteSettings(name: selected.route)),
                    ],
                    onGenerateRoute: route,
                  ),
                ),
              ),
            ),
          ],
        ),
        bottomNavigationBar: wide
            ? null
            : NavigationBar(
                selectedIndex: primary.indexOf(selected),
                onDestinationSelected: (i) => navigate(primary[i]),
                destinations: [
                  for (final page in primary)
                    NavigationDestination(
                      key: ValueKey('nav-${page.name}'),
                      icon: Icon(page.icon),
                      label: page == ProductPage.properties && !owner
                          ? 'Property'
                          : page.label,
                    ),
                ],
              ),
      );
    },
  );
}
