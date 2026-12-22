import 'package:eazy/monitoring/monitoring.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'management_test.dart' show apiWith, host, json;
import 'monitoring_test.dart' show liveData, usageData;

void main() {
  for (final width in [390.0, 1100.0]) {
    for (final scenario in [
      'synthetic',
      'no-data',
      'untrusted-clock',
      'empty',
    ]) {
      testWidgets('pilot $scenario stays explicit at $width', (tester) async {
        tester.view.physicalSize = Size(width, 1400);
        tester.view.devicePixelRatio = 1;
        addTearDown(tester.view.resetPhysicalSize);
        addTearDown(tester.view.resetDevicePixelRatio);
        final data = {
          ...liveData(empty: scenario == 'empty'),
          'provenance': 'PZEM_PILOT',
          'data_origin': scenario == 'synthetic'
              ? 'SYNTHETIC_TEST'
              : 'UNVERIFIED_DEVICE',
          'latest_event': {
            'sensor_status': scenario == 'no-data' || scenario == 'empty'
                ? 'NO_DATA'
                : 'VALID',
            'clock_status': scenario == 'untrusted-clock'
                ? 'RTC_UNTRUSTED'
                : 'RTC_OK',
            'quality': scenario == 'synthetic' ? 'ACCEPTED' : 'STATUS_RECORDED',
            'measured_at': '2026-10-25T04:00:05Z',
          },
        };
        final api = apiWith(
          (request) async => json(
            request.url.path.endsWith('/live')
                ? data
                : usageData(empty: scenario == 'empty'),
          ),
        );
        await tester.pumpWidget(
          host(MonitoringPage(api: api, pointId: 'point')),
        );
        await tester.pumpAndSettle();
        expect(
          find.textContaining(
            scenario == 'synthetic' ? 'SYNTHETIC TEST' : 'PZEM PILOT',
          ),
          findsOneWidget,
        );
        expect(find.textContaining('Connection: Unknown'), findsOneWidget);
        expect(find.textContaining('SIMULATION'), findsNothing);
        if (scenario != 'synthetic') {
          expect(
            find.textContaining('not current measurements'),
            findsOneWidget,
          );
        }
        if (scenario == 'empty') {
          expect(find.text('Unknown W'), findsOneWidget);
          expect(find.text('0 W'), findsNothing);
        } else {
          expect(find.text('0 W'), findsOneWidget);
        }
        expect(tester.takeException(), isNull);
        await tester.pumpWidget(const SizedBox());
        api.close();
      });
    }
  }

  testWidgets('counter baseline alone is unknown usage, not zero consumption', (
    tester,
  ) async {
    final api = apiWith(
      (request) async => json(
        request.url.path.endsWith('/live')
            ? liveData()
            : {
                'items': [
                  {
                    'local_label': 'Baseline only',
                    'observed_kwh': '0',
                    'delta_count': 0,
                    'revision': 1,
                  },
                ],
                'next_cursor': null,
              },
      ),
    );
    await tester.pumpWidget(host(MonitoringPage(api: api, pointId: 'point')));
    await tester.pumpAndSettle();
    await tester.scrollUntilVisible(find.text('Unknown kWh'), 300);
    expect(find.text('Unknown kWh'), findsOneWidget);
    expect(find.text('0 kWh'), findsNothing);
    await tester.pumpWidget(const SizedBox());
    api.close();
  });

  testWidgets(
    'assignment change during history paging discards old source rows',
    (tester) async {
      bool changed = false;
      final api = apiWith((request) async {
        if (request.url.path.endsWith('/live')) {
          return json({
            ...liveData(),
            'active_binding_id': changed ? 'binding-b' : 'binding-a',
            'provenance': changed ? 'PZEM_PILOT' : 'LOCAL_SIMULATOR',
          });
        }
        final usage = usageData();
        final rows = usage['items'] as List;
        return json({
          ...usage,
          'items': [
            {
              ...Map<String, Object?>.from(rows.single as Map),
              'local_label': changed ? 'NEW PILOT' : 'OLD SIMULATOR',
            },
          ],
          'next_cursor': changed ? null : 'next-page',
        });
      });
      await tester.pumpWidget(host(MonitoringPage(api: api, pointId: 'point')));
      await tester.pumpAndSettle();
      changed = true;
      await tester.scrollUntilVisible(find.text('More intervals'), 300);
      await tester.tap(find.text('More intervals'));
      await tester.pumpAndSettle();
      expect(find.text('OLD SIMULATOR'), findsNothing);
      await tester.scrollUntilVisible(find.text('NEW PILOT'), -300);
      expect(find.text('NEW PILOT'), findsOneWidget);
      expect(tester.takeException(), isNull);
      await tester.pumpWidget(const SizedBox());
      api.close();
    },
  );
}
