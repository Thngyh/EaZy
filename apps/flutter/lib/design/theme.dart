import 'package:flutter/material.dart';

abstract final class EaZyColors {
  static const gold = Color(0xFFF4B400);
  static const goldDark = Color(0xFFDFA400);
  static const goldSoft = Color(0xFFFFF1BF);
  static const goldPale = Color(0xFFFFF9E8);
  static const warm = Color(0xFFFFFDF7);
  static const ink = Color(0xFF1F2328);
  static const muted = Color(0xFF6C7480);
  static const border = Color(0xFFE3E6EA);
  static const danger = Color(0xFFC23838);
}

ThemeData eazyTheme() => ThemeData(
  useMaterial3: true,
  fontFamily: 'Arial',
  scaffoldBackgroundColor: EaZyColors.warm,
  colorScheme: ColorScheme.fromSeed(
    seedColor: EaZyColors.gold,
    primary: EaZyColors.ink,
    secondary: EaZyColors.gold,
    surface: Colors.white,
    error: EaZyColors.danger,
  ),
  appBarTheme: const AppBarTheme(
    backgroundColor: Colors.white, foregroundColor: EaZyColors.ink,
    elevation: 0, surfaceTintColor: Colors.white,
  ),
  cardTheme: const CardThemeData(
    color: Colors.white, elevation: 0, margin: EdgeInsets.zero,
    shape: RoundedRectangleBorder(
      borderRadius: BorderRadius.all(Radius.circular(16)),
      side: BorderSide(color: EaZyColors.border),
    ),
  ),
  inputDecorationTheme: const InputDecorationTheme(
    filled: true, fillColor: Colors.white,
    border: OutlineInputBorder(borderRadius: BorderRadius.all(Radius.circular(12))),
    enabledBorder: OutlineInputBorder(
      borderRadius: BorderRadius.all(Radius.circular(12)),
      borderSide: BorderSide(color: EaZyColors.border),
    ),
    focusedBorder: OutlineInputBorder(
      borderRadius: BorderRadius.all(Radius.circular(12)),
      borderSide: BorderSide(color: EaZyColors.gold, width: 2),
    ),
    contentPadding: EdgeInsets.all(14),
  ),
  navigationBarTheme: const NavigationBarThemeData(
    backgroundColor: Colors.white, indicatorColor: EaZyColors.goldSoft, height: 72,
  ),
  filledButtonTheme: FilledButtonThemeData(style: FilledButton.styleFrom(
    backgroundColor: EaZyColors.ink, foregroundColor: Colors.white,
    padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 14),
    shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(11)),
  )),
);
