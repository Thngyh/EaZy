import 'dart:async';

import 'package:eazy/product/property_pages.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

import 'management_test.dart' show apiWith, json, propertyId;

void main() {
  test('lost archive response reconciles the archived record', () async {
    var submissions = 0;
    final api = apiWith((request) async {
      if (request.method == 'POST') {
        submissions++;
        throw TimeoutException('Commit response lost');
      }
      expect(request.url.path, '/api/v1/properties/archived');
      return json({
        'items': [
          {'id': propertyId, 'lifecycle': 'REMOVED'},
        ],
        'next_cursor': null,
      });
    });
    expect((await archiveProperty(api, propertyId, 1))['lifecycle'], 'REMOVED');
    expect(submissions, 1);
    api.close();
  });

  testWidgets('slow cloud requests finish before periodic refresh starts', (
    tester,
  ) async {
    final first = Completer<Map<String, Object?>>();
    var loads = 0;
    await tester.pumpWidget(
      MaterialApp(
        home: V2Page(
          title: 'Notifications',
          load: () {
            loads++;
            return loads == 1 ? first.future : Future.value({'ready': true});
          },
          content: (context, data, refresh) => [const Text('Inbox loaded')],
        ),
      ),
    );
    await tester.pump(const Duration(seconds: 16));
    expect(loads, 1);
    first.complete({'ready': true});
    await tester.pump();
    expect(find.text('Inbox loaded'), findsOneWidget);
    await tester.pump(const Duration(seconds: 15));
    expect(loads, 2);
    await tester.pumpWidget(const SizedBox());
  });

  testWidgets(
    'covered property screens stop polling but dialogs keep refreshing',
    (tester) async {
      var loads = 0;
      await tester.pumpWidget(
        MaterialApp(
          home: V2Page(
            title: 'Property',
            load: () async {
              loads++;
              return {};
            },
            content: (context, data, refresh) => [
              TextButton(
                onPressed: () => openV2<void>(
                  context,
                  const Scaffold(body: Text('Settings')),
                ),
                child: const Text('Settings'),
              ),
              TextButton(
                onPressed: () => showDialog<void>(
                  context: context,
                  builder: (_) => const AlertDialog(title: Text('Review')),
                ),
                child: const Text('Review'),
              ),
            ],
          ),
        ),
      );
      await tester.pumpAndSettle();
      await tester.tap(find.text('Settings'));
      await tester.pumpAndSettle();
      await tester.pump(const Duration(seconds: 16));
      expect(loads, 1);
      Navigator.of(tester.element(find.text('Settings'))).pop();
      await tester.pumpAndSettle();
      await tester.tap(find.text('Review'));
      await tester.pumpAndSettle();
      await tester.pump(const Duration(seconds: 15));
      expect(loads, 2);
      await tester.pumpWidget(const SizedBox());
    },
  );
}
