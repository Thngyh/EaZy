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
    'rate_rm_per_kwh': '0.50',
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
    expect(find.text('Active rate: Not configured'), findsOneWidget);
    expect(find.text('Scheduled rate: RM0.50/kWh'), findsOneWidget);
    expect(find.text('Pricing has not started'), findsOneWidget);
    expect(find.text('Data completeness: PARTIAL'), findsNothing);
    expect(find.text('Preview period: Current month'), findsOneWidget);
    expect(find.textContaining('Non-posting preview'), findsOneWidget);
    expect(find.text('Save scheduled pricing'), findsNothing);
    expect(paths.length, 2);
    expect(paths.every((p) => p.startsWith('GET ')), isTrue);
    expect(paths.any((p) => p.contains('wallet')), isFalse);
    api.close();
  });

  testWidgets(
    'history renders version rates and pending replacement evidence',
    (tester) async {
      final api = pricingApi((request) async {
        final data = policy();
        data['history'] = [
          {
            'version': 2,
            'mode': 'TNB_DOMESTIC_GENERAL',
            'effective_month': '2027-01',
            'rate_rm_per_kwh': null,
            'supersedes_id': 'rev',
          },
          {
            'version': 1,
            'mode': 'CUSTOM_FIXED_RATE',
            'effective_month': '2026-11',
            'rate_rm_per_kwh': '0.50',
            'supersedes_id': null,
          },
        ];
        data['scheduled'] = (data['history'] as List).first;
        return http.Response(
          jsonEncode(request.url.path.endsWith('/pricing') ? data : preview()),
          200,
        );
      });
      await tester.pumpWidget(
        host(PricingPage(api: api, pointId: pointId, owner: false)),
      );
      await tester.pumpAndSettle();
      expect(find.text('Active rate: Not configured'), findsOneWidget);
      expect(find.text('Scheduled rate: TNB unverified'), findsOneWidget);
      await tester.tap(find.text('Rate history (2)'));
      await tester.pumpAndSettle();
      expect(find.text('11/2026 · Version 1'), findsOneWidget);
      expect(
        find.textContaining('01/2027 · Version 2 · Replaced pending version'),
        findsOneWidget,
      );
      api.close();
    },
  );

  testWidgets(
    'month selection requests selected preview without financial writes',
    (tester) async {
      final periods = <String?>[];
      final api = pricingApi((request) async {
        expect(request.method, 'GET');
        expect(request.url.path.contains('wallet'), isFalse);
        if (request.url.path.endsWith('/pricing')) {
          return http.Response(jsonEncode(policy()), 200);
        }
        final period = request.url.queryParameters['period'];
        periods.add(period);
        return http.Response(
          jsonEncode({...preview(), 'period_key': period ?? '2026-10'}),
          200,
        );
      });
      await tester.pumpWidget(
        host(PricingPage(api: api, pointId: pointId, owner: false)),
      );
      await tester.pumpAndSettle();
      await tester.tap(find.text('Preview period: Current month'));
      await tester.pumpAndSettle();
      await tester.tap(find.byTooltip('Switch to input'));
      await tester.pumpAndSettle();
      final picked = DateTime(malaysiaNow().year - 1, 12, 1);
      final context = tester.element(find.byType(DatePickerDialog));
      final text = MaterialLocalizations.of(context).formatCompactDate(picked);
      await tester.enterText(find.byType(TextField), text);
      await tester.tap(find.text('OK'));
      await tester.pumpAndSettle();
      final selected = monthKey(picked);
      expect(periods, [null, selected]);
      expect(
        find.text(
          'Preview period: ${picked.month.toString().padLeft(2, '0')}/${picked.year}',
        ),
        findsOneWidget,
      );
      expect(
        find.text(
          'Observed electricity cost · ${picked.month.toString().padLeft(2, '0')}/${picked.year}',
        ),
        findsOneWidget,
      );
      expect(tester.takeException(), isNull);
      api.close();
    },
  );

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
    expect(find.text('Unrounded RM: 2.875'), findsNothing);
    expect(find.textContaining('Rate history'), findsOneWidget);
    expect(find.textContaining('Scheduled rate:'), findsOneWidget);
    await tester.ensureVisible(find.text('Advanced details'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Advanced details'));
    await tester.pumpAndSettle();
    expect(find.text('Unrounded RM: 2.875'), findsOneWidget);
    expect(find.text('Aggregate revision: 2'), findsOneWidget);
    await tester.scrollUntilVisible(
      find.text('Save scheduled pricing'),
      300,
      scrollable: find.byType(Scrollable).first,
    );
    await tester.pumpAndSettle();
    expect(find.text('Save scheduled pricing'), findsOneWidget);
    expect(paths.length, 2);
    expect(paths.any((p) => p.contains('wallet')), isFalse);
    api.close();
  });
}
