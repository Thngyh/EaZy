import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';

import 'presentation.dart';

/// English framework controls with the approved Malaysian date/time presentation.
/// No intl dependency or device timezone assumption; storage/period keys are unchanged.
class EaZyMaterialLocalizations extends DefaultMaterialLocalizations {
  const EaZyMaterialLocalizations();
  @override
  String formatCompactDate(DateTime date) => formatCalendarDate(date);
  @override
  String formatShortDate(DateTime date) => formatCalendarDate(date);
  @override
  String formatMediumDate(DateTime date) => formatCalendarDate(date);
  @override
  String formatFullDate(DateTime date) => formatCalendarDate(date);
  @override
  String formatMonthYear(DateTime date) =>
      '${date.month.toString().padLeft(2, '0')}/${date.year.toString().padLeft(4, '0')}';
  @override
  String get dateHelpText => 'DD/MM/YYYY';
  @override
  DateTime? parseCompactDate(String? inputString) {
    final match = RegExp(r'^(\d{1,2})/(\d{1,2})/(\d{4})$')
        .firstMatch(inputString?.trim() ?? '');
    if (match == null) {
      return null;
    }
    final day = int.parse(match[1]!);
    final month = int.parse(match[2]!);
    final year = int.parse(match[3]!);
    final date = DateTime(year, month, day);
    return date.year == year && date.month == month && date.day == day
        ? date
        : null;
  }

  @override
  TimeOfDayFormat timeOfDayFormat({bool alwaysUse24HourFormat = false}) =>
      TimeOfDayFormat.HH_colon_mm;
  @override
  String formatTimeOfDay(
    TimeOfDay timeOfDay, {
    bool alwaysUse24HourFormat = false,
  }) =>
      '${timeOfDay.hour.toString().padLeft(2, '0')}:${timeOfDay.minute.toString().padLeft(2, '0')}';
}

class EaZyLocalizationsDelegate
    extends LocalizationsDelegate<MaterialLocalizations> {
  const EaZyLocalizationsDelegate();
  @override
  bool isSupported(Locale locale) => locale.languageCode == 'en';
  @override
  Future<MaterialLocalizations> load(Locale locale) =>
      SynchronousFuture(const EaZyMaterialLocalizations());
  @override
  bool shouldReload(EaZyLocalizationsDelegate old) => false;
}
