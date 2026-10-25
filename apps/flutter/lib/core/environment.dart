class LocalEnvironment {
  LocalEnvironment({
    this.name = 'development',
    this.projectId = 'demo-eazy-local',
    this.emulatorHost = 'localhost',
    String apiUrl = 'http://localhost:8000/api/v1',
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
  );

  final String name;
  final String projectId;
  final String emulatorHost;
  final Uri apiBase;
}
