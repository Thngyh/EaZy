/// Server evidence labels, independent of runtime environment and supply state.
/// A successful pilot upload alone never proves actual hardware acceptance.
String telemetryOriginLabel(Map<String, Object?> data) {
  return switch (data['data_origin']) {
    'SYNTHETIC_TEST' => 'SYNTHETIC TEST · Generated measurements, not physical electricity evidence',
    'MIXED_UNVERIFIED' =>
      'MIXED TEST EVIDENCE · Sources unverified; not billing evidence',
    'UNVERIFIED_DEVICE' =>
      'PZEM PILOT · Device measurements unverified; not billing evidence',
    'SIMULATED' => 'SIMULATION · Test data, not verified physical measurements',
    _ when data['provenance'] == 'PZEM_PILOT' =>
      'PZEM PILOT · Source unverified; physical measurement not confirmed',
    _ when data['provenance'] == 'LOCAL_SIMULATOR' =>
      'SIMULATION · Test data, not verified physical measurements',
    _ => 'UNVERIFIED SOURCE · Physical measurement not confirmed',
  };
}
