import 'dart:async';
import 'dart:convert';

import 'package:eazy/auth/account_gateway.dart';
import 'package:eazy/auth/identity_boundary.dart';
import 'package:eazy/auth/identity_gateway.dart';
import 'package:eazy/core/api_client.dart';
import 'package:eazy/core/environment.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/testing.dart';

import 'account_test.dart' show host, tapText;
import 'account_ui_support.dart';

AccountFixture registering() => AccountFixture()
  ..current = const AppIdentity('account-person')
  ..savedRole = null
  ..draft = const RegistrationDraft(username: 'Original Name', role: 'OWNER');

void main() {
  testWidgets(
    'pre-provisioned unverified role verifies without another choice or business access',
    (tester) async {
      final identity = registering()
        ..draft = null
        ..role = 'OWNER';
      addTearDown(identity.close);
      var businessReads = 0;
      final api = ApiClient(
        LocalEnvironment(name: 'test'),
        identity,
        client: MockClient((request) async {
          if (request.url.path == '/api/v1/me') businessReads++;
          return accountResponse({
            ...accountJson(identity),
            'onboarding_state': 'verification_required',
          });
        }),
      );
      addTearDown(api.close);
      await tester.pumpWidget(
        host(IdentityBoundary(identity: identity, api: api)),
      );
      await tester.pumpAndSettle();
      expect(find.text('Verify your email'), findsOneWidget);
      expect(find.byType(DropdownButtonFormField<String>), findsNothing);
      expect(businessReads, 0);
      await tapText(tester, 'Resend verification email');
      expect(identity.sends, 1);
      expect(identity.role, 'OWNER');
      expect(identity.registrations, 0);
    },
  );
  testWidgets(
    'first email waits for the durable backend confirmation response',
    (tester) async {
      final identity = registering();
      addTearDown(identity.close);
      final persisted = Completer<void>();
      var posts = 0;
      final api = ApiClient(
        LocalEnvironment(name: 'test'),
        identity,
        client: MockClient((request) async {
          if (request.method == 'POST') {
            posts++;
            expect((jsonDecode(request.body) as Map)['role'], 'OWNER');
            await persisted.future;
            identity.savedRole = 'OWNER';
          }
          return accountResponse(accountJson(identity));
        }),
      );
      addTearDown(api.close);
      await tester.pumpWidget(
        host(IdentityBoundary(identity: identity, api: api)),
      );
      await tester.pump();
      expect(posts, 1);
      expect(identity.sends, 0);
      expect(identity.role, isNull);
      persisted.complete();
      await tester.pumpAndSettle();
      expect(identity.sends, 1);
      expect(identity.current!.uid, 'account-person');
      expect(identity.registrations, 0);
      expect(find.text('Verify your email'), findsOneWidget);
    },
  );

  for (final committed in [false, true]) {
    testWidgets(
      'draft 503 recovery retains UID and first choice (committed=$committed)',
      (tester) async {
        final identity = registering();
        addTearDown(identity.close);
        var failed = false, posts = 0;
        final api = ApiClient(
          LocalEnvironment(name: 'test'),
          identity,
          client: MockClient((request) async {
            if (request.method == 'POST') {
              posts++;
              expect((jsonDecode(request.body) as Map)['role'], 'OWNER');
              if (!failed) {
                failed = true;
                if (committed) identity.savedRole = 'OWNER';
                return accountResponse({
                  'error': {
                    'code': 'DATABASE_UNAVAILABLE',
                    'message': 'Unavailable.',
                    'retryable': true,
                  },
                }, 503);
              }
              identity.savedRole = 'OWNER';
            }
            return accountResponse(accountJson(identity));
          }),
        );
        addTearDown(api.close);
        await tester.pumpWidget(
          host(IdentityBoundary(identity: identity, api: api)),
        );
        await tester.pumpAndSettle();
        expect(identity.sends, 0);
        expect(find.text('Check your account'), findsOneWidget);
        expect(find.byType(DropdownButtonFormField<String>), findsNothing);
        await tapText(tester, 'Try again');
        expect(identity.sends, 1);
        expect(posts, committed ? 1 : 2);
        expect(identity.current!.uid, 'account-person');
        expect(identity.registrations, 0);
        expect(identity.savedRole, 'OWNER');
      },
    );
  }

  testWidgets(
    'pending server intent resumes the same value without client memory',
    (tester) async {
      final identity = registering()
        ..draft = null
        ..savedRole = 'OWNER';
      addTearDown(identity.close);
      var pending = true, posts = 0;
      final api = ApiClient(
        LocalEnvironment(name: 'test'),
        identity,
        client: MockClient((request) async {
          if (request.method == 'POST') {
            posts++;
            expect((jsonDecode(request.body) as Map)['role'], 'OWNER');
            pending = false;
          }
          return accountResponse({
            ...accountJson(identity),
            'onboarding_state': pending
                ? 'registration_intent_pending'
                : 'verification_required',
            'registration_intent_confirmed': !pending,
          });
        }),
      );
      addTearDown(api.close);
      await tester.pumpWidget(
        host(IdentityBoundary(identity: identity, api: api)),
      );
      await tester.pumpAndSettle();
      expect(posts, 1);
      expect(identity.sends, 1);
      expect(identity.registrations, 0);
      expect(find.byType(DropdownButtonFormField<String>), findsNothing);
    },
  );

  testWidgets(
    'email failure keeps confirmed intent and allows resend with the same UID',
    (tester) async {
      final identity = registering()
        ..failure = const AccountFailure(
          'network',
          'Reconnect to send verification.',
        );
      addTearDown(identity.close);
      final api = ApiClient(
        LocalEnvironment(name: 'test'),
        identity,
        client: accountBackend(identity),
      );
      addTearDown(api.close);
      await tester.pumpWidget(
        host(IdentityBoundary(identity: identity, api: api)),
      );
      await tester.pumpAndSettle();
      expect(identity.savedRole, 'OWNER');
      expect(identity.role, isNull);
      expect(find.text('Reconnect to send verification.'), findsOneWidget);
      identity.failure = null;
      await tapText(tester, 'Resend verification email');
      expect(identity.sends, 2);
      expect(identity.current!.uid, 'account-person');
      expect(identity.registrations, 0);
    },
  );

  for (final verified in [false, true]) {
    testWidgets(
      'missing intent offers support with no replacement role or email (verified=$verified)',
      (tester) async {
        final identity = registering()
          ..draft = null
          ..verified = verified;
        addTearDown(identity.close);
        final api = ApiClient(
          LocalEnvironment(name: 'test'),
          identity,
          client: accountBackend(identity),
        );
        addTearDown(api.close);
        await tester.pumpWidget(
          host(IdentityBoundary(identity: identity, api: api)),
        );
        await tester.pumpAndSettle();
        expect(identity.sends, 0);
        expect(
          find.textContaining('Contact support before continuing.'),
          findsOneWidget,
        );
        expect(find.text('Resend verification email'), findsNothing);
        expect(find.text('Confirm account type'), findsNothing);
        expect(find.byType(DropdownButtonFormField<String>), findsNothing);
      },
    );
  }
}
