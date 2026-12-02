import 'package:eazy/management/management.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'management_test.dart'
    show apiWith, host, json, pointId, property, propertyId, unit;

void main() {
  for (final width in [390.0, 1100.0]) {
    testWidgets(
      'workspace keeps selected point tab after create and clears data on denial $width',
      (tester) async {
        tester.view.physicalSize = Size(width, 900);
        tester.view.devicePixelRatio = 1;
        addTearDown(tester.view.resetPhysicalSize);
        addTearDown(tester.view.resetDevicePixelRatio);
        bool created = false;
        bool denied = false;
        final point = <String, Object?>{
          'id': pointId,
          'name': 'New observed point',
          'description': '',
          'prepaid_enabled': false,
          'active_binding_id': null,
          'unit_id': null,
          'version': 1,
        };
        final api = apiWith((request) async {
          if (denied) {
            return json({
              'error': {'code': 'NOT_FOUND'},
            }, 404);
          }
          if (request.method == 'POST') {
            expect(
              request.url.path,
              '/api/v1/properties/$propertyId/monitoring-points',
            );
            created = true;
            return json(point, 201);
          }
          if (request.url.path.endsWith('/units')) {
            return json({
              'items': [unit],
              'next_cursor': null,
            });
          }
          if (request.url.path.endsWith('/monitoring-points')) {
            return json({
              'items': created ? [point] : <Data>[],
              'next_cursor': null,
            });
          }
          if (request.url.path == '/api/v1/properties/$propertyId') {
            return json(property);
          }
          return json({'items': <Data>[], 'next_cursor': null});
        });
        await tester.pumpWidget(
          host(
            PropertyWorkspace(api: api, propertyId: propertyId, owner: true),
          ),
        );
        await tester.pumpAndSettle();
        await tester.tap(find.text('Monitoring points'));
        await tester.pumpAndSettle();
        await tester.tap(
          find.widgetWithText(FilledButton, 'Create monitoring point'),
        );
        await tester.pumpAndSettle();
        await tester.enterText(
          find.byType(TextFormField).first,
          'New observed point',
        );
        await tester.tap(find.widgetWithText(FilledButton, 'Save'));
        await tester.pumpAndSettle();
        expect(created, isTrue);
        expect(
          DefaultTabController.of(tester.element(find.byType(TabBar))).index,
          1,
        );
        expect(find.text('New observed point'), findsOneWidget);
        await tester.tap(find.byTooltip('Refresh workspace'));
        await tester.pumpAndSettle();
        expect(
          DefaultTabController.of(tester.element(find.byType(TabBar))).index,
          1,
        );
        expect(find.text('New observed point'), findsOneWidget);
        denied = true;
        await tester.tap(find.byTooltip('Refresh workspace'));
        await tester.pumpAndSettle();
        expect(find.text('New observed point'), findsNothing);
        expect(find.byType(TabBar), findsNothing);
        expect(find.text('Retry'), findsOneWidget);
        expect(tester.takeException(), isNull);
        await tester.pumpWidget(const SizedBox());
        api.close();
      },
    );
  }
}
