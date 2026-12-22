import 'dart:async';

import 'package:eazy/product/property_pages.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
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
}
