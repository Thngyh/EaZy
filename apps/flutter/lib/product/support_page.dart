import 'package:flutter/material.dart';

import '../design/components.dart';
import '../design/theme.dart';

enum SupportTopic {
  help('Help Centre', Icons.help_outline),
  terms('Terms and Conditions', Icons.description_outlined),
  privacy('Privacy Policy', Icons.shield_outlined),
  about('About EaZy', Icons.info_outline);

  const SupportTopic(this.title, this.icon);
  final String title;
  final IconData icon;
}

class SupportPage extends StatelessWidget {
  const SupportPage({required this.topic, required this.owner, super.key});
  final SupportTopic topic;
  final bool owner;

  @override
  Widget build(BuildContext context) {
    final (intro, sections) = switch (topic) {
      SupportTopic.help => (
        'Manage your electricity and payments in a few steps.',
        [
          if (owner)
            (
              'Set up a property',
              'Add a property, choose its pricing and connect a supported meter.',
            )
          else
            (
              'Join your rental',
              'Ask your owner for a join code, enter it and wait for approval.',
            ),
          (
            'Read your electricity use',
            'Watts (W) show power right now. Kilowatt-hours (kWh) show how much electricity was used over time. Missing readings may leave a partial total.',
          ),
          (
            'Add wallet credit',
            owner
                ? 'Top up the property’s Home Wallet to make credit available for electricity.'
                : 'Open Wallet → Personal Wallet to top up your Personal Wallet. Choose Transfer to move credit to your Home Wallet.',
          ),
          (
            'Pay an outstanding bill',
            'Open Electricity Bills or Outstanding Payments. Select the bills to pay and confirm the total using your wallet.',
          ),
        ],
      ),
      SupportTopic.terms => (
        'Draft terms for the EaZy demonstration.',
        [
          (
            'Demo funds',
            'Wallet balances and payments are simulated for the project. EaZy does not collect real payments.',
          ),
          (
            'Electricity charges',
            'TNB Rate uses the verified Domestic General tariff for the applicable period. Custom Rate uses the price selected by the owner. EaZy calculates its own bills from recorded, eligible usage. They are independent of official TNB bills.',
          ),
          (
            'Prepaid electricity',
            'Home Wallet credit pays eligible current usage. Personal Wallet funds move only after the tenant confirms a transfer or bill payment. Usage that cannot be verified or assigned is excluded from charges.',
          ),
          (
            'Monthly bills',
            'At month close, any unpaid amount becomes outstanding and is due within seven days. Select and confirm the closed bills you want to pay. Supply demonstrations depend on credit, overdue bills and safety conditions.',
          ),
          (
            'Release status',
            'These draft terms require approval and legal review before public release.',
          ),
        ],
      ),
      SupportTopic.privacy => (
        'How account and property information is handled in the demonstration.',
        [
          (
            'Your account',
            'Use a synthetic identity for the demonstration. Your account information is used to sign in and manage your profile.',
          ),
          (
            'Property access',
            'Owners can access their properties. Tenants can access their current rental. A tenant’s personal balance and private contribution records remain private.',
          ),
          (
            'Record retention',
            'Required financial and audit records are retained after property removal. Access to a rental ends when the tenancy ends.',
          ),
          (
            'Release status',
            'Final privacy terms require review before public release.',
          ),
        ],
      ),
      SupportTopic.about => (
        'EaZy monitors household electricity and helps manage prepaid rentals.',
        [
          (
            'Electricity insights',
            'View recorded usage, current power, estimated costs and alerts. Forecasts require enough suitable historical readings.',
          ),
          (
            'Owner and Tenant workspaces',
            'Owners manage properties, meters and renters. Tenants manage their personal credit and view their current property.',
          ),
          (
            'Demonstration scope',
            'This final-year project uses isolated Demo funds and simulated supply controls. Physical supply requires independent verification.',
          ),
        ],
      ),
    };
    return Scaffold(
      appBar: AppBar(title: Text(topic.title)),
      body: ProductBody(
        children: [
          Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 760),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Container(
                    padding: const EdgeInsets.all(24),
                    decoration: BoxDecoration(
                      color: EaZyColors.goldPale,
                      border: Border.all(color: EaZyColors.goldSoft),
                      borderRadius: BorderRadius.circular(16),
                    ),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Icon(topic.icon, color: EaZyColors.ink, size: 28),
                        const SizedBox(height: 12),
                        Text(
                          topic.title,
                          style: Theme.of(context).textTheme.headlineSmall,
                        ),
                        const SizedBox(height: 8),
                        Text(
                          intro,
                          style: Theme.of(context).textTheme.bodyLarge,
                        ),
                      ],
                    ),
                  ),
                  const SizedBox(height: 16),
                  for (final (title, copy) in sections)
                    Padding(
                      padding: const EdgeInsets.only(bottom: 12),
                      child: SectionCard(
                        title: title,
                        child: Text(
                          copy,
                          style: Theme.of(context).textTheme.bodyLarge,
                        ),
                      ),
                    ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}
