import 'package:flutter/material.dart';
import 'package:flutter/foundation.dart';

import 'auth/identity_boundary.dart';
import 'auth/identity_gateway.dart';
import 'auth/web_emulator_stub.dart'
    if (dart.library.js_interop) 'auth/web_emulator.dart'
    as web_emulator;
import 'core/api_client.dart';
import 'core/environment.dart';
import 'design/states.dart';
import 'design/theme.dart';
import 'design/components.dart';
import 'design/scroll_behavior.dart';
import 'design/localizations.dart';
import 'product/capabilities.dart';
import 'product/navigation.dart';

class EaZyApp extends StatefulWidget {
  const EaZyApp({required this.identity, required this.api, super.key});
  final IdentityGateway identity;
  final ApiClient api;
  @override
  State<EaZyApp> createState() => _EaZyAppState();
}

class _EaZyAppState extends State<EaZyApp> {
  final rootNavigator = GlobalKey<NavigatorState>();
  final navigation = AppNavigationController();
  IdentityGateway get identity => widget.identity;
  ApiClient get api => widget.api;

  Future<void> openDesktopMenu(
    BuildContext anchor,
    List<ProductPage> pages,
  ) async {
    final overlay = rootNavigator.currentState?.overlay;
    if (overlay == null) return;
    final box = anchor.findRenderObject() as RenderBox;
    final surface = overlay.context.findRenderObject() as RenderBox;
    final position = surface.globalToLocal(box.localToGlobal(Offset.zero));
    final selected = await showMenu<ProductPage>(
      context: overlay.context,
      position: RelativeRect.fromLTRB(
        position.dx,
        0,
        surface.size.width - position.dx - box.size.width,
        surface.size.height,
      ),
      items: [
        for (final page in pages)
          PopupMenuItem(
            key: ValueKey('nav-${page.name}'),
            value: page,
            child: Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                Icon(page.icon),
                const SizedBox(width: 12),
                Text(
                  page == ProductPage.properties && !navigation.owner
                      ? 'Property'
                      : page.label,
                ),
              ],
            ),
          ),
      ],
    );
    if (selected != null && mounted) navigation.navigate?.call(selected);
  }

  @override
  Widget build(BuildContext context) => MaterialApp(
    title: 'EaZy',
    locale: const Locale('en'),
    localizationsDelegates: const [EaZyLocalizationsDelegate()],
    navigatorKey: rootNavigator,
    scrollBehavior: const EaZyScrollBehavior(),
    theme: eazyTheme(),
    builder: (context, child) {
      final warning = kIsWeb && api.environment is LocalEnvironment
          ? web_emulator.warningInset()
          : 0.0;
      final height = MediaQuery.sizeOf(context).height;
      return AppNavigationScope(
        controller: navigation,
        child: SafeArea(
          bottom: false,
          child: Column(
            children: [
              Material(
                color: Colors.white,
                child: Container(
                  constraints: const BoxConstraints(minHeight: 64),
                  padding: const EdgeInsets.symmetric(
                    horizontal: 8,
                    vertical: 4,
                  ),
                  decoration: const BoxDecoration(
                    border: Border(
                      bottom: BorderSide(color: EaZyColors.border),
                    ),
                  ),
                  child: Row(
                    children: [
                      TextButton(
                        onPressed: () {
                          if (navigation.home != null) {
                            navigation.home!();
                          } else {
                            rootNavigator.currentState?.pushNamedAndRemoveUntil(
                              ProductPage.overview.route,
                              (_) => false,
                            );
                          }
                        },
                        style: TextButton.styleFrom(
                          minimumSize: const Size(48, 48),
                        ),
                        child: Semantics(
                          label: 'EaZy home',
                          child: ExcludeSemantics(child: Brand()),
                        ),
                      ),
                      const SizedBox(width: 8),
                      if (MediaQuery.sizeOf(context).width >= 720)
                        ValueListenableBuilder<List<ProductPage>>(
                          valueListenable: navigation.destinations,
                          builder: (context, pages, _) => pages.isEmpty
                              ? const SizedBox.shrink()
                              : IconButton(
                                  key: const ValueKey('desktop-menu'),
                                  icon: const Icon(
                                    Icons.menu,
                                    semanticLabel: 'Menu',
                                  ),
                                  onPressed: () =>
                                      openDesktopMenu(context, pages),
                                ),
                        ),
                      if (api.environment.isStaging)
                        Expanded(
                          child: Text(
                            api.environment.sparkLocal
                                ? 'EaZy · STAGING · Simulated funds'
                                : 'EaZy · STAGING · Finance disabled',
                            style: const TextStyle(fontSize: 12),
                            maxLines: 2,
                            overflow: TextOverflow.ellipsis,
                          ),
                        )
                      else
                        const Spacer(),
                      IconButton(
                        onPressed: () {
                          if (navigation.notifications != null) {
                            navigation.notifications!();
                          } else {
                            rootNavigator.currentState?.pushNamed(
                              ProductPage.notifications.route,
                            );
                          }
                        },
                        icon: const Icon(
                          Icons.notifications_none,
                          semanticLabel: 'Notifications',
                        ),
                      ),
                    ],
                  ),
                ),
              ),
              Expanded(
                child: Padding(
                  padding: EdgeInsets.only(
                    bottom: warning > 0 ? (warning + 8).clamp(0.0, height) : 0,
                  ),
                  // Keep route/modal semantics inside the body. A route must not
                  // remove the separately fixed brand header from accessibility.
                  child: Semantics(
                    container: true,
                    explicitChildNodes: true,
                    child: child,
                  ),
                ),
              ),
            ],
          ),
        ),
      );
    },
    // Initial deep links do not go through onUnknownRoute. Resolve known app
    // routes here so refresh keeps /account, behind the same identity boundary.
    onGenerateRoute: (settings) {
      final page = ProductPage.values
          .where((page) => page.route == settings.name)
          .firstOrNull;
      if (page == null) return null;
      return MaterialPageRoute<void>(
        settings: settings,
        builder: (_) => Scaffold(
          body: IdentityBoundary(
            identity: identity,
            api: api,
            initialPage: page,
          ),
        ),
      );
    },
    onUnknownRoute: (settings) => MaterialPageRoute<void>(
      settings: settings,
      builder: (_) => Scaffold(
        body: IdentityBoundary(
          identity: identity,
          api: api,
          initialPage:
              ProductPage.values
                  .where((page) => page.route == settings.name)
                  .firstOrNull ??
              ProductPage.overview,
        ),
      ),
    ),
    routes: {
      '/diagnostics': (_) => _FoundationShell(identity: identity, api: api),
      '/test-admin': (_) => Scaffold(
        body: api.environment.isStaging
            ? const EmptyView(
                title: 'Finance unavailable',
                message:
                    'Simulated finance administration is disabled in Staging.',
              )
            : IdentityBoundary(identity: identity, api: api, testAdmin: true),
      ),
    },
    home: Scaffold(
      body: IdentityBoundary(identity: identity, api: api),
    ),
  );
}

class _FoundationShell extends StatefulWidget {
  const _FoundationShell({required this.identity, required this.api});
  final IdentityGateway identity;
  final ApiClient api;
  @override
  State<_FoundationShell> createState() => _FoundationShellState();
}

class _FoundationShellState extends State<_FoundationShell> {
  int selected = 0;
  late Future<String> health;
  @override
  void initState() {
    super.initState();
    health = observeRequest(widget.api.health());
  }

  @override
  Widget build(BuildContext context) {
    final wide = MediaQuery.sizeOf(context).width >= 720;
    if (selected == 1) {
      return Scaffold(
        body: IdentityBoundary(identity: widget.identity, api: widget.api),
      );
    }
    final pages = [
      FutureBuilder<String>(
        future: health,
        builder: (context, snapshot) {
          if (snapshot.hasError) {
            return ErrorView(
              message: widget.api.environment.isStaging
                  ? 'Staging API unavailable or configuration mismatch.'
                  : 'Local API unavailable.',
              onRetry: () => setState(() {
                health = observeRequest(widget.api.health());
              }),
            );
          }
          if (!snapshot.hasData) {
            return const LoadingView();
          }
          return ProductBody(
            children: [
              const PageHeading(
                'Electricity, in perspective',
                'Property access and per-point monitoring for Owners and Tenants.',
              ),
              SectionCard(
                title: widget.api.environment.isStaging
                    ? 'Staging · cloud preparation'
                    : 'Stage 1 · local foundation',
                icon: Icons.bolt_outlined,
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    Text(snapshot.data!),
                    const SizedBox(height: 12),
                    Text(widget.api.environment.projectId),
                    const SizedBox(height: 24),
                    FilledButton.icon(
                      onPressed: () => setState(() => selected = 1),
                      icon: const Icon(Icons.login),
                      label: const Text('Open your workspace'),
                    ),
                  ],
                ),
              ),
              const SizedBox(height: 24),
              const Notice(
                'Readings may be simulated or unknown. Finance and physical electricity control do not establish real payments or hardware availability.',
              ),
            ],
          );
        },
      ),
      IdentityBoundary(identity: widget.identity, api: widget.api),
      const EmptyView(
        title: 'Not yet implemented',
        message: 'Billing, Auto Transfer, power control and AI belong to later stages.',
      ),
    ];
    return Scaffold(
      body: Row(
        children: [
          if (wide)
            NavigationRail(
              selectedIndex: selected,
              onDestinationSelected: (value) =>
                  setState(() => selected = value),
              labelType: NavigationRailLabelType.all,
              destinations: const [
                NavigationRailDestination(
                  icon: Icon(Icons.home_outlined),
                  label: Text('Foundation'),
                ),
                NavigationRailDestination(
                  icon: Icon(Icons.person_outline),
                  label: Text('Identity'),
                ),
                NavigationRailDestination(
                  icon: Icon(Icons.construction),
                  label: Text('Planned'),
                ),
              ],
            ),
          Expanded(
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: pages[selected],
            ),
          ),
        ],
      ),
      bottomNavigationBar: wide
          ? null
          : NavigationBar(
              selectedIndex: selected,
              onDestinationSelected: (value) =>
                  setState(() => selected = value),
              destinations: const [
                NavigationDestination(
                  icon: Icon(Icons.home_outlined),
                  label: 'Foundation',
                ),
                NavigationDestination(
                  icon: Icon(Icons.person_outline),
                  label: 'Identity',
                ),
                NavigationDestination(
                  icon: Icon(Icons.construction),
                  label: 'Planned',
                ),
              ],
            ),
    );
  }
}
