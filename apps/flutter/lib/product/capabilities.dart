import 'package:flutter/material.dart';

/// Presentation hints only. Current role, scope and feature gates remain server-authoritative.
enum ProductPage {
  overview('Home', Icons.space_dashboard_outlined),
  properties('Properties', Icons.apartment_outlined),
  tenants('Tenants', Icons.people_outline, ownerOnly: true),
  monitoring('Usage', Icons.bolt_outlined),
  pricing('Pricing', Icons.sell_outlined),
  devices('Devices', Icons.router_outlined, ownerOnly: true),
  tenancies('My tenancies', Icons.key_outlined, tenantOnly: true),
  join('Join property', Icons.add_home_outlined, tenantOnly: true),
  finance('Wallet', Icons.account_balance_wallet_outlined),
  reports('Reports', Icons.bar_chart_outlined),
  insights('Energy insights', Icons.auto_awesome_outlined),
  supply('Supply status', Icons.power_settings_new_outlined),
  alerts('Alert rules', Icons.tune_outlined),
  notifications('Notifications', Icons.notifications_none),
  account('Account', Icons.person_outline),
  help('Help & about', Icons.help_outline);

  const ProductPage(
    this.label,
    this.icon, {
    this.ownerOnly = false,
    this.tenantOnly = false,
  });
  final String label;
  final IconData icon;
  final bool ownerOnly, tenantOnly;
  bool allowed(String role) =>
      (role == 'OWNER' || role == 'TENANT') &&
      switch (this) {
        ProductPage.overview ||
        ProductPage.account ||
        ProductPage.notifications ||
        ProductPage.help => true,
        ProductPage.properties || ProductPage.finance => true,
        ProductPage.tenants => role == 'OWNER',
        ProductPage.monitoring ||
        ProductPage.join ||
        ProductPage.tenancies => role == 'TENANT',
        _ => false,
      };
  String get route => '/$name';
}

enum CapabilityState { available, localOnly, future, operatorOnly }

abstract final class ProductCapabilities {
  static const financeReason =
      'Finance is disabled in Staging. No wallet, funding, transfer, adjustment or verifier request is sent.';
  static const futureReason =
      'Preview · Not available yet. This screen does not save settings or send commands.';
  static const concurrency =
      'Wallet concurrency [200, 503] and Device Binding [503, 503] remain open review risks.';
  static CapabilityState state(ProductPage page, {required bool staging}) =>
      switch (page) {
        ProductPage.finance => CapabilityState.localOnly,
        ProductPage.alerts || ProductPage.notifications =>
          staging ? CapabilityState.future : CapabilityState.localOnly,
        ProductPage.insights || ProductPage.supply => CapabilityState.future,
        _ => CapabilityState.available,
      };
}
