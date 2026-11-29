import 'dart:async';

import 'package:flutter/material.dart';

import '../core/api_client.dart';
import '../design/components.dart';
import '../design/theme.dart';
import '../product/capabilities.dart';
import '../product/product_shell.dart';
import 'api.dart';
import 'data.dart';
import 'identity.dart';

/// Composition only: all product screens and navigation come from ProductSession.
class PreviewApp extends StatefulWidget {
  const PreviewApp({super.key});
  @override
  State<PreviewApp> createState() => _PreviewAppState();
}

class _PreviewAppState extends State<PreviewApp> {
  final identity = PreviewIdentityGateway();
  late PreviewData data;
  late PreviewApiClient api;
  StreamSubscription<Object?>? subscription;
  int epoch = 0;

  @override
  void initState() {
    super.initState();
    data = PreviewData();
    api = PreviewApiClient(identity, data);
    subscription = identity.changes.listen((_) {
      if (mounted) setState(() => epoch++);
    });
  }

  @override
  void dispose() {
    subscription?.cancel();
    api.close();
    identity.dispose();
    super.dispose();
  }

  void scenario(PreviewScenario? value) {
    if (value == null) return;
    setState(() {
      data.scenario = value;
      data.reset();
      epoch++;
    });
  }

  Widget indicator() => Material(
    color: EaZyColors.goldSoft,
    child: SafeArea(
      bottom: false,
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Text(
              'DEMO MODE — SIMULATED DATA',
              style: TextStyle(fontWeight: FontWeight.bold),
            ),
            const Text(
              'Public synthetic walkthrough. No accounts, services, payments or device control.',
              textAlign: TextAlign.center,
              style: TextStyle(fontSize: 12),
            ),
            Wrap(
              spacing: 8,
              runSpacing: 4,
              crossAxisAlignment: WrapCrossAlignment.center,
              children: [
                TextButton(
                  onPressed: () => identity.select(PreviewPersona.owner),
                  child: const Text('Demo Owner'),
                ),
                TextButton(
                  onPressed: () => identity.select(PreviewPersona.tenant),
                  child: const Text('Demo Tenant'),
                ),
                DropdownButton<PreviewScenario>(
                  value: data.scenario,
                  items: [
                    for (final s in PreviewScenario.values)
                      DropdownMenuItem(
                        value: s,
                        child: Text('Scenario: ${s.name}'),
                      ),
                  ],
                  onChanged: scenario,
                ),
                IconButton(
                  onPressed: () => scenario(data.scenario),
                  tooltip: 'Reset demo data',
                  icon: const Icon(Icons.restart_alt),
                ),
              ],
            ),
          ],
        ),
      ),
    ),
  );

  @override
  Widget build(BuildContext context) => MaterialApp(
    key: ValueKey(epoch),
    title: 'EaZy · Static Demo',
    theme: eazyTheme(),
    onGenerateRoute: (settings) => MaterialPageRoute<void>(
      settings: settings,
      builder: (_) => Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          indicator(),
          Expanded(child: destination(settings)),
        ],
      ),
    ),
  );

  Widget destination(RouteSettings settings) {
    final role = identity.role, uid = identity.uid;
    if (role == null || uid == null) {
      return Scaffold(
        body: ProductBody(
          children: [
            const Brand(),
            const SizedBox(height: 24),
            const PageHeading(
              'Explore EaZy',
              'Choose a demonstration persona. No sign-in or account is created.',
            ),
            SectionCard(
              title: 'One UI, synthetic data',
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  const Text(
                    'Browse properties, rooms, monitoring, monthly cost previews and rule detections. All data is invented. Changes live only in this tab memory and reset on reload.',
                  ),
                  const SizedBox(height: 20),
                  FilledButton(
                    onPressed: () => identity.select(PreviewPersona.owner),
                    child: const Text('Explore as Demo Owner'),
                  ),
                  const SizedBox(height: 12),
                  OutlinedButton(
                    onPressed: () => identity.select(PreviewPersona.tenant),
                    child: const Text('Explore as Demo Tenant'),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 20),
            const Notice(
              'This URL is publicly accessible. A persona or hidden route is not authentication. Never enter real personal information or credentials.',
            ),
          ],
        ),
      );
    }
    final initial =
        ProductPage.values.where((p) => p.route == settings.name).firstOrNull ??
        ProductPage.overview;
    return ProductSession(
      key: ValueKey('$uid-$epoch'),
      api: api,
      identity: identity,
      profile: IdentityProfile(uid, role),
      initialPage: initial,
    );
  }
}
