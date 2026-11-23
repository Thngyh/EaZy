import 'package:flutter/material.dart';

import 'auth/identity_boundary.dart';
import 'auth/identity_gateway.dart';
import 'core/api_client.dart';
import 'design/states.dart';
import 'design/theme.dart';

class EaZyApp extends StatelessWidget {
  const EaZyApp({required this.identity, required this.api, super.key});
  final IdentityGateway identity;
  final ApiClient api;
  @override
  Widget build(BuildContext context) => MaterialApp(
    title: 'EaZy',
    theme: eazyTheme(),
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
          return EmptyView(
            title: widget.api.environment.isStaging
                ? 'Staging · cloud preparation'
                : 'Stage 1 · local foundation',
            message:
                '${snapshot.data}\n${widget.api.environment.projectId}\nProperty and tenancy management is available after sign-in in Identity.',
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
