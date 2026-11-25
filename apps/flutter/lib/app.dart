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
import 'product/capabilities.dart';

class EaZyApp extends StatelessWidget {
  const EaZyApp({required this.identity, required this.api, super.key});
  final IdentityGateway identity;
  final ApiClient api;
  @override
  Widget build(BuildContext context) => MaterialApp(
    title: 'EaZy',
    theme: eazyTheme(),
    builder: (context, child) {
      if (!kIsWeb || api.environment is! LocalEnvironment) return child!;
      final warning = web_emulator.warningInset();
      // Depend on the viewport: the SDK's banner wraps at mobile widths.
      final height = MediaQuery.sizeOf(context).height;
      return Padding(
        padding: EdgeInsets.only(
          bottom: warning > 0 ? (warning + 8).clamp(0.0, height) : 0,
        ),
        child: child,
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
    home: _FoundationShell(identity: identity, api: api),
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
        appBar: AppBar(
          leading: IconButton(
            onPressed: () => setState(() => selected = 0),
            tooltip: 'Back to environment',
            icon: const Icon(Icons.arrow_back),
          ),
          title: Text(
            widget.api.environment.isStaging
                ? 'EaZy · STAGING · Finance disabled'
                : 'EaZy · Development emulators',
          ),
        ),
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
      appBar: AppBar(
        title: Text(
          widget.api.environment.isStaging
              ? 'EaZy · STAGING · Finance disabled'
              : 'EaZy · Development emulators',
        ),
      ),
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
