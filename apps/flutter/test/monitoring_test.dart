import 'dart:async';

import 'package:eazy/monitoring/monitoring.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'management_test.dart' show apiWith, host, json;

Map<String, Object?> liveData({
  String freshness = 'FRESH',
  bool empty = false,
}) => {
  'name': 'Room monitor',
  'device_label': 'Simulator one',
  'freshness': freshness,
  'quality': empty ? 'UNKNOWN' : 'ACCEPTED',
  'projection_status': 'SYNCED',
  'latest': empty
      ? null
      : {
          'voltage_v': '240',
          'current_a': '1.5',
          'power_w': '0',
          'cumulative_kwh': '100.01',
          'measured_at': '2026-10-25T04:00:00Z',
          'received_at': '2026-10-25T04:00:01Z',
        },
};
Map<String, Object?> usageData({bool empty = false}) => {
  'items': empty
      ? []
      : [
          {
            'local_label': '2026-10-25 12:00 +08:00',
            'observed_kwh': '0.01',
            'revision': 2,
            'has_unallocated': true,
            'has_gaps': true,
          },
        ],
  'next_cursor': null,
  'has_quarantined_epochs': false,
};

void main() {
  for (final width in [390.0, 1100.0]) {
    testWidgets(
      'monitoring values, units, partial history and selection at $width',
      (tester) async {
        tester.view.physicalSize = Size(width, 1400);
        tester.view.devicePixelRatio = 1;
        addTearDown(tester.view.resetPhysicalSize);
        addTearDown(tester.view.resetDevicePixelRatio);
        final intervals = <String>[];
        final api = apiWith((request) async {
          if (request.url.path.endsWith('/live')) {
            return json(liveData(freshness: 'STALE'));
          }
          intervals.add(request.url.queryParameters['interval']!);
          return json(usageData());
        });
        await tester.pumpWidget(
          host(MonitoringPage(api: api, pointId: 'point')),
        );
        await tester.pumpAndSettle();
        expect(find.text('240 V'), findsOneWidget);
        expect(find.text('1.5 A'), findsOneWidget);
        expect(find.text('0 W'), findsOneWidget);
        expect(find.text('100.01 kWh'), findsOneWidget);
        expect(find.textContaining('Stale'), findsOneWidget);
        expect(find.textContaining('SIMULATION'), findsOneWidget);
        expect(find.text('Last observation: 12:00 25/10/2026'), findsOneWidget);
        await tester.ensureVisible(find.text('Daily'));
        await tester.tap(find.text('Daily'));
        await tester.pumpAndSettle();
        await tester.ensureVisible(find.text('Monthly'));
        await tester.tap(find.text('Monthly'));
        await tester.pumpAndSettle();
        expect(intervals, ['hour', 'day', 'month']);
        expect(find.text('Observed kWh'), findsOneWidget);
        expect(find.byType(Table), findsOneWidget);
        expect(find.textContaining('unallocated'), findsOneWidget);
        expect(tester.takeException(), isNull);
        await tester.pumpWidget(const SizedBox());
        api.close();
      },
    );
  }
  testWidgets('same-token denied poll clears live values and history', (
    tester,
  ) async {
    bool ended = false;
    final api = apiWith((request) async {
      if (ended) {
        return json({
          'error': {'code': 'NOT_FOUND'},
        }, 404);
      }
      return json(
        request.url.path.endsWith('/live') ? liveData() : usageData(),
      );
    });
    await tester.pumpWidget(host(MonitoringPage(api: api, pointId: 'point')));
    await tester.pumpAndSettle();
    expect(find.text('240 V'), findsOneWidget);
    ended = true;
    await tester.pump(const Duration(seconds: 10));
    await tester.pumpAndSettle();
    expect(find.text('240 V'), findsNothing);
    expect(find.textContaining('0.01 kWh'), findsNothing);
    expect(
      find.text('Access denied or resource no longer available.'),
      findsOneWidget,
    );
    await tester.pumpWidget(const SizedBox());
    api.close();
  });
  testWidgets('empty unknown reading and unknown usage remain explicit', (
    tester,
  ) async {
    final api = apiWith(
      (request) async => json(
        request.url.path.endsWith('/live')
            ? liveData(empty: true, freshness: 'UNKNOWN')
            : usageData(empty: true),
      ),
    );
    await tester.pumpWidget(host(MonitoringPage(api: api, pointId: 'point')));
    await tester.pumpAndSettle();
    expect(find.textContaining('No accepted readings'), findsOneWidget);
    expect(find.text('Unknown V'), findsOneWidget);
    expect(find.textContaining('Reporting: Unknown'), findsOneWidget);
    await tester.pumpWidget(const SizedBox());
    api.close();
  });
  testWidgets(
    'loading is bounded to one in-flight poll and service errors clear values',
    (tester) async {
      final gate = Completer<void>();
      int calls = 0;
      final api = apiWith((request) async {
        calls++;
        await gate.future;
        return json({
          'error': {'code': 'UNAVAILABLE'},
        }, 503);
      });
      await tester.pumpWidget(host(MonitoringPage(api: api, pointId: 'point')));
      await tester.pump(const Duration(seconds: 5));
      expect(find.byType(CircularProgressIndicator), findsOneWidget);
      expect(calls, 2); // One live request and one bounded history request.
      gate.complete();
      await tester.pumpAndSettle();
      expect(find.textContaining('Local service unavailable'), findsOneWidget);
      expect(find.text('240 V'), findsNothing);
      await tester.pumpWidget(const SizedBox());
      api.close();
    },
  );
}
