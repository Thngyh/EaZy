import 'package:flutter/material.dart';

abstract final class EaZyColors {
  static const gold = Color(0xFFF4B400);
  static const goldDark = Color(0xFFDFA400);
  static const goldSoft = Color(0xFFFFF1BF);
  static const goldPale = Color(0xFFFFF9E8);
  static const warm = Color(0xFFFFFDF7);
  static const ink = Color(0xFF1F2328);
  static const ink2 = Color(0xFF434A54);
  static const muted = Color(0xFF6C7480);
  static const border = Color(0xFFE3E6EA);
  static const surfaceMuted = Color(0xFFF5F6F7);
  static const success = Color(0xFF18794E);
  static const successSoft = Color(0xFFE7F6EE);
  static const danger = Color(0xFFC23838);
  static const dangerSoft = Color(0xFFFCEAEA);
  static const warning = Color(0xFFB86500);
  static const warningSoft = Color(0xFFFFF0DC);
}

ThemeData eazyTheme() => ThemeData(
  useMaterial3: true,
  fontFamily: 'Arial',
  textTheme: const TextTheme(
    displaySmall: TextStyle(
      fontSize: 44,
      fontWeight: FontWeight.w600,
      letterSpacing: -1.5,
    ),
    headlineLarge: TextStyle(
      fontSize: 32,
      fontWeight: FontWeight.w700,
      letterSpacing: -1,
    ),
    headlineMedium: TextStyle(
      fontSize: 30,
      fontWeight: FontWeight.w700,
      letterSpacing: -0.8,
    ),
    headlineSmall: TextStyle(
      fontSize: 24,
      fontWeight: FontWeight.w600,
      letterSpacing: -0.5,
    ),
    titleLarge: TextStyle(fontSize: 20, fontWeight: FontWeight.w600),
    titleMedium: TextStyle(fontSize: 16, fontWeight: FontWeight.w600),
    bodyLarge: TextStyle(fontSize: 16, height: 1.5),
    bodyMedium: TextStyle(fontSize: 14, height: 1.5),
    bodySmall: TextStyle(fontSize: 13, height: 1.5),
  ).apply(bodyColor: EaZyColors.ink, displayColor: EaZyColors.ink),
  materialTapTargetSize: MaterialTapTargetSize.padded,
  visualDensity: VisualDensity.standard,
  scaffoldBackgroundColor: EaZyColors.warm,
  colorScheme: ColorScheme.fromSeed(
    seedColor: EaZyColors.gold,
    brightness: Brightness.light,
    primary: EaZyColors.ink,
    secondary: EaZyColors.gold,
    surface: Colors.white,
    error: EaZyColors.danger,
  ),
  appBarTheme: const AppBarTheme(
    backgroundColor: Colors.white,
    foregroundColor: EaZyColors.ink,
    elevation: 0,
    scrolledUnderElevation: 1,
    surfaceTintColor: Colors.white,
  ),
  cardTheme: const CardThemeData(
    color: Colors.white,
    surfaceTintColor: Colors.white,
    elevation: 0,
    margin: EdgeInsets.zero,
    shape: RoundedRectangleBorder(
      borderRadius: BorderRadius.all(Radius.circular(16)),
      side: BorderSide(color: EaZyColors.border),
    ),
  ),
  inputDecorationTheme: const InputDecorationTheme(
    filled: true,
    fillColor: Colors.white,
    border: OutlineInputBorder(
      borderRadius: BorderRadius.all(Radius.circular(12)),
      borderSide: BorderSide(color: EaZyColors.border),
    ),
    enabledBorder: OutlineInputBorder(
      borderRadius: BorderRadius.all(Radius.circular(12)),
      borderSide: BorderSide(color: EaZyColors.border),
    ),
    focusedBorder: OutlineInputBorder(
      borderRadius: BorderRadius.all(Radius.circular(12)),
      borderSide: BorderSide(color: EaZyColors.ink2, width: 2),
    ),
    contentPadding: EdgeInsets.all(14),
  ),
  navigationBarTheme: NavigationBarThemeData(
    backgroundColor: Colors.white,
    surfaceTintColor: Colors.white,
    indicatorColor: EaZyColors.goldSoft,
    height: 72,
    labelTextStyle: WidgetStateProperty.resolveWith(
      (states) => TextStyle(
        color: states.contains(WidgetState.selected)
            ? EaZyColors.ink
            : EaZyColors.muted,
        fontSize: 11,
        fontWeight: states.contains(WidgetState.selected)
            ? FontWeight.w700
            : FontWeight.w500,
      ),
    ),
  ),
  filledButtonTheme: FilledButtonThemeData(
    style: FilledButton.styleFrom(
      minimumSize: const Size(48, 48),
      backgroundColor: EaZyColors.ink,
      foregroundColor: Colors.white,
      padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 14),
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(11)),
      textStyle: const TextStyle(
        fontFamily: 'Arial',
        fontWeight: FontWeight.w700,
      ),
    ),
  ),
  outlinedButtonTheme: OutlinedButtonThemeData(
    style: OutlinedButton.styleFrom(
      minimumSize: const Size(48, 48),
      foregroundColor: EaZyColors.ink,
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 13),
      side: const BorderSide(color: EaZyColors.border),
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(11)),
      textStyle: const TextStyle(
        fontFamily: 'Arial',
        fontWeight: FontWeight.w700,
      ),
    ),
  ),
  dividerColor: EaZyColors.border,
);
