// SPDX-License-Identifier: Apache-2.0
/// Theme engine: maps the tenant design tokens (data) to Flutter themes.
///
/// Soma brand system (yachaq.ai / somatech.dev): #FF4D00 accent, Inter/Geist,
/// dark-first with a first-class light theme. This is the personalization
/// mechanism of ADR-SFT-005 — the same tokens power Android, iOS and Web builds;
/// nothing about look & feel is compiled per platform or per tenant.
library;

import 'package:flutter/material.dart';

import 'branding_models.dart';

class ThemeEngine {
  const ThemeEngine._();

  static ThemeData light(BrandingConfig branding) => _build(branding, Brightness.light);

  static ThemeData dark(BrandingConfig branding) => _build(branding, Brightness.dark);

  static ThemeData _build(BrandingConfig branding, Brightness brightness) {
    final t = branding.tokens;
    final isDark = brightness == Brightness.dark;
    final scheme = ColorScheme.fromSeed(
      seedColor: t.primaryColor,
      brightness: brightness,
      primary: t.primaryColor,
      secondary: t.secondaryColor,
      tertiary: t.accentColor,
      surface: isDark ? t.darkSurfaceColor : t.surfaceColor,
    );
    final base = ThemeData(
      useMaterial3: true,
      colorScheme: scheme,
      fontFamily: t.fontFamily,
      scaffoldBackgroundColor: isDark ? t.darkBackgroundColor : t.backgroundColor,
    );
    return base.copyWith(
      textTheme: base.textTheme.apply(
        bodyColor: isDark ? t.darkTextColor : t.textColor,
        displayColor: isDark ? t.darkTextColor : t.textColor,
        fontFamily: t.fontFamily,
      ),
      appBarTheme: AppBarTheme(
        backgroundColor: isDark ? t.darkSurfaceColor : t.primaryColor,
        foregroundColor: isDark ? t.darkTextColor : Colors.white,
        elevation: 0,
        titleTextStyle: TextStyle(
          fontFamily: t.headingFontFamily,
          fontSize: 19,
          fontWeight: FontWeight.w700,
          color: isDark ? t.darkTextColor : Colors.white,
        ),
      ),
      floatingActionButtonTheme: FloatingActionButtonThemeData(
        backgroundColor: scheme.tertiary,
        foregroundColor: Colors.white,
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          backgroundColor: scheme.primary,
          foregroundColor: Colors.white,
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
        ),
      ),
      cardTheme: CardThemeData(
        elevation: 0,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(16),
          side: BorderSide(
            color: isDark ? Colors.white12 : Colors.black12,
          ),
        ),
        color: isDark ? t.darkSurfaceColor : t.surfaceColor,
      ),
      chipTheme: base.chipTheme.copyWith(
        side: BorderSide(color: isDark ? Colors.white12 : Colors.black12),
      ),
    );
  }

  /// The same tokens expressed as CSS custom properties, for server-rendered
  /// portal pages — one personalization source, two renderers (light + dark).
  static Map<String, String> cssVariables(BrandingConfig branding) => {
        '--soma-primary': branding.tokens.primary,
        '--soma-secondary': branding.tokens.secondary,
        '--soma-accent': branding.tokens.accent,
        '--soma-background': branding.tokens.background,
        '--soma-surface': branding.tokens.surface,
        '--soma-text': branding.tokens.text,
        '--soma-font-family': branding.tokens.fontFamily,
        '--soma-font-heading': branding.tokens.headingFontFamily,
        '--soma-dark-background': branding.tokens.darkBackground,
        '--soma-dark-surface': branding.tokens.darkSurface,
        '--soma-dark-text': branding.tokens.darkText,
      };
}
