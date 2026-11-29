import '../auth/account_gateway.dart';
import '../auth/account_settings.dart';
import '../alerts/alerts.dart';
import '../reports/reports.dart';

import 'package:flutter/material.dart';

import '../auth/identity_gateway.dart';
import '../core/api_client.dart';
import '../design/components.dart';
import '../design/states.dart';
import '../design/theme.dart';
import '../management/management.dart';
import '../monitoring/monitoring.dart';
import '../pricing/pricing.dart';
import 'capabilities.dart';

class OverviewPage extends StatefulWidget {
  const OverviewPage({
    required this.api,
    required this.profile,
    required this.navigate,
    super.key,
  });
  final ApiClient api;
  final IdentityProfile profile;
  final void Function(ProductPage) navigate;
  @override
  State<OverviewPage> createState() => _OverviewPageState();
}

class _OverviewPageState extends State<OverviewPage> {
  late Future<List<Data>> properties;
  bool get owner => widget.profile.role == 'OWNER';
  @override
  void initState() {
    super.initState();
    refresh();
  }

  void refresh() => setState(() {
    properties = observeRequest(widget.api.records('properties'));
  });
  Future<void> create() async {
    final fields = await editFields(
      context,
      title: 'Create property',
      kind: 'property',
    );
    if (fields == null || !mounted) return;
    await perform(
      context,
      () => widget.api.request('POST', 'properties', body: fields),
    );
    if (mounted) refresh();
  }

  @override
  Widget build(BuildContext context) => FutureBuilder<List<Data>>(
    future: properties,
    builder: (context, snapshot) {
      final ready = snapshot.connectionState == ConnectionState.done;
      final rows = ready && !snapshot.hasError ? snapshot.data : null;
      return ProductBody(
        children: [
          PageHeading(
            owner ? 'Your energy workspace' : 'Your home, in view',
            owner ? 'Manage properties and understand each monitoring point.' : 'See only the homes and monitoring points your Owner has approved.',
            actions: [
              IconButton(
                onPressed: refresh,
                tooltip: 'Refresh overview',
                icon: const Icon(Icons.refresh),
              ),
              if (owner)
                FilledButton.icon(
                  onPressed: create,
                  icon: const Icon(Icons.add),
                  label: const Text('Create property'),
                ),
            ],
          ),
          if (widget.api.environment.isStaging)
            const Padding(
              padding: EdgeInsets.only(bottom: 20),
              child: Notice('Finance unavailable in Staging'),
            ),
          if (!ready)
            const SizedBox(height: 180, child: LoadingView())
          else if (snapshot.hasError)
            ErrorView(message: failure(snapshot.error), onRetry: refresh)
          else ...[
            ResponsiveGrid(
              children: [
                MetricTile(
                  owner ? 'Owned properties' : 'Authorized properties',
                  '${rows!.length}',
                  widget.api.environment.isPreview
                      ? 'Demonstration scope only'
                      : 'Current backend access',
                  icon: Icons.apartment_outlined,
                ),
                const MetricTile(
                  'Electricity usage',
                  'Unknown',
                  'Choose one point to read observed usage',
                  icon: Icons.bolt_outlined,
                ),
                const MetricTile(
                  'Physical supply',
                  'Unknown',
                  'No authenticated physical confirmation',
                  icon: Icons.power_outlined,
                ),
              ],
            ),
            const SizedBox(height: 24),
            SectionCard(
              title: owner ? 'Property workspace' : 'Your approved homes',
              subtitle:
                  'Open a property to view its units and monitoring points.',
              icon: Icons.apartment_outlined,
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  if (rows.isEmpty)
                    Padding(
                      padding: const EdgeInsets.symmetric(vertical: 24),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Icon(
                            owner
                                ? Icons.add_home_outlined
                                : Icons.key_outlined,
                            size: 40,
                            color: EaZyColors.ink2,
                          ),
                          const SizedBox(height: 16),
                          Text(
                            owner
                                ? 'No properties yet'
                                : 'No approved homes yet',
                            style: Theme.of(context).textTheme.titleLarge,
                          ),
                          const SizedBox(height: 8),
                          Text(
                            owner
                                ? 'Create a property, then add your units and freely named monitoring points.'
                                : 'Submit a private invitation code. Access starts after Owner approval.',
                          ),
                        ],
                      ),
                    ),
                  for (final row in rows)
                    ListTile(
                      contentPadding: EdgeInsets.zero,
                      leading: const Icon(Icons.home_work_outlined),
                      title: Text(value(row, 'name')),
                      subtitle: Text(value(row, 'address')),
                      trailing: const Icon(Icons.arrow_forward),
                      onTap: () => Navigator.of(context).push(
                        MaterialPageRoute<void>(
                          builder: (_) => PropertyWorkspace(
                            api: widget.api,
                            propertyId: id(row),
                            owner: owner,
                          ),
                        ),
                      ),
                    ),
                  Align(
                    alignment: Alignment.centerLeft,
                    child: OutlinedButton.icon(
                      onPressed: () => widget.navigate(
                        owner ? ProductPage.properties : ProductPage.join,
                      ),
                      icon: Icon(owner ? Icons.grid_view : Icons.add),
                      label: Text(
                        owner ? 'View properties' : 'Join a property',
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ],
          const SizedBox(height: 24),
          ResponsiveGrid(
            minimum: 300,
            children: [
              SectionCard(
                title: 'Monitoring & data quality',
                subtitle: 'Observed usage stays separate from physical supply and billing.',
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    const StatusPill(
                      'Coverage unverified',
                      icon: Icons.shield_outlined,
                    ),
                    const SizedBox(height: 16),
                    const Text(
                      'Readings may be simulated, absent or stale. Missing periods are unknown. Points are not added into property totals.',
                    ),
                    const SizedBox(height: 16),
                    OutlinedButton(
                      onPressed: () => widget.navigate(ProductPage.monitoring),
                      child: const Text('Choose monitoring point'),
                    ),
                  ],
                ),
              ),
              SectionCard(
                title: 'Pricing without deductions',
                subtitle: 'Review active and scheduled prices for one authorized point.',
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    const StatusPill(
                      'Non-posting preview',
                      icon: Icons.receipt_long_outlined,
                    ),
                    const SizedBox(height: 16),
                    const Text(
                      'Observed subtotals are partial. TNB verification is incomplete; a TNB numeric estimate is unavailable.',
                    ),
                    const SizedBox(height: 16),
                    OutlinedButton(
                      onPressed: () => widget.navigate(ProductPage.pricing),
                      child: const Text('Review point pricing'),
                    ),
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: 24),
          ResponsiveGrid(
            minimum: 300,
            children: [
              SectionCard(
                title: 'Usage reports',
                subtitle: 'Today, the last 7 days and monthly observations for one approved point.',
                child: OutlinedButton.icon(
                  onPressed: () => widget.navigate(ProductPage.reports),
                  icon: const Icon(Icons.bar_chart_outlined),
                  label: const Text('Open point reports'),
                ),
              ),
              if (!widget.api.environment.isStaging)
                SectionCard(
                  title: owner ? 'Point rules & alerts' : 'Your point alerts',
                  subtitle: owner
                      ? 'Configure deterministic rules. Consumption and connectivity are evaluated separately.'
                      : 'View historical detections only for your currently approved monitoring points.',
                  child: OutlinedButton.icon(
                    onPressed: () => widget.navigate(ProductPage.notifications),
                    icon: const Icon(Icons.notifications_none),
                    label: const Text('Open point alerts'),
                  ),
                ),
            ],
          ),
          const SizedBox(height: 24),
          const Notice(
            'Recent account activity is not available as a feed. Open a property to inspect actual requests, tenancies and invitation history.',
          ),
        ],
      );
    },
  );
}

/// Property/point context is fetched through existing scope-filtered routes, never local role claims.
class PointPickerPage extends StatefulWidget {
  const PointPickerPage({
    required this.api,
    required this.owner,
    this.pricing = false,
    this.reports = false,
    this.alerts = false,
    super.key,
  });
  final ApiClient api;
  final bool owner, pricing, reports, alerts;
  @override
  State<PointPickerPage> createState() => _PointPickerPageState();
}

class _PointPickerPageState extends State<PointPickerPage> {
  late Future<List<Data>> properties;
  Future<List<Data>>? points;
  String? propertyId;
  @override
  void initState() {
    super.initState();
    refresh();
  }

  void refresh() => setState(() {
    propertyId = null;
    points = null;
    properties = observeRequest(widget.api.records('properties'));
  });
  void select(String? selected) => setState(() {
    propertyId = selected;
    points = selected == null
        ? null
        : observeRequest(
            widget.api.records('properties/$selected/monitoring-points'),
          );
  });
  @override
  Widget build(BuildContext context) => ProductBody(
    children: [
      PageHeading(
        widget.alerts
            ? 'Point alerts'
            : widget.reports
            ? 'Usage reports'
            : widget.pricing
            ? 'Point pricing'
            : 'Electricity monitoring',
        'Choose a currently authorized property and monitoring point.',
        actions: [
          IconButton(
            onPressed: refresh,
            tooltip: 'Refresh point access',
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      if (widget.reports) ...[
        const Notice(
          'Per-point observed usage is available. Cross-point totals and report exports are not implemented because physical coverage is unverified.',
        ),
        const SizedBox(height: 24),
        ResponsiveGrid(
          children: const [
            MetricTile(
              'Report scope',
              'One point',
              'No overlapping property totals',
              icon: Icons.filter_alt_outlined,
            ),
            MetricTile(
              'Period data',
              'Partial',
              'No complete bill or assessment',
              icon: Icons.calendar_month_outlined,
            ),
          ],
        ),
        const SizedBox(height: 24),
        Wrap(
          spacing: 8,
          children: [
            OutlinedButton.icon(
              onPressed: () => explainFeature(
                context,
                'Report export unavailable',
                'PDF and CSV exports have no implemented backend or approved export contract. No export was generated.',
              ),
              icon: const Icon(Icons.file_download_outlined),
              label: const Text('Export availability'),
            ),
          ],
        ),
        const SizedBox(height: 24),
      ],
      FutureBuilder<List<Data>>(
        future: properties,
        builder: (context, snapshot) {
          if (snapshot.connectionState != ConnectionState.done) {
            return const SizedBox(height: 160, child: LoadingView());
          }
          if (snapshot.hasError) {
            return ErrorView(
              message: failure(snapshot.error),
              onRetry: refresh,
            );
          }
          final rows = snapshot.data!;
          return SectionCard(
            title: 'Property context',
            subtitle: rows.isEmpty
                ? 'No properties are currently authorized. Create a property or request access first.'
                : 'Unit membership does not automatically grant monitoring access.',
            child: Semantics(
              container: true,
              child: DropdownButtonFormField<String>(
                key: ValueKey(propertyId),
                initialValue: propertyId,
                isExpanded: true,
                decoration: const InputDecoration(labelText: 'Select property'),
                items: rows
                    .map(
                      (row) => DropdownMenuItem(
                        value: id(row),
                        child: Text(value(row, 'name')),
                      ),
                    )
                    .toList(),
                onChanged: rows.isEmpty ? null : select,
              ),
            ),
          );
        },
      ),
      const SizedBox(height: 24),
      if (points == null)
        const SectionCard(
          title: 'Monitoring points',
          child: Padding(
            padding: EdgeInsets.symmetric(vertical: 24),
            child: Text(
              'Choose a property to load its authorized points. No readings have been requested.',
            ),
          ),
        )
      else
        FutureBuilder<List<Data>>(
          future: points,
          builder: (context, snapshot) {
            if (snapshot.connectionState != ConnectionState.done) {
              return const SizedBox(height: 180, child: LoadingView());
            }
            if (snapshot.hasError) {
              return ErrorView(
                message: failure(snapshot.error),
                onRetry: () => select(propertyId),
              );
            }
            return SectionCard(
              title: 'Authorized points',
              child: Column(
                children: [
                  if (snapshot.data!.isEmpty)
                    const Padding(
                      padding: EdgeInsets.all(24),
                      child: Text(
                        'No monitoring points in your current scope.',
                      ),
                    ),
                  for (final row in snapshot.data!)
                    Semantics(
                      container: true,
                      child: ListTile(
                        contentPadding: EdgeInsets.zero,
                        leading: const Icon(Icons.bolt_outlined),
                        title: Text(value(row, 'name')),
                        subtitle: const Text(
                          'Coverage unverified · per-point observations',
                        ),
                        trailing: const Icon(Icons.chevron_right),
                        onTap: () => Navigator.of(context).push(
                          MaterialPageRoute<void>(
                            builder: (_) => widget.pricing
                                ? PricingPage(
                                    api: widget.api,
                                    pointId: id(row),
                                    owner: widget.owner,
                                  )
                                : widget.reports
                                ? ReportsPage(api: widget.api, pointId: id(row))
                                : widget.alerts
                                ? AlertsPage(
                                    api: widget.api,
                                    pointId: id(row),
                                    owner: widget.owner,
                                  )
                                : MonitoringPage(
                                    api: widget.api,
                                    pointId: id(row),
                                  ),
                          ),
                        ),
                      ),
                    ),
                ],
              ),
            );
          },
        ),
    ],
  );
}

class MyTenanciesPage extends StatefulWidget {
  const MyTenanciesPage({required this.api, super.key});
  final ApiClient api;
  @override
  State<MyTenanciesPage> createState() => _MyTenanciesPageState();
}

class _MyTenanciesPageState extends State<MyTenanciesPage> {
  late Future<List<Data>> data;
  @override
  void initState() {
    super.initState();
    refresh();
  }

  void refresh() => setState(() {
    data = observeRequest(widget.api.records('tenancies'));
  });
  @override
  Widget build(BuildContext context) => ProductBody(
    children: [
      PageHeading(
        'My tenancies',
        widget.api.environment.isPreview
            ? 'Synthetic tenancy scope held in this tab memory only.'
            : 'Current active access, verified by the backend.',
        actions: [
          IconButton(
            onPressed: refresh,
            tooltip: 'Refresh tenancies',
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      const Notice(
        'Ended or revoked tenancies grant no access. Tenant history after termination is not exposed by the current API.',
      ),
      const SizedBox(height: 24),
      FutureBuilder<List<Data>>(
        future: data,
        builder: (context, snapshot) {
          if (snapshot.connectionState != ConnectionState.done) {
            return const SizedBox(height: 180, child: LoadingView());
          }
          if (snapshot.hasError) {
            return ErrorView(
              message: failure(snapshot.error),
              onRetry: refresh,
            );
          }
          return SectionCard(
            title: 'Active scopes',
            child: Column(
              children: [
                if (snapshot.data!.isEmpty)
                  const Padding(
                    padding: EdgeInsets.all(24),
                    child: Text(
                      'No active tenancies. Submit a join request to an Owner.',
                    ),
                  ),
                for (final row in snapshot.data!)
                  ListTile(
                    contentPadding: EdgeInsets.zero,
                    leading: const Icon(Icons.key_outlined),
                    title: Text('Tenancy · ${value(row, 'status')}'),
                    subtitle: Text(
                      'Units: ${(row['unit_ids'] as List?)?.length ?? 0} · Points: ${(row['monitoring_point_ids'] as List?)?.length ?? 0}\nReference: ${id(row)}',
                    ),
                    trailing: const Icon(Icons.chevron_right),
                    onTap: () => Navigator.of(context).push(
                      MaterialPageRoute<void>(
                        builder: (_) => PropertyWorkspace(
                          api: widget.api,
                          propertyId: value(row, 'property_id'),
                          owner: false,
                        ),
                      ),
                    ),
                  ),
              ],
            ),
          );
        },
      ),
    ],
  );
}

class AccountPage extends StatelessWidget {
  const AccountPage({
    required this.profile,
    required this.identity,
    required this.staging,
    this.api,
    super.key,
  });
  final ApiClient? api;
  final IdentityProfile profile;
  final IdentityGateway identity;
  final bool staging;
  @override
  Widget build(BuildContext context) => ProductBody(
    children: [
      PageHeading(
        'Your account',
        api?.environment.isPreview == true
            ? 'Demonstration persona only. No account, password, ID token or backend role exists.'
            : 'Your account role is verified by the backend. Use a separate login for another role.',
      ),
      if (api?.environment.isPreview == true)
        SectionCard(
          title: 'Demo persona information',
          child: Text(
            'Selected ${profile.role} walkthrough. All data is public and synthetic. Account editing, registration, recovery and privileged actions are disabled. Reload resets demo state.',
          ),
        )
      else if (api != null && identity is AccountIdentityGateway) ...[
        AccountSettings(
          api: api!,
          identity: identity as AccountIdentityGateway,
        ),
        const SizedBox(height: 24),
        SectionCard(
          title: 'Account role',
          child: Text(
            profile.role == 'OWNER'
                ? 'Owner · managed by the backend'
                : 'Tenant · managed by the backend',
          ),
        ),
      ] else
        SectionCard(
          title: 'Identity & access',
          icon: Icons.verified_user_outlined,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              StatusPill(
                profile.role == 'OWNER' ? 'Owner account' : 'Tenant account',
                icon: Icons.person_outline,
              ),
              const SizedBox(height: 20),
              const Text('Account reference'),
              const SizedBox(height: 8),
              SelectableText(profile.uid),
              const SizedBox(height: 20),
              Text(
                staging
                    ? 'Staging · operator-provisioned identity'
                    : 'Local · emulator test identity',
              ),
              const SizedBox(height: 12),
              const Text(
                'Email, display-name editing and account recovery are not supplied by the current profile API.',
              ),
              const SizedBox(height: 20),
              OutlinedButton(
                onPressed: () => explainFeature(
                  context,
                  'Account access',
                  'Ask your project operator to provision or recover an account. The app cannot create accounts or change Owner/Tenant roles.',
                ),
                child: const Text('Get account help'),
              ),
            ],
          ),
        ),
      const SizedBox(height: 24),
      const SectionCard(
        title: 'Preferences',
        subtitle: 'Preview · Not available yet. No preferences are saved.',
        child: Column(
          children: [
            SwitchListTile(
              value: false,
              onChanged: null,
              title: Text('Push notifications'),
              subtitle: Text('Notification integration is unavailable'),
            ),
            ListTile(
              leading: Icon(Icons.language),
              title: Text('Interface language'),
              subtitle: Text('English · additional languages are planned'),
            ),
          ],
        ),
      ),
    ],
  );
}

class FinanceUnavailablePage extends StatelessWidget {
  const FinanceUnavailablePage({this.preview = false, super.key});
  final bool preview;
  @override
  Widget build(BuildContext context) => ProductBody(
    children: [
      PageHeading(
        'Wallets & finance',
        preview
            ? 'Static demonstration · transactions disabled'
            : 'Staging · disabled',
      ),
      Notice(
        preview
            ? 'DEMO MODE — SIMULATED DATA. No wallet balance, posting, payment, top-up or transfer exists in this Preview.'
            : ProductCapabilities.financeReason,
        icon: Icons.lock_outline,
      ),
      const SizedBox(height: 24),
      ResponsiveGrid(
        children: const [
          MetricTile(
            'Personal Wallet',
            'Unavailable',
            'Private funds · no request sent',
            icon: Icons.person_outline,
          ),
          MetricTile(
            'Home Wallet',
            'Unavailable',
            'Scoped shared funds · no request sent',
            icon: Icons.home_outlined,
          ),
        ],
      ),
      const SizedBox(height: 24),
      const SectionCard(
        title: 'Transactions & receipts',
        subtitle: 'Financial simulation is available only in the controlled Local environment.',
        child: Column(
          children: [
            ListTile(
              leading: Icon(Icons.receipt_long_outlined),
              title: Text('No transaction history requested'),
              subtitle: Text(
                'Top-ups, transfers, adjustments and verification are disabled.',
              ),
            ),
            Wrap(
              spacing: 8,
              runSpacing: 8,
              children: [
                FilledButton(onPressed: null, child: Text('Request top-up')),
                OutlinedButton(onPressed: null, child: Text('Transfer credit')),
              ],
            ),
          ],
        ),
      ),
      const SizedBox(height: 24),
      const SectionCard(
        title: 'Billing & credit cycles',
        subtitle: 'Preview · Not available yet.',
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(
              'Assessments, deductions, outstanding charges and refill-cycle percentages are unavailable. No bill, arrears or credit percentage is inferred from a balance.',
            ),
            SizedBox(height: 16),
            OutlinedButton(
              onPressed: null,
              child: Text('Review billing · unavailable'),
            ),
          ],
        ),
      ),
      const SizedBox(height: 24),
      const Notice(ProductCapabilities.concurrency),
    ],
  );
}

class FutureFeaturePage extends StatefulWidget {
  const FutureFeaturePage({required this.page, required this.owner, super.key});
  final ProductPage page;
  final bool owner;
  @override
  State<FutureFeaturePage> createState() => _FutureFeaturePageState();
}

class _FutureFeaturePageState extends State<FutureFeaturePage> {
  String tab = 'All';
  @override
  Widget build(BuildContext context) {
    final page = widget.page;
    final children = <Widget>[
      PageHeading(page.label, switch (page) {
        ProductPage.insights =>
          'Forecasts, anomalies and energy-saving insights in one place.',
        ProductPage.autoTransfer =>
          'Plan a transfer rule for a future approved integration.',
        ProductPage.notifications => 'Account and energy updates, when notification delivery is implemented.',
        ProductPage.supply => 'Device reporting and physical supply are separate kinds of evidence.',
        _ => 'Credit thresholds, usage alerts and delivery preferences.',
      }),
      const Notice(ProductCapabilities.futureReason, icon: Icons.lock_outline),
      const SizedBox(height: 24),
    ];
    switch (page) {
      case ProductPage.insights:
        children.addAll([
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              for (final label in ['All', 'Forecasts', 'Anomalies', 'Insights'])
                ChoiceChip(
                  label: Text(label),
                  selected: tab == label,
                  onSelected: (_) => setState(() => tab = label),
                ),
            ],
          ),
          const SizedBox(height: 24),
          if (tab == 'All' || tab == 'Forecasts') ...[
            ResponsiveGrid(
              children: const [
                MetricTile(
                  'Next-day usage',
                  'Unavailable',
                  'No trained model or forecast endpoint',
                  icon: Icons.wb_sunny_outlined,
                ),
                MetricTile(
                  'Month-end usage & cost',
                  'Unavailable',
                  'No prediction, confidence or estimate',
                  icon: Icons.calendar_month_outlined,
                ),
              ],
            ),
            const SizedBox(height: 24),
            const SectionCard(
              title: 'Model & data readiness',
              child: Column(
                children: [
                  ListTile(
                    title: Text('Model freshness'),
                    trailing: Text('Unknown'),
                  ),
                  ListTile(
                    title: Text('Confidence'),
                    trailing: Text('Unavailable'),
                  ),
                  ListTile(
                    title: Text('Prediction history'),
                    subtitle: Text('No forecasts have been generated.'),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 24),
          ],
          if (tab == 'All' || tab == 'Anomalies') ...[
            SectionCard(
              title: 'Anomaly history',
              subtitle: 'Detection is not implemented. An empty history does not establish normal usage.',
              child: OutlinedButton(
                onPressed: () => explainFeature(
                  context,
                  'Anomaly details',
                  'A future anomaly record needs a real model, observation window, evidence and confidence. No anomaly or model accuracy is being asserted.',
                ),
                child: const Text('View anomaly requirements'),
              ),
            ),
            const SizedBox(height: 24),
          ],
          if (tab == 'All' || tab == 'Insights')
            const SectionCard(
              title: 'Energy-saving insights',
              subtitle: 'No personalized insights are available yet.',
              child: Text(
                'Future insights will identify their observation scope and data limits. AI cannot send electricity-control commands.',
              ),
            ),
        ]);
      case ProductPage.notifications:
        children.addAll([
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              for (final label in ['All', 'Unread', 'Credit', 'Access'])
                ChoiceChip(
                  label: Text(label),
                  selected: tab == label,
                  onSelected: (_) => setState(() => tab = label),
                ),
            ],
          ),
          const SizedBox(height: 24),
          SectionCard(
            title: '$tab notifications',
            subtitle: 'No notification API is connected. This is not evidence that your account has no events.',
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                const Padding(
                  padding: EdgeInsets.symmetric(vertical: 32),
                  child: Icon(
                    Icons.notifications_none,
                    size: 48,
                    color: EaZyColors.ink2,
                  ),
                ),
                const Text(
                  'Notification delivery is not available yet.',
                  textAlign: TextAlign.center,
                ),
                const SizedBox(height: 24),
                ListTile(
                  contentPadding: EdgeInsets.zero,
                  leading: const Icon(Icons.info_outline),
                  title: const Text('Credit & access notification details'),
                  subtitle: const Text(
                    'Read the planned event and privacy requirements',
                  ),
                  trailing: const Icon(Icons.chevron_right),
                  onTap: () => explainFeature(
                    context,
                    'Notification detail · preview',
                    'Future notifications will show source, scope, event time, read state and severity. Credit alerts use 30%, 10% and 0% thresholds. No notification was received or marked read.',
                  ),
                ),
                const Align(
                  alignment: Alignment.centerLeft,
                  child: OutlinedButton(
                    onPressed: null,
                    child: Text('Mark all read · unavailable'),
                  ),
                ),
              ],
            ),
          ),
        ]);
      case ProductPage.autoTransfer:
        children.addAll([
          const SectionCard(
            title: 'Transfer rule preview',
            subtitle: 'Configuration is disabled and is not persisted.',
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                SwitchListTile(
                  value: false,
                  onChanged: null,
                  title: Text('Enable Auto Transfer'),
                  subtitle: Text(
                    'Unavailable until rules and processing are implemented',
                  ),
                ),
                TextField(
                  enabled: false,
                  decoration: InputDecoration(
                    labelText: 'Destination Home Wallet',
                    hintText: 'No destination selected',
                  ),
                ),
                SizedBox(height: 20),
                Text('Trigger threshold · preview range 0–100%'),
                Slider(
                  value: 0,
                  min: 0,
                  max: 100,
                  divisions: 100,
                  onChanged: null,
                  semanticFormatterCallback: _percentage,
                ),
                Text('Transfer amount · preview options'),
                SizedBox(height: 12),
                Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  children: [
                    Chip(label: Text('RM10')),
                    Chip(label: Text('RM20')),
                    Chip(label: Text('RM50')),
                    Chip(label: Text('RM100')),
                    Chip(label: Text('Other')),
                  ],
                ),
                SizedBox(height: 16),
                FilledButton(
                  onPressed: null,
                  child: Text('Save rule · unavailable'),
                ),
              ],
            ),
          ),
          const SizedBox(height: 24),
          const Notice(
            'Future transfers must be all-or-nothing and recheck tenancy and funds. A top-up cannot clear an Owner Stop or safety lock. No rule is active.',
          ),
        ]);
      case ProductPage.supply:
        children.addAll([
          ResponsiveGrid(
            children: const [
              MetricTile(
                'Device reporting',
                'Unknown',
                'No selected authenticated device evidence',
                icon: Icons.router_outlined,
              ),
              MetricTile(
                'Confirmed supply',
                'Unknown',
                'Offline never means disconnected',
                icon: Icons.electrical_services_outlined,
              ),
              MetricTile(
                'Desired supply',
                'Unavailable',
                'No controller or command API',
                icon: Icons.power_outlined,
              ),
            ],
          ),
          const SizedBox(height: 24),
          SectionCard(
            title: 'Control & lock status',
            subtitle: 'No commands or lock states are available. No physical switching is enabled.',
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                const ListTile(
                  contentPadding: EdgeInsets.zero,
                  title: Text('Pending command'),
                  subtitle: Text('Unknown · no command history endpoint'),
                ),
                const ListTile(
                  contentPadding: EdgeInsets.zero,
                  title: Text('Owner Stop / credit / safety locks'),
                  subtitle: Text('Unknown · no lock evidence'),
                ),
                if (widget.owner)
                  Wrap(
                    spacing: 8,
                    runSpacing: 8,
                    children: [
                      OutlinedButton(
                        onPressed: () => explainFeature(
                          context,
                          'Manual Stop · unavailable',
                          'Physical Stop requires approved hardware, authenticated commands, confirmation, expiry and safe installation. No command will be sent.',
                        ),
                        child: const Text('Review Stop requirements'),
                      ),
                      OutlinedButton(
                        onPressed: () => explainFeature(
                          context,
                          'Manual Restore · unavailable',
                          'Restore cannot bypass zero credit, Owner Stop or safety restrictions. The controller is not implemented. No command will be sent.',
                        ),
                        child: const Text('Review Restore requirements'),
                      ),
                    ],
                  ),
              ],
            ),
          ),
          const SizedBox(height: 24),
          const Notice(
            'Desired, pending and physically confirmed supply must remain separate. Neither simulated watts nor a device name proves physical coverage.',
          ),
        ]);
      default:
        children.addAll([
          const SectionCard(
            title: 'Credit threshold rules',
            subtitle: 'Preview · these rules are not configured or evaluated.',
            child: Column(
              children: [
                ListTile(
                  leading: Icon(Icons.battery_3_bar),
                  title: Text('30% · low credit'),
                  subtitle: Text('Once per refill cycle · future server rule'),
                ),
                ListTile(
                  leading: Icon(Icons.battery_1_bar),
                  title: Text('10% · very low credit'),
                  subtitle: Text(
                    'Most severe crossing only · future server rule',
                  ),
                ),
                ListTile(
                  leading: Icon(Icons.battery_alert_outlined),
                  title: Text('0% · credit exhausted'),
                  subtitle: Text(
                    'Automatic transfers and control remain unavailable',
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 24),
          const SectionCard(
            title: 'Usage & delivery preferences',
            child: Column(
              children: [
                SwitchListTile(
                  value: false,
                  onChanged: null,
                  title: Text('Usage anomalies'),
                  subtitle: Text('Detection and threshold API unavailable'),
                ),
                SwitchListTile(
                  value: false,
                  onChanged: null,
                  title: Text('Push notifications'),
                  subtitle: Text('FCM delivery is not implemented'),
                ),
                FilledButton(
                  onPressed: null,
                  child: Text('Save preferences · unavailable'),
                ),
              ],
            ),
          ),
        ]);
    }
    return ProductBody(children: children);
  }
}

String _percentage(double value) => '${value.round()} percent, preview only';

class HelpPage extends StatelessWidget {
  const HelpPage({this.preview = false, super.key});
  final bool preview;
  @override
  Widget build(BuildContext context) => ProductBody(
    children: [
      if (preview)
        const Notice(
          "DEMO MODE — SIMULATED DATA. This public walkthrough has no Firebase accounts, backend, payments or physical devices. Persona selection is not authentication. Reload resets memory.",
        ),
      const PageHeading(
        'Help & about EaZy',
        'Electricity monitoring and property management for Owners and Tenants.',
      ),
      const SectionCard(
        title: 'Data & simulation',
        icon: Icons.verified_user_outlined,
        child: Text(
          'Local data comes from development emulators and may be simulated. Staging is a preparation environment, not evidence of live cloud availability. Monitoring coverage and physical supply remain unverified. Partial observed usage is not a complete monthly bill.',
        ),
      ),
      const SizedBox(height: 24),
      SectionCard(
        title: 'Common questions',
        child: Column(
          children: [
            for (final entry in const <String, String>{
              'How do I get an account?': 'Register with email and password, confirm your permanent Owner or Tenant intent, verify your email and complete secure onboarding. Your role cannot be changed from the app.',
              'Why can I not see a property?': 'A Tenant needs an active, Owner-approved tenancy. Unit membership does not imply access to a monitoring point. Refresh access or submit a join request.',
              'Why is a reading unknown?': 'The point may have no accepted observation, a missing interval or unverified physical evidence. Unknown values are never filled with zero.',
              'Is a wallet a real payment account?': 'No. Local wallets use FYP test credit under explicit simulation controls. Finance is disabled in Staging.',
              'Can EaZy switch my electricity?': 'Physical control and automatic cutoff are unavailable. Offline reporting does not mean supply is off.',
              'What happens after access is revoked?': 'The next protected API denial clears scoped pages and dialogs. Reverify the account to load only current authorized scopes.',
              'What if a service is unavailable?': 'Use the page retry for a read. After an uncertain financial result, preserve the original operation key; do not create a duplicate transaction.',
            }.entries)
              ExpansionTile(
                tilePadding: EdgeInsets.zero,
                title: Text(entry.key),
                childrenPadding: const EdgeInsets.only(bottom: 20),
                expandedCrossAxisAlignment: CrossAxisAlignment.stretch,
                children: [Text(entry.value)],
              ),
          ],
        ),
      ),
      const SizedBox(height: 24),
      const Notice(ProductCapabilities.concurrency),
    ],
  );
}
