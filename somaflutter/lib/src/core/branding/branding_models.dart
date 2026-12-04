// SPDX-License-Identifier: Apache-2.0
/// Branding / personalization contract.
///
/// Mirrors, field by field, the Django `BrandingConfig.tokens()` document
/// (apps/portal/models.py) — the single source of personalization for every
/// platform (ADR-SFT-005).
library;

import 'dart:ui';

/// Design tokens (Soma brand: #FF4D00 accent, Inter/Geist) as hex strings,
/// e.g. `#FF4D00`. Includes the dark-theme triple (dark-first design).
class DesignTokens {
  const DesignTokens({
    required this.primary,
    required this.secondary,
    required this.accent,
    required this.background,
    required this.surface,
    required this.text,
    required this.fontFamily,
    this.headingFontFamily = 'Geist',
    this.darkBackground = '#0A0A0A',
    this.darkSurface = '#121212',
    this.darkText = '#F5F5F5',
  });

  final String primary;
  final String secondary;
  final String accent;
  final String background;
  final String surface;
  final String text;
  final String fontFamily;
  final String headingFontFamily;
  final String darkBackground;
  final String darkSurface;
  final String darkText;

  Color get primaryColor => _hex(primary);
  Color get secondaryColor => _hex(secondary);
  Color get accentColor => _hex(accent);
  Color get backgroundColor => _hex(background);
  Color get surfaceColor => _hex(surface);
  Color get textColor => _hex(text);
  Color get darkBackgroundColor => _hex(darkBackground);
  Color get darkSurfaceColor => _hex(darkSurface);
  Color get darkTextColor => _hex(darkText);

  static Color _hex(String value) {
    final v = value.replaceFirst('#', '');
    final full = v.length == 6 ? 'FF$v' : v;
    return Color(int.parse(full, radix: 16));
  }

  factory DesignTokens.fromJson(Map<String, dynamic> json) {
    final dark = (json['dark'] as Map?)?.cast<String, dynamic>() ?? const {};
    return DesignTokens(
      primary: json['primary'] as String? ?? '#FF4D00',
      secondary: json['secondary'] as String? ?? '#1F1F1F',
      accent: json['accent'] as String? ?? '#FF4D00',
      background: json['background'] as String? ?? '#FAFAFA',
      surface: json['surface'] as String? ?? '#FFFFFF',
      text: json['text'] as String? ?? '#121212',
      fontFamily: json['font_family'] as String? ?? 'Inter',
      headingFontFamily: json['heading_font_family'] as String? ?? 'Geist',
      darkBackground: dark['background'] as String? ?? '#0A0A0A',
      darkSurface: dark['surface'] as String? ?? '#121212',
      darkText: dark['text'] as String? ?? '#F5F5F5',
    );
  }

  Map<String, dynamic> toJson() => {
        'primary': primary,
        'secondary': secondary,
        'accent': accent,
        'background': background,
        'surface': surface,
        'text': text,
        'font_family': fontFamily,
        'heading_font_family': headingFontFamily,
        'dark': {
          'background': darkBackground,
          'surface': darkSurface,
          'text': darkText,
        },
      };
}

class I18nConfig {
  const I18nConfig({required this.defaultLocale, required this.supportedLocales});

  final String defaultLocale;
  final List<String> supportedLocales;

  factory I18nConfig.fromJson(Map<String, dynamic> json) => I18nConfig(
        defaultLocale: json['default_locale'] as String? ?? 'en',
        supportedLocales:
            (json['supported_locales'] as List?)?.cast<String>() ?? const ['en', 'es'],
      );
}

/// The personalization document served by `GET /api/v1/config/branding`.
class BrandingConfig {
  const BrandingConfig({
    required this.tenant,
    required this.appName,
    required this.tagline,
    required this.logoUrl,
    required this.tokens,
    required this.i18n,
    required this.featureFlags,
    required this.version,
  });

  final String tenant;
  final String appName;
  final String tagline;
  final String logoUrl;
  final DesignTokens tokens;
  final I18nConfig i18n;

  /// Feature gates as data: tiles, routes and workflows are shown/hidden from
  /// this map — one config change personalizes every platform at runtime.
  final Map<String, bool> featureFlags;
  final String version;

  bool flag(String name, {bool orElse = false}) => featureFlags[name] ?? orElse;

  factory BrandingConfig.fromJson(Map<String, dynamic> json) => BrandingConfig(
        tenant: json['tenant'] as String? ?? '',
        appName: json['app_name'] as String? ?? 'SomaFoodTracking',
        tagline: json['tagline'] as String? ?? '',
        logoUrl: json['logo_url'] as String? ?? '',
        tokens: DesignTokens.fromJson(
            (json['design_tokens'] as Map?)?.cast<String, dynamic>() ?? const {}),
        i18n: I18nConfig.fromJson(
            (json['i18n'] as Map?)?.cast<String, dynamic>() ?? const {}),
        featureFlags: ((json['feature_flags'] as Map?)?.cast<String, dynamic>() ?? const {})
            .map((k, v) => MapEntry(k, v == true)),
        version: json['version'] as String? ?? '',
      );

  /// Offline/degradation default (SFT-04 §9 degradation rule): the app stays
  /// usable with neutral Soma branding when the API is unreachable.
  factory BrandingConfig.defaults() => BrandingConfig.fromJson(const {
        'tenant': 'default',
        'app_name': 'SomaFoodTracking',
        'tagline': 'Farm to fork, verified',
        'design_tokens': {
          'primary': '#FF4D00',
          'secondary': '#1F1F1F',
          'accent': '#FF4D00',
          'background': '#FAFAFA',
          'surface': '#FFFFFF',
          'text': '#121212',
          'font_family': 'Inter',
          'heading_font_family': 'Geist',
          'dark': {
            'background': '#0A0A0A',
            'surface': '#121212',
            'text': '#F5F5F5',
          },
        },
        'i18n': {'default_locale': 'en', 'supported_locales': ['en', 'es']},
        'feature_flags': {
          'scan': true,
          'journey': true,
          'capture': true,
          'recall': false,
          'compliance': false,
          'sustainability': false,
          'trust': false,
          'analytics_scans': false,
          'cannabis_overlay': false,
        },
      });
}
