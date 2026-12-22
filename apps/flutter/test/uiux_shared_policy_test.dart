import 'package:eazy/app.dart';
import 'package:eazy/auth/identity_gateway.dart';
import 'package:eazy/core/api_client.dart';
import 'package:eazy/core/environment.dart';
import 'package:eazy/design/components.dart';
import 'package:eazy/design/scroll_behavior.dart';
import 'package:flutter/gestures.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/testing.dart';

import 'foundation_test.dart' show TestIdentity;
import 'product_test.dart' show fixture;
import 'staging_test.dart' show stagingValues;

class SignedIdentity extends TestIdentity {
  @override
  Stream<AppIdentity?> get changes =>
      Stream.value(const AppIdentity('test-person'));
}

void main() {
  for (final role in ['OWNER', 'TENANT']) {
    for (final width in [320.0, 390.0, 768.0, 1024.0, 1440.0]) {
      testWidgets(
        'one fixed brand restores guarded $role home at $width and language UI is absent',
        (tester) async {
          final semantics = tester.ensureSemantics();
          try {
            tester.view.physicalSize = Size(width, 1000);
            tester.view.devicePixelRatio = 1;
            addTearDown(tester.view.resetPhysicalSize);
            addTearDown(tester.view.resetDevicePixelRatio);
            final identity = SignedIdentity();
            final api = ApiClient(
              StagingEnvironment(stagingValues()),
              identity,
              client: MockClient((r) async => fixture(r, role)),
            );
            await tester.pumpWidget(EaZyApp(identity: identity, api: api));
            await tester.pumpAndSettle();
            final logo = find.widgetWithText(TextButton, 'EaZy');
            expect(logo, findsOneWidget);
            expect(tester.getSize(logo).height, greaterThanOrEqualTo(48));
            await tester.tap(logo);
            await tester.pumpAndSettle();
            expect(find.text('Scoped test home'), findsOneWidget);
            if (width >= 720) {
              await tester.tap(find.byKey(const ValueKey('desktop-menu')));
              await tester.pumpAndSettle();
            }
            final account = find.byKey(const ValueKey('nav-account'));
            await tester.ensureVisible(account);
            await tester.pumpAndSettle();
            expect(account.hitTestable(), findsOneWidget);
            await tester.tap(account);
            await tester.pumpAndSettle();
            expect(find.text('My Profile'), findsOneWidget);
            expect(
              tester.semantics.simulatedAccessibilityTraversal().map(
                (node) => node.getSemanticsData().label,
              ),
              contains('EaZy home'),
            );
            expect(find.text('Interface language'), findsNothing);
            expect(find.byIcon(Icons.language), findsNothing);
            expect(find.byType(Brand), findsOneWidget);
            await tester.tap(logo);
            await tester.pumpAndSettle();
            expect(find.text('Scoped test home'), findsOneWidget);
            expect(tester.takeException(), isNull);
            await tester.pumpWidget(const SizedBox());
            api.close();
          } finally {
            semantics.dispose();
          }
        },
      );
    }
  }
  testWidgets('brand navigation with no identity remains behind login', (
    tester,
  ) async {
    final identity = TestIdentity();
    final api = ApiClient(
      StagingEnvironment(stagingValues()),
      identity,
      client: MockClient((r) async => fixture(r, 'OWNER')),
    );
    await tester.pumpWidget(EaZyApp(identity: identity, api: api));
    await tester.pumpAndSettle();
    await tester.tap(find.widgetWithText(TextButton, 'EaZy'));
    await tester.pumpAndSettle();
    expect(find.text('Staging sign-in'), findsOneWidget);
    expect(find.text('Scoped test home'), findsNothing);
    await tester.pumpWidget(const SizedBox());
    api.close();
  });
  for (final width in [390.0, 768.0]) {
    testWidgets(
      'primary navigation remains fixed through scroll mouse and focus at $width',
      (tester) async {
        tester.view.physicalSize = Size(width, 650);
        tester.view.devicePixelRatio = 1;
        addTearDown(tester.view.resetPhysicalSize);
        addTearDown(tester.view.resetDevicePixelRatio);
        final identity = SignedIdentity();
        final api = ApiClient(
          StagingEnvironment(stagingValues()),
          identity,
          client: MockClient((r) async => fixture(r, 'OWNER')),
        );
        await tester.pumpWidget(EaZyApp(identity: identity, api: api));
        await tester.pumpAndSettle();
        final account = width >= 720
            ? find.byKey(const ValueKey('desktop-menu'))
            : find.byKey(const ValueKey('nav-account'));
        final before = tester.getRect(account);
        await tester.tap(account);
        await tester.pumpAndSettle();
        if (width >= 720) {
          await tester.tap(find.byKey(const ValueKey('nav-account')));
          await tester.pumpAndSettle();
        }
        final list = find.byType(Scrollable).last;
        await tester.drag(list, const Offset(0, -400));
        await tester.pumpAndSettle();
        final mouse = await tester.createGesture(kind: PointerDeviceKind.mouse);
        await mouse.addPointer(location: tester.getCenter(account));
        await mouse.moveTo(tester.getCenter(account));
        await tester.pump();
        await tester.sendKeyEvent(LogicalKeyboardKey.tab);
        await tester.pump();
        expect(FocusManager.instance.primaryFocus, isNotNull);
        expect(tester.getRect(account), before);
        expect(
          find.byKey(const ValueKey('nav-overview')),
          width >= 720 ? findsNothing : findsOneWidget,
        );
        expect(
          find.byKey(const ValueKey('nav-properties')),
          width >= 720 ? findsNothing : findsOneWidget,
        );
        expect(find.byTooltip('Open navigation'), findsNothing);
        expect(find.byType(StretchingOverscrollIndicator), findsNothing);
        expect(tester.takeException(), isNull);
        await mouse.removePointer();
        await tester.pumpWidget(const SizedBox());
        api.close();
      },
    );
  }
  testWidgets('no-stretch policy retains an intentional pull-to-refresh', (
    tester,
  ) async {
    var refreshes = 0;
    await tester.pumpWidget(
      MaterialApp(
        theme: ThemeData(platform: TargetPlatform.android),
        scrollBehavior: const EaZyScrollBehavior(),
        home: Scaffold(
          body: RefreshIndicator(
            onRefresh: () async {
              refreshes++;
            },
            child: ListView(
              physics: const AlwaysScrollableScrollPhysics(
                parent: ClampingScrollPhysics(),
              ),
              children: List.generate(
                20,
                (i) => SizedBox(height: 80, child: Text('Refresh row $i')),
              ),
            ),
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();
    await tester.drag(find.byType(ListView), const Offset(0, 450));
    await tester.pumpAndSettle();
    expect(refreshes, 1);
    expect(find.byType(StretchingOverscrollIndicator), findsNothing);
    expect(tester.takeException(), isNull);
    await tester.pumpWidget(const SizedBox());
  });
  for (final platform in [
    TargetPlatform.android,
    TargetPlatform.iOS,
    TargetPlatform.windows,
  ]) {
    testWidgets(
      'no stretch or elastic boundary on $platform; ordinary scrolling remains',
      (tester) async {
        final controller = ScrollController();
        await tester.pumpWidget(
          MaterialApp(
            theme: ThemeData(platform: platform),
            scrollBehavior: const EaZyScrollBehavior(),
            home: Scaffold(
              body: ListView(
                controller: controller,
                children: List.generate(
                  30,
                  (i) => SizedBox(height: 80, child: Text('Row $i')),
                ),
              ),
            ),
          ),
        );
        await tester.pumpAndSettle();
        expect(find.byType(StretchingOverscrollIndicator), findsNothing);
        expect(find.byType(GlowingOverscrollIndicator), findsNothing);
        if (platform == TargetPlatform.windows) {
          expect(find.byType(Scrollbar), findsOneWidget);
        }
        await tester.drag(find.byType(ListView), const Offset(0, -400));
        await tester.pumpAndSettle();
        expect(controller.offset, greaterThan(0));
        controller.jumpTo(controller.position.maxScrollExtent);
        final end = controller.offset;
        final gesture = await tester.startGesture(
          tester.getCenter(find.byType(ListView)),
        );
        await gesture.moveBy(const Offset(0, -500));
        await tester.pump();
        expect(controller.offset, end);
        await gesture.up();
        await tester.pumpAndSettle();
        await tester.pumpWidget(const SizedBox());
        controller.dispose();
      },
    );
  }
}
