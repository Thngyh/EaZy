import 'package:flutter/material.dart';

import '../core/api_client.dart';
import '../design/states.dart';
import 'management.dart' show Data, failure, id, value, version;

/// Dependency/retention review only; no destructive contract is invented.
class PropertyDeletionReview extends StatefulWidget {
  const PropertyDeletionReview({
    required this.api,
    required this.property,
    super.key,
  });
  final ApiClient api;
  final Data property;
  @override
  State<PropertyDeletionReview> createState() => _PropertyDeletionReviewState();
}

class _PropertyDeletionReviewState extends State<PropertyDeletionReview> {
  late Future<Data> review;
  @override
  void initState() {
    super.initState();
    refresh();
  }

  void refresh() {
    review = observeRequest(
      widget.api.request(
        'GET',
        'properties/${id(widget.property)}/deletion-status',
      ),
    );
  }

  @override
  Widget build(BuildContext context) => AlertDialog(
    title: const Text('Property deletion unavailable'),
    content: SizedBox(
      width: 480,
      child: SingleChildScrollView(
        child: FutureBuilder<Data>(
          future: review,
          builder: (context, snapshot) {
            if (snapshot.connectionState != ConnectionState.done) {
              return const SizedBox(height: 160, child: LoadingView());
            }
            if (snapshot.hasError) {
              return Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Text(failure(snapshot.error)),
                  const SizedBox(height: 12),
                  OutlinedButton(
                    onPressed: () => setState(refresh),
                    child: const Text('Retry'),
                  ),
                ],
              );
            }
            final result = snapshot.data!;
            if (result['can_delete'] != false ||
                result['code'] != 'DELETION_POLICY_REQUIRED' ||
                result['dependencies'] is! Map) {
              return const Text(
                'Deletion policy could not be verified. Nothing has been deleted.',
              );
            }
            final dependencies = result['dependencies'] as Map;
            return Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              mainAxisSize: MainAxisSize.min,
              children: [
                Text(value(widget.property, 'name')),
                if (result['property_version'] != version(widget.property))
                  const Text(
                    'This property changed. Close and reload its current details.',
                  ),
                const Text(
                  'A retention and deletion policy must first be approved. Nothing has been deleted.',
                ),
                const SizedBox(height: 12),
                for (final entry in const {
                  'rooms': 'Rooms',
                  'monitoring_points': 'Monitoring points',
                  'device_binding_history': 'Device binding history',
                  'active_tenants': 'Active tenants',
                  'tenancy_history': 'Tenant history',
                  'join_requests': 'Join requests',
                  'invitations': 'Invitations',
                  'wallet_links': 'Wallet links',
                  'audit_history': 'Audit history',
                }.entries)
                  Text(
                    '${entry.value}: ${dependencies[entry.key] == true
                        ? 'Present'
                        : dependencies[entry.key] == false
                        ? 'None found'
                        : 'Unknown'}',
                  ),
                Text(
                  'Financial history: ${result['financial_records'] == true ? 'Present' : 'Unknown; retention review required'}',
                ),
                const Text(
                  'Financial, tenant, device and audit evidence will not be cascade-deleted.',
                ),
              ],
            );
          },
        ),
      ),
    ),
    actions: [
      TextButton(
        onPressed: () => Navigator.pop(context),
        child: const Text('Close'),
      ),
    ],
  );
}
