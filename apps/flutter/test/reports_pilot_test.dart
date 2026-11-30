import 'package:eazy/reports/reports.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'management_test.dart' show apiWith, host, json;
import 'reports_alerts_test.dart' show preview;

void main() {
  for (final width in [390.0, 1100.0]) {
    testWidgets(
      'pilot report separates synthetic usage from simulator pricing at $width',
      (tester) async {
        tester.view.physicalSize = Size(width, 1400);
        tester.view.devicePixelRatio = 1;
        addTearDown(tester.view.resetPhysicalSize);
        addTearDown(tester.view.resetDevicePixelRatio);
        final api = apiWith((request) async {
          if (request.url.path.endsWith('/billing/preview')) {
            return json(preview());
          }
          if (request.url.path.endsWith('/alerts')) {
            return json({'items': <Map<String, Object?>>[]});
          }
          return json({
            'provenance': 'PZEM_PILOT',
            'data_origin': 'SYNTHETIC_TEST',
            'items': [
              {
                'local_label': 'Synthetic baseline',
                'observed_kwh': '0',
                'delta_count': 0,
                'revision': 1,
              },
            ],
            'next_cursor': null,
          });
        });
        await tester.pumpWidget(host(ReportsPage(api: api, pointId: 'point')));
        await tester.pumpAndSettle();
        expect(find.textContaining('SYNTHETIC TEST'), findsOneWidget);
        expect(
          find.textContaining('Pilot usage is excluded from Stage 5A pricing'),
          findsOneWidget,
        );
        await tester.scrollUntilVisible(
          find.text('Synthetic baseline · Unknown kWh'),
          300,
        );
        expect(find.text('Synthetic baseline · Unknown kWh'), findsOneWidget);
        expect(find.text('Synthetic baseline · 0 kWh'), findsNothing);
        expect(tester.takeException(), isNull);
        await tester.pumpWidget(const SizedBox());
        api.close();
      },
    );
  }
}
