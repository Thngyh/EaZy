// Synthetic UI review entrypoint only. lib/main.dart never imports this file.
// No Firebase initialization, real account, cloud request or actual email delivery.
import 'package:eazy/auth/account_api.dart';
import 'package:eazy/auth/account_session.dart';
import 'package:eazy/auth/identity_boundary.dart';
import 'package:eazy/auth/identity_gateway.dart';
import 'package:eazy/core/api_client.dart';
import 'package:eazy/core/environment.dart';
import 'package:eazy/design/theme.dart';
import 'package:eazy/product/capabilities.dart';
import 'package:flutter/material.dart';
import 'package:flutter/semantics.dart';

import 'account_ui_support.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  SemanticsBinding.instance.ensureSemantics();
  final screen = Uri.base.queryParameters['screen'] ?? 'login';
  final identity = AccountFixture();
  if (screen != 'login') identity.current = const AppIdentity('account-person');
  identity.verified = {'setup', 'pending', 'profile'}.contains(screen);
  identity.role = screen == 'profile' ? 'OWNER' : null;
  final api = ApiClient(
    LocalEnvironment(name: 'test'),
    identity,
    client: accountBackend(identity),
  );
  Widget content = IdentityBoundary(
    identity: identity,
    api: api,
    initialPage: screen == 'profile'
        ? ProductPage.account
        : ProductPage.overview,
  );
  if (screen == 'pending') {
    content = FinishAccountScreen(
      identity: identity,
      api: AccountApi(api),
      account: AccountState.fromJson({
        ...accountJson(identity),
        'onboarding_state': 'uncertain',
      }),
      onChanged: () async {},
    );
  }
  runApp(
    MaterialApp(
      title: 'EaZy · synthetic account UI review',
      theme: eazyTheme(),
      home: Scaffold(
        body: Column(
          children: [
            const Material(
              color: EaZyColors.goldSoft,
              child: SizedBox(
                width: double.infinity,
                child: Padding(
                  padding: EdgeInsets.symmetric(horizontal: 16, vertical: 8),
                  child: Text(
                    'Local UI review · synthetic account · no cloud access',
                    style: TextStyle(fontSize: 12),
                  ),
                ),
              ),
            ),
            Expanded(child: content),
          ],
        ),
      ),
    ),
  );
}
