import 'package:eazy/management/management.dart';
import 'package:eazy/management/property_deletion.dart';
import 'package:flutter_test/flutter_test.dart';

import 'management_test.dart' show apiWith, host, json, property;

void main() {
  testWidgets(
    'existing edit exposes named destructive action; cancellation performs no request',
    (tester) async {
      final calls = <String>[];
      final api = apiWith((request) async {
        calls.add(request.method);
        return json({});
      });
      await tester.pumpWidget(
        host(
          EditDialog(
            title: 'Edit property',
            kind: 'property',
            row: property,
            units: const [],
            api: api,
          ),
        ),
      );
      await tester.pumpAndSettle();
      await tester.tap(find.text('Delete property'));
      await tester.pumpAndSettle();
      expect(find.textContaining('"Test property"'), findsOneWidget);
      expect(find.text('Delete property?'), findsOneWidget);
      await tester.tap(find.text('Cancel').last);
      await tester.pumpAndSettle();
      expect(calls, isEmpty);
      expect(find.text('Edit property'), findsOneWidget);
      api.close();
    },
  );
  testWidgets(
    'policy blocks financial/history erasure and stale property review is explicit',
    (tester) async {
      final calls = <String>[];
      final api = apiWith((request) async {
        calls.add(request.method);
        return json({
          'can_delete': false,
          'code': 'DELETION_POLICY_REQUIRED',
          'property_version': 2,
          'financial_records': null,
          'dependencies': {'rooms': true, 'audit_history': true},
        });
      });
      await tester.pumpWidget(
        host(PropertyDeletionReview(api: api, property: property)),
      );
      await tester.pumpAndSettle();
      expect(find.text('Property deletion unavailable'), findsOneWidget);
      expect(find.text('Rooms: Present'), findsOneWidget);
      expect(find.text('Audit history: Present'), findsOneWidget);
      expect(find.textContaining('Financial history: Unknown'), findsOneWidget);
      expect(find.textContaining('This property changed'), findsOneWidget);
      expect(calls, ['GET']);
      expect(find.text('Delete property'), findsNothing);
      api.close();
    },
  );
  testWidgets(
    'failed inspection retries only a read and never retains prior dependency data',
    (tester) async {
      final calls = <String>[];
      final api = apiWith((request) async {
        calls.add(request.method);
        return json({
          'error': {
            'code': calls.length == 1 ? 'DATABASE_UNAVAILABLE' : 'NOT_FOUND',
          },
        }, calls.length == 1 ? 503 : 404);
      });
      await tester.pumpWidget(
        host(PropertyDeletionReview(api: api, property: property)),
      );
      await tester.pumpAndSettle();
      await tester.tap(find.text('Retry'));
      await tester.pumpAndSettle();
      expect(calls, ['GET', 'GET']);
      expect(find.textContaining('Audit history:'), findsNothing);
      expect(find.textContaining('Rooms:'), findsNothing);
      api.close();
    },
  );
}
