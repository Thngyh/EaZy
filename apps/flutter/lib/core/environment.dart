bool _controlDemoFlag(String value) {
  if (value != 'true' && value != 'false') {
    throw ArgumentError('Use an explicit boolean for the Local demonstration.');
  }
  return value == 'true';
}

abstract class AppEnvironment {
  String get name;
  String get projectId;
  Uri get apiBase;
  bool get isStaging => name == 'staging';
  bool get sparkLocal => false;
  bool get sparkTunnel => false;
  bool get sparkDemo => sparkLocal || sparkTunnel;
  bool get simulationEnabled => !isStaging || sparkDemo;
  String get sparkCaCertificate => '';
  bool get accountRegistrationEnabled => !isStaging;
  bool get controlDemoEnabled => false;
  bool get analysisEnabled => false;

  factory AppEnvironment.fromValues(Map<String, String> values) {
    if (values['EAZY_ENV'] == 'staging') {
      return StagingEnvironment(values);
    }
    if (values['EAZY_SPARK_LOCAL'] == 'true' ||
        values['EAZY_SPARK_TUNNEL'] == 'true') {
      throw ArgumentError('The Spark profile requires staging.');
    }
    return LocalEnvironment(
      name: values['EAZY_ENV'] ?? 'development',
      projectId: values['FIREBASE_PROJECT_ID'] ?? 'demo-eazy-local',
      emulatorHost: values['EAZY_EMULATOR_HOST'] ?? 'localhost',
      apiUrl: values['EAZY_API_BASE_URL'] ?? 'http://localhost:8000/api/v1',
      controlDemoEnabled: _controlDemoFlag(
        values['EAZY_CONTROL_DEMO_ENABLED'] ?? 'false',
      ),
      analysisEnabled: _controlDemoFlag(
        values['EAZY_ANALYSIS_ENABLED'] ?? 'false',
      ),
    );
  }

  factory AppEnvironment.fromDefines() => AppEnvironment.fromValues({
    'EAZY_ENV': const String.fromEnvironment(
      'EAZY_ENV',
      defaultValue: 'development',
    ),
    if (const bool.hasEnvironment('FIREBASE_PROJECT_ID'))
      'FIREBASE_PROJECT_ID': const String.fromEnvironment(
        'FIREBASE_PROJECT_ID',
      ),
    if (const bool.hasEnvironment('EAZY_API_BASE_URL'))
      'EAZY_API_BASE_URL':
          const String.fromEnvironment('EAZY_SPARK_TUNNEL') == 'true' &&
              const String.fromEnvironment('EAZY_API_BASE_URL') == 'same-origin'
          ? Uri.base.resolve('/api/v1').toString()
          : const String.fromEnvironment('EAZY_API_BASE_URL'),
    if (const bool.hasEnvironment('EAZY_EMULATOR_HOST'))
      'EAZY_EMULATOR_HOST': const String.fromEnvironment('EAZY_EMULATOR_HOST'),
    if (const bool.hasEnvironment('EAZY_USE_EMULATORS'))
      'EAZY_USE_EMULATORS': const String.fromEnvironment('EAZY_USE_EMULATORS'),
    if (const bool.hasEnvironment('FIREBASE_AUTH_EMULATOR_HOST'))
      'FIREBASE_AUTH_EMULATOR_HOST': const String.fromEnvironment(
        'FIREBASE_AUTH_EMULATOR_HOST',
      ),
    if (const bool.hasEnvironment('FIRESTORE_EMULATOR_HOST'))
      'FIRESTORE_EMULATOR_HOST': const String.fromEnvironment(
        'FIRESTORE_EMULATOR_HOST',
      ),
    if (const bool.hasEnvironment('FIREBASE_DATABASE_EMULATOR_HOST'))
      'FIREBASE_DATABASE_EMULATOR_HOST': const String.fromEnvironment(
        'FIREBASE_DATABASE_EMULATOR_HOST',
      ),
    if (const bool.hasEnvironment('DATASTORE_EMULATOR_HOST'))
      'DATASTORE_EMULATOR_HOST': const String.fromEnvironment(
        'DATASTORE_EMULATOR_HOST',
      ),
    'EAZY_STAGING_PROJECT_ID': const String.fromEnvironment(
      'EAZY_STAGING_PROJECT_ID',
    ),
    if (const bool.hasEnvironment('EAZY_SPARK_LOCAL'))
      'EAZY_SPARK_LOCAL': const String.fromEnvironment('EAZY_SPARK_LOCAL'),
    if (const bool.hasEnvironment('EAZY_SPARK_TUNNEL'))
      'EAZY_SPARK_TUNNEL': const String.fromEnvironment('EAZY_SPARK_TUNNEL'),
    if (const bool.hasEnvironment('EAZY_SPARK_CA_CERTIFICATE'))
      'EAZY_SPARK_CA_CERTIFICATE': const String.fromEnvironment(
        'EAZY_SPARK_CA_CERTIFICATE',
      ),
    if (const bool.hasEnvironment('EAZY_CONTROL_DEMO_ENABLED'))
      'EAZY_CONTROL_DEMO_ENABLED': const String.fromEnvironment(
        'EAZY_CONTROL_DEMO_ENABLED',
      ),
    if (const bool.hasEnvironment('EAZY_ANALYSIS_ENABLED'))
      'EAZY_ANALYSIS_ENABLED': const String.fromEnvironment(
        'EAZY_ANALYSIS_ENABLED',
      ),
    'FIREBASE_API_KEY': const String.fromEnvironment('FIREBASE_API_KEY'),
    'FIREBASE_APP_ID': const String.fromEnvironment('FIREBASE_APP_ID'),
    'FIREBASE_MESSAGING_SENDER_ID': const String.fromEnvironment(
      'FIREBASE_MESSAGING_SENDER_ID',
    ),
    'FIREBASE_AUTH_DOMAIN': const String.fromEnvironment(
      'FIREBASE_AUTH_DOMAIN',
    ),
    'EAZY_ACCOUNT_REGISTRATION_ENABLED': const String.fromEnvironment(
      'EAZY_ACCOUNT_REGISTRATION_ENABLED',
      defaultValue: 'false',
    ),
  });

  AppEnvironment();
}

class LocalEnvironment extends AppEnvironment {
  LocalEnvironment({
    this.name = 'development',
    this.projectId = 'demo-eazy-local',
    this.emulatorHost = 'localhost',
    String apiUrl = 'http://localhost:8000/api/v1',
    this.controlDemoEnabled = false,
    this.analysisEnabled = false,
  }) : apiBase = Uri.parse(apiUrl) {
    const hosts = {'localhost', '127.0.0.1', '10.0.2.2'};
    if (!{'development', 'test'}.contains(name) ||
        projectId != 'demo-eazy-local' ||
        !hosts.contains(emulatorHost) ||
        apiBase.scheme != 'http' ||
        !hosts.contains(apiBase.host) ||
        apiBase.userInfo.isNotEmpty ||
        apiBase.hasQuery ||
        apiBase.hasFragment ||
        apiBase.path != '/api/v1' ||
        !apiBase.hasPort ||
        apiBase.port < 1 ||
        apiBase.port > 65535) {
      throw ArgumentError(
        'Stage 1 requires explicit local emulator configuration.',
      );
    }
  }

  factory LocalEnvironment.fromDefines() => LocalEnvironment(
    name: const String.fromEnvironment('EAZY_ENV', defaultValue: 'development'),
    projectId: const String.fromEnvironment(
      'FIREBASE_PROJECT_ID',
      defaultValue: 'demo-eazy-local',
    ),
    emulatorHost: const String.fromEnvironment(
      'EAZY_EMULATOR_HOST',
      defaultValue: 'localhost',
    ),
    apiUrl: const String.fromEnvironment(
      'EAZY_API_BASE_URL',
      defaultValue: 'http://localhost:8000/api/v1',
    ),
    controlDemoEnabled: _controlDemoFlag(
      const String.fromEnvironment(
        'EAZY_CONTROL_DEMO_ENABLED',
        defaultValue: 'false',
      ),
    ),
    analysisEnabled: _controlDemoFlag(
      const String.fromEnvironment(
        'EAZY_ANALYSIS_ENABLED',
        defaultValue: 'false',
      ),
    ),
  );

  @override
  final String name;
  @override
  final String projectId;
  final String emulatorHost;
  @override
  final Uri apiBase;
  @override
  final bool controlDemoEnabled;
  @override
  final bool analysisEnabled;
}

class StagingEnvironment extends AppEnvironment {
  StagingEnvironment(Map<String, String> values)
    : projectId = values['FIREBASE_PROJECT_ID'] ?? '',
      apiBase = Uri.parse(values['EAZY_API_BASE_URL'] ?? ''),
      apiKey = values['FIREBASE_API_KEY'] ?? '',
      appId = values['FIREBASE_APP_ID'] ?? '',
      messagingSenderId = values['FIREBASE_MESSAGING_SENDER_ID'] ?? '',
      authDomain = values['FIREBASE_AUTH_DOMAIN'] ?? '',
      sparkLocal = values['EAZY_SPARK_LOCAL'] == 'true',
      sparkTunnel = values['EAZY_SPARK_TUNNEL'] == 'true',
      sparkCaCertificate = values['EAZY_SPARK_CA_CERTIFICATE'] ?? '',
      controlDemoEnabled = values['EAZY_CONTROL_DEMO_ENABLED'] == 'true',
      analysisEnabled = values['EAZY_ANALYSIS_ENABLED'] == 'true',
      accountRegistrationEnabled =
          values['EAZY_ACCOUNT_REGISTRATION_ENABLED'] == 'true' {
    final apiUrl = values['EAZY_API_BASE_URL'] ?? '';
    final dns = RegExp(
      r'^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+$',
    );
    final localApi =
        sparkLocal &&
        projectId == 'eazy-staging-4aca4' &&
        _privateHost(apiBase.host) &&
        apiBase.hasPort &&
        apiBase.port >= 1024 &&
        sparkCaCertificate.length <= 8192 &&
        RegExp(r'^[A-Za-z0-9+/]+={0,2}$').hasMatch(sparkCaCertificate);
    final tunnelApi =
        sparkTunnel &&
        !sparkLocal &&
        projectId == 'eazy-staging-4aca4' &&
        appId.contains(':web:') &&
        !accountRegistrationEnabled &&
        RegExp(r'^https://[a-z0-9]+(?:-[a-z0-9]+)*\.trycloudflare\.com/api/v1$')
            .hasMatch(apiUrl);
    if ((!sparkDemo &&
            values['EAZY_CONTROL_DEMO_ENABLED'] != null &&
            values['EAZY_CONTROL_DEMO_ENABLED'] != 'false') ||
        (!sparkDemo &&
            values['EAZY_ANALYSIS_ENABLED'] != null &&
            values['EAZY_ANALYSIS_ENABLED'] != 'false') ||
        !{'true', 'false'}.contains(values['EAZY_SPARK_LOCAL'] ?? 'false') ||
        !{'true', 'false'}.contains(values['EAZY_SPARK_TUNNEL'] ?? 'false') ||
        (sparkLocal && !localApi) ||
        (sparkTunnel && !tunnelApi) ||
        (!sparkLocal && sparkCaCertificate.isNotEmpty) ||
        !{
          'true',
          'false',
        }.contains(values['EAZY_CONTROL_DEMO_ENABLED'] ?? 'false') ||
        !{
          'true',
          'false',
        }.contains(values['EAZY_ANALYSIS_ENABLED'] ?? 'false') ||
        !{
          'true',
          'false',
        }.contains(values['EAZY_ACCOUNT_REGISTRATION_ENABLED'] ?? 'false') ||
        (accountRegistrationEnabled && projectId != 'eazy-staging-4aca4') ||
        values['EAZY_ENV'] != 'staging' ||
        values.values.any(
          (value) => RegExp(r'[\x00-\x20\x7f]').hasMatch(value),
        ) ||
        !RegExp(r'^[a-z][a-z0-9-]{4,28}[a-z0-9]$').hasMatch(projectId) ||
        projectId.startsWith('demo-') ||
        projectId == 'eazy-1d9af' ||
        values['EAZY_STAGING_PROJECT_ID'] != projectId ||
        values.keys.any(
          (key) =>
              key == 'EAZY_EMULATOR_HOST' ||
              key == 'EAZY_USE_EMULATORS' ||
              key.endsWith('_EMULATOR_HOST'),
        ) ||
        apiBase.scheme != 'https' ||
        (!localApi &&
            (!RegExp(r'^https://[a-z0-9.-]+(?::443)?/api/v1$')
                    .hasMatch(apiUrl) ||
                !dns.hasMatch(apiBase.host) ||
                RegExp(r'^[0-9.]+$').hasMatch(apiBase.host) ||
                apiBase.host.endsWith('.localhost') ||
                apiBase.host.endsWith('.local') ||
                (apiBase.hasPort && apiBase.port != 443))) ||
        apiBase.userInfo.isNotEmpty ||
        apiBase.hasQuery ||
        apiBase.hasFragment ||
        apiBase.path != '/api/v1' ||
        apiBase.authority.endsWith(':') ||
        RegExp(r'[\x00-\x20\x7f\\]').hasMatch(apiUrl) ||
        !RegExp(r'^AIza[0-9A-Za-z_-]{35}$').hasMatch(apiKey) ||
        !RegExp(r'^[0-9]{6,15}$').hasMatch(messagingSenderId) ||
        !RegExp('^1:$messagingSenderId:(web|android):[a-f0-9]+\$')
            .hasMatch(appId) ||
        authDomain != '$projectId.firebaseapp.com') {
      throw ArgumentError(
        'Explicit Staging HTTPS and Firebase configuration is required.',
      );
    }
  }

  @override
  String get name => 'staging';
  @override
  final String projectId;
  @override
  final Uri apiBase;
  final String apiKey;
  final String appId;
  final String messagingSenderId;
  final String authDomain;
  @override
  final bool sparkLocal;
  @override
  final bool sparkTunnel;
  @override
  final String sparkCaCertificate;
  @override
  final bool controlDemoEnabled;
  @override
  final bool analysisEnabled;
  @override
  final bool accountRegistrationEnabled;
}

bool _privateHost(String host) {
  if (host == 'localhost') return true;
  final parts = host.split('.').map(int.tryParse).toList();
  if (parts.length != 4 ||
      parts.any((part) => part == null || part < 0 || part > 255)) {
    return false;
  }
  return parts[0] == 127 ||
      parts[0] == 10 ||
      (parts[0] == 172 && parts[1]! >= 16 && parts[1]! <= 31) ||
      (parts[0] == 192 && parts[1] == 168);
}
