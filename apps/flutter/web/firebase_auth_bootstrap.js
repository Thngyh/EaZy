/* Local Web adapter. Public Firebase APIs only; no SDK internals are replaced.
 * Keep this version aligned with the frozen FlutterFire supported JS version.
 * A runtime identity/version check fails closed if those ever diverge.
 */
(() => {
  'use strict';
  const version = '12.12.0';
  let pending;
  let configuration;
  let local;

  function validate(value) {
    const {host, options} = value;
    if (!['localhost', '127.0.0.1', '10.0.2.2'].includes(host) ||
        options?.projectId !== 'demo-eazy-local' ||
        options.apiKey !== 'demo-api-key' ||
        options.appId !== '1:000000000000:web:0000000000000000000000' ||
        options.messagingSenderId !== '000000000000' ||
        options.databaseURL !== `http://${host}:9000?ns=demo-eazy-local` ||
        Object.keys(options).some(key => ![
          'apiKey', 'appId', 'messagingSenderId', 'projectId', 'databaseURL',
        ].includes(key))) {
      throw new Error('Invalid Local Auth configuration.');
    }
    return value;
  }

  globalThis.eazyPrepareLocalAuth = async encoded => {
    const value = validate(JSON.parse(encoded));
    if (pending) {
      if (configuration !== encoded) throw new Error('Local Auth configuration changed.');
      return pending;
    }
    configuration = encoded;
    pending = (async () => {
      const core = await import(`https://www.gstatic.com/firebasejs/${version}/firebase-app.js`);
      const sdk = await import(`https://www.gstatic.com/firebasejs/${version}/firebase-auth.js`);
      // Never adopt an unknown pre-existing app/Auth instance or its persistence.
      if (core.getApps().length !== 0) throw new Error('Unexpected Firebase app before Local bootstrap.');
      const app = core.initializeApp(value.options);
      // Match the public initializeAuth dependencies used by the frozen
      // FlutterFire adapter; its later initializeAuth must adopt this instance.
      const auth = sdk.initializeAuth(app, {
        errorMap: sdk.debugErrorMap,
        persistence: [sdk.indexedDBLocalPersistence, sdk.browserLocalPersistence,
          sdk.browserSessionPersistence],
        popupRedirectResolver: sdk.browserPopupRedirectResolver,
      });
      // No await between initialization and connect: restoration must not start
      // an HTTP request before the documented emulator connection is installed.
      sdk.connectAuthEmulator(auth, `http://${value.host}:9099`);
      local = {auth, app, host: value.host, sdkVersion: core.SDK_VERSION};
      await sdk.setPersistence(auth, sdk.browserSessionPersistence);
      await auth.authStateReady();
      if (!bindingMatches()) throw new Error('Local Auth emulator was not connected.');
      return true;
    })();
    return pending;
  };

  function bindingMatches() {
    const config = local?.auth.emulatorConfig;
    return !!config && config.host === local.host && config.port === 9099 &&
      config.protocol === 'http' && local.app.options.projectId === 'demo-eazy-local';
  }

  globalThis.eazyVerifyLocalAuth = () => {
    // Verify FlutterFire adopted this very same real SDK instance, not another
    // version/instance that could restore a session without an emulator binding.
    return bindingMatches() && globalThis.firebase_core?.SDK_VERSION === local.sdkVersion &&
      globalThis.firebase_auth?.getAuth(globalThis.firebase_core.getApp()) === local.auth;
  };

  // Keep the SDK warning visible and interactive. The Flutter Local-only shell
  // reserves its measured height, so it cannot cover mobile logout/navigation.
  globalThis.eazyLocalAuthWarningInset = () =>
    bindingMatches()
      ? (document.querySelector('.firebase-emulator-warning')?.getBoundingClientRect().height ?? 0)
      : 0;
})();
