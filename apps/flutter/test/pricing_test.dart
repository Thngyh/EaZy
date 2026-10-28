import 'dart:convert';

import 'package:eazy/core/api_client.dart';
import 'package:eazy/core/environment.dart';
import 'package:eazy/design/theme.dart';
import 'package:eazy/pricing/pricing.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

import 'foundation_test.dart' show TestIdentity;

ApiClient pricingApi(Future<http.Response> Function(http.Request) handler) =>
    ApiClient(LocalEnvironment(), TestIdentity(), client: MockClient(handler));

Widget host(Widget child) => MaterialApp(theme: eazyTheme(), home: child);

const pointId = 'cccccccccccccccccccccccccccccccc';

Map<String, Object?> policy() => {
  'monitoring_point_id': pointId,
  'version': 1,
  'active': null,
  'scheduled': {
    'id': 'rev',
    'mode': 'CUSTOM_FIXED_RATE',
    'effective_month': '2026-11',
  },
  'history': <Object>[],
  'non_posting': true,
};

Map<String, Object?> preview({
  String availability = 'RATE_NOT_EFFECTIVE',
  int? rounded,
}) => {
  'monitoring_point_id': pointId,
  'period_key': '2026-10',
  'interval_start': '2026-09-30T16:00:00Z',
  'interval_end': '2026-10-31T16:00:00Z',
  'calculation_availability': availability,
  'usage_completeness': 'PARTIAL',
  'observed_kwh': '5.75',
  'unrounded_cost_rm': rounded == null ? null : '2.875',
  'rounded_preview_sen': rounded,
  'rate_version_id': rounded == null ? null : 'rev',
  'aggregate_id': 'aggregate',
  'aggregate_revision': 2,
  'algorithm_version': 'custom-preview-v1',
  'warnings': ['UNVERIFIED_COVERAGE'],
  'non_posting': true,
  'calculated_at': '2026-10-28T12:00:00Z',
};

void main() {
  testWidgets('tenant preview is read-only with unavailable cost', (
    tester,
  ) async {
    final paths = <String>[];
    final api = pricingApi((request) async {
      paths.add('${request.method} ${request.url.path}');
      if (request.url.path.endsWith('/pricing')) {
        return http.Response(jsonEncode(policy()), 200);
      }
      return http.Response(jsonEncode(preview()), 200);
    });
    await tester.pumpWidget(
      host(PricingPage(api: api, pointId: pointId, owner: false)),
    );
    await tester.pumpAndSettle();
    expect(find.text('Estimated cost unavailable'), findsOneWidget);
    expect(find.text('Data completeness: PARTIAL'), findsOneWidget);
    expect(find.text('Preview period: Current month'), findsOneWidget);
    expect(find.textContaining('Non-posting preview'), findsOneWidget);
    expect(find.text('Save scheduled pricing'), findsNothing);
    expect(paths.length, 2);
    expect(paths.every((p) => p.startsWith('GET ')), isTrue);
    expect(paths.any((p) => p.contains('wallet')), isFalse);
    api.close();
  });

  testWidgets('owner observes calculated subtotal with rate provenance', (
    tester,
  ) async {
    final paths = <String>[];
    final api = pricingApi((request) async {
      paths.add(request.url.path);
      return http.Response(
        jsonEncode(
          request.url.path.endsWith('/pricing')
              ? policy()
              : preview(availability: 'AVAILABLE', rounded: 288),
        ),
        200,
      );
    });
    await tester.pumpWidget(
      host(PricingPage(api: api, pointId: pointId, owner: true)),
    );
    await tester.pumpAndSettle();
    expect(find.text('Observed subtotal preview: RM2.88'), findsOneWidget);
    expect(find.text('Unrounded RM: 2.875'), findsOneWidget);
    expect(find.text('Aggregate revision: 2'), findsOneWidget);
    expect(find.textContaining('Rate history'), findsOneWidget);
    expect(find.textContaining('Scheduled rate:'), findsOneWidget);
    await tester.drag(find.byType(ListView), const Offset(0, -700));
    await tester.pumpAndSettle();
    expect(find.text('Save scheduled pricing'), findsOneWidget);
    expect(paths.length, 2);
    expect(paths.any((p) => p.contains('wallet')), isFalse);
    api.close();
  });
}
