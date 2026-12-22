/// Presentation only. Never use these labels as API values or period keys.
String _two(int value) => value.toString().padLeft(2, '0');

DateTime? _calendar(String value) {
  final match = RegExp(r'^(\d{4})-(\d{2})-(\d{2})$').firstMatch(value);
  if (match == null) {
    return null;
  }
  final year = int.parse(match[1]!);
  final month = int.parse(match[2]!);
  final day = int.parse(match[3]!);
  final at = DateTime.utc(year, month, day);
  return at.year == year && at.month == month && at.day == day ? at : null;
}

String _date(DateTime at) =>
    '${_two(at.day)}/${_two(at.month)}/${at.year.toString().padLeft(4, '0')}';
String _time(DateTime at) => '${_two(at.hour)}:${_two(at.minute)}';

/// A calendar selection is not a UTC instant and must not shift its chosen day.
String formatCalendarDate(DateTime value) => _date(value);

DateTime? _malaysianInstant(Object? value) {
  if (value is DateTime) return value.toUtc().add(const Duration(hours: 8));
  final text = value?.toString().trim() ?? '';
  // An offset is mandatory for instants: never assume the device's timezone.
  if (!RegExp(
        r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})$',
      ).hasMatch(text) ||
      _calendar(text.substring(0, 10)) == null) {
    return null;
  }
  if (int.parse(text.substring(11, 13)) > 23 ||
      int.parse(text.substring(14, 16)) > 59 ||
      int.parse(text.substring(17, 19)) > 59) {
    return null;
  }
  final at = DateTime.tryParse(text);
  return at?.toUtc().add(const Duration(hours: 8));
}

String formatMyt(Object? value) {
  final calendar = _calendar(value?.toString() ?? '');
  if (calendar != null) {
    return _date(calendar); // Date-only input is not an instant.
  }
  final at = _malaysianInstant(value);
  return at == null ? 'Unknown' : '${_time(at)} ${_date(at)}';
}

/// Compact transaction-list timestamp; the receipt retains the full date.
String formatTransactionTime(Object? value) {
  final at = _malaysianInstant(value);
  if (at == null) return 'Date unavailable';
  const months = [
    'Jan',
    'Feb',
    'Mar',
    'Apr',
    'May',
    'Jun',
    'Jul',
    'Aug',
    'Sep',
    'Oct',
    'Nov',
    'Dec',
  ];
  return '${at.day} ${months[at.month - 1]} ${at.year}, ${_time(at)}';
}

String formatDate(Object? value) {
  final at = _calendar(value?.toString() ?? '') ?? _malaysianInstant(value);
  return at == null ? 'Unknown' : _date(at);
}

String formatTime(Object? value) {
  final at = _malaysianInstant(value);
  return at == null ? 'Unknown' : _time(at);
}

String formatMonth(Object? value) {
  final text = value?.toString() ?? '';
  if (!RegExp(r'^\d{4}-(?:0[1-9]|1[0-2])$').hasMatch(text)) return 'Unknown';
  return '${text.substring(5)}/${text.substring(0, 4)}';
}

/// API local_label is an already-Malaysian calendar label, not UTC storage.
String formatPeriodLabel(Object? value) {
  final text = value?.toString() ?? '';
  if (_calendar(text) != null) return formatDate(text);
  if (RegExp(r'^\d{4}-\d{2}$').hasMatch(text)) return formatMonth(text);
  final hour = RegExp(
    r'^(\d{4}-\d{2}-\d{2})[ T](\d{2}):(\d{2})(?:\s*\+08:00)?$',
  ).firstMatch(text);
  if (hour != null &&
      _calendar(hour[1]!) != null &&
      int.parse(hour[2]!) < 24 &&
      int.parse(hour[3]!) < 60) {
    return '${hour[2]}:${hour[3]} ${formatDate(hour[1])}';
  }
  return text.isEmpty ? 'Unknown' : text; // Preserve non-date coverage labels.
}

String statusLabel(Object? value) =>
    switch (value?.toString().trim().toUpperCase()) {
      'FRESH' => 'Fresh',
      'STALE' => 'Stale',
      'OFFLINE' => 'Offline',
      'DISCONNECTED' => 'Disconnected',
      'ABNORMAL' => 'Abnormal',
      'ACCEPTED' => 'Accepted',
      'QUARANTINED' => 'Quarantined',
      'REJECTED' => 'Rejected',
      'SYNCED' => 'Synced',
      'PENDING' => 'Pending',
      'WARMUP' => 'Warming up',
      'NO_DATA' => 'No data',
      'VALID' => 'Valid',
      'INVALID' => 'Invalid',
      'RTC_OK' => 'RTC OK',
      'RTC_UNTRUSTED' => 'RTC untrusted',
      'UNVERIFIED' => 'Unverified',
      'CONNECTED' => 'Connected',
      'ACTIVE' => 'Active',
      'ENDED' => 'Ended',
      'ON' => 'On',
      'OFF' => 'Off',
      _ => 'Unknown',
    };
