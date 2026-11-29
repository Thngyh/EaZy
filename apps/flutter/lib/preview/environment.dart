import '../core/environment.dart';

/// No Firebase project, HTTP destination or environment-define fallback exists.
final class PreviewEnvironment extends AppEnvironment {
  @override
  String get name => 'preview';
  @override
  bool get isPreview => true;
  @override
  bool get accountRegistrationEnabled => false;
  @override
  String get projectId => '';
  @override
  Uri get apiBase => Uri.parse('preview:/api/v1');
}
