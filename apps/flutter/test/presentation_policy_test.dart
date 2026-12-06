import 'package:eazy/design/presentation.dart';
import 'package:eazy/design/localizations.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('framework date/time input is English DD/MM/YYYY and24h without changing calendar day', () {
    const locale = EaZyMaterialLocalizations();
    expect(locale.formatCompactDate(DateTime(2026, 12, 6)), '06/12/2026');
    expect(locale.dateHelpText, 'DD/MM/YYYY');
    expect(locale.parseCompactDate('06/12/2026'), DateTime(2026, 12, 6));
    expect(locale.parseCompactDate('12/06/2026'), DateTime(2026, 6, 12));
    expect(locale.parseCompactDate('29/02/2026'), isNull);
    expect(
      locale.formatTimeOfDay(const TimeOfDay(hour: 23, minute: 49)),
      '23:49',
    );
    expect(locale.timeOfDayFormat(), TimeOfDayFormat.HH_colon_mm);
  });

  final cases = {
    '2026-12-06T15:49:59Z': '23:49 06/12/2026',
    '2026-12-06T23:49:00+08:00': '23:49 06/12/2026',
    '2026-12-31T16:00:00Z': '00:00 01/01/2027',
    '2026-01-31T16:01:00Z': '00:01 01/02/2026',
    '2026-12-31T18:30:00-05:00': '07:30 01/01/2027',
    '2028-02-29T00:00:00Z': '08:00 29/02/2028',
  };
  for (final c in cases.entries) {
    test('MYT instant conversion preserves boundary ${c.key}', () {
      expect(formatMyt(c.key), c.value);
      expect(formatDate(c.key), c.value.substring(6));
      expect(formatTime(c.key), c.value.substring(0, 5));
    });
  }
  for (final invalid in [
    null,
    '',
    'unsupported',
    '2026-02-29T00:00:00Z',
    '2026-12-06T24:00:00Z',
    '2026-12-06T23:49:00',
  ]) {
    test(
      'malformed or timezone-ambiguous instant remains Unknown $invalid',
      () {
        expect(formatMyt(invalid), 'Unknown');
        expect(formatTime(invalid), 'Unknown');
      },
    );
  }
  test('calendar dates and bucket labels do not acquire fake instants or change keys', () {
    const date = '2026-12-06';
    expect(formatMyt(date), '06/12/2026');
    expect(formatDate(date), '06/12/2026');
    expect(formatTime(date), 'Unknown');
    expect(formatPeriodLabel('2026-12-06 23:49 +08:00'), '23:49 06/12/2026');
    expect(formatPeriodLabel(date), '06/12/2026');
    expect(formatMonth('2026-12'), '12/2026');
    expect(formatMonth('2026-13'), 'Unknown');
    expect(formatPeriodLabel('Baseline only'), 'Baseline only');
    expect(date, '2026-12-06');
  });
  for (final unknown in [
    null,
    '',
    'UNKNOWN',
    'UNKNOW',
    'Unknow',
    ' unknown ',
    'unsupported_new_status',
  ]) {
    test('status presentation canonical Unknown $unknown', () {
      expect(statusLabel(unknown), 'Unknown');
    });
  }
  test('verified states remain distinct and a numeric zero is never a missing state', () {
    expect(statusLabel('RTC_OK'), 'RTC OK');
    expect(statusLabel('NO_DATA'), 'No data');
    expect(statusLabel('WARMUP'), 'Warming up');
    expect(statusLabel('OFFLINE'), 'Offline');
    expect(statusLabel('DISCONNECTED'), 'Disconnected');
    expect(statusLabel('ABNORMAL'), 'Abnormal');
    expect(statusLabel('STALE'), 'Stale');
    expect(statusLabel('OFF'), 'Off');
  });
}
