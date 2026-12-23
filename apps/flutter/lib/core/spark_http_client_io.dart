import 'dart:convert';
import 'dart:io';

import 'package:http/http.dart' as http;
import 'package:http/io_client.dart';

import 'environment.dart';

http.Client createApiHttpClient(AppEnvironment environment) {
  if (!environment.sparkLocal) return http.Client();
  final trust = SecurityContext(withTrustedRoots: false);
  trust.setTrustedCertificatesBytes(
    base64Decode(environment.sparkCaCertificate),
  );
  return IOClient(HttpClient(context: trust));
}
