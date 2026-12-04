// SPDX-License-Identifier: Apache-2.0
/// Personalization-as-data proof (ADR-SFT-005): the theme is entirely derived
/// from the branding document — identical behavior on Android, iOS and Web.
library;

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:soma_app/src/core/branding/branding_models.dart';
import 'package:soma_app/src/core/branding/theme_engine.dart';

void main() {
  final branding = BrandingConfig.fromJson(const {
    'tenant': 'cannachain',
    'app_name': 'CannaChain Trace',
    'tagline': 'Seed to sale, verified',
    'design_tokens': {
      'primary': '#4A148C',
      'secondary': '#7B1FA2',
      'accent': '#00E676',
      'background': '#F3E5F5',
      'surface': '#FFFFFF',
      'text': '#212121',
      'font_family': 'Roboto',
    },
    'i18n': {'default_locale': 'es', 'supported_locales': ['es', 'en']},
    'feature_flags': {'scan': true, 'capture': true, 'cannabis_overlay': true},
    'version': '1733310000.0',
  });

  test('design tokens map to theme colors', () {
    final theme = ThemeEngine.light(branding);
    expect(theme.colorScheme.primary, const Color(0xFF4A148C));
    expect(theme.colorScheme.secondary, const Color(0xFF7B1FA2));
    expect(theme.colorScheme.tertiary, const Color(0xFF00E676));
    expect(theme.scaffoldBackgroundColor, const Color(0xFFF3E5F5));
  });

  test('same tokens produce CSS variables for portal pages', () {
    final css = ThemeEngine.cssVariables(branding);
    expect(css['--soma-primary'], '#4A148C');
    expect(css['--soma-font-family'], 'Roboto');
  });

  test('feature flags gate features as data', () {
    expect(branding.flag('cannabis_overlay'), isTrue);
    expect(branding.flag('recall'), isFalse);
    expect(branding.flag('unknown_flag', orElse: true), isTrue);
  });

  test('default branding keeps the app usable offline', () {
    final fallback = BrandingConfig.defaults();
    expect(fallback.appName, 'SomaFoodTracking');
    expect(fallback.flag('capture'), isTrue);
    expect(fallback.i18n.defaultLocale, 'en');
    expect(fallback.tokens.primary, '#FF4D00'); // Soma brand
  });

  test('dark theme uses dark tokens (dark-first Soma look)', () {
    final dark = ThemeEngine.dark(branding);
    expect(dark.scaffoldBackgroundColor, const Color(0xFF0A0A0A));
    expect(dark.brightness, Brightness.dark);

    final light = ThemeEngine.light(branding);
    expect(light.scaffoldBackgroundColor, const Color(0xFFF3E5F5));
    expect(light.brightness, Brightness.light);
  });

  test('CSS variables expose both themes', () {
    final css = ThemeEngine.cssVariables(branding);
    expect(css['--soma-dark-background'], '#0A0A0A');
    expect(css['--soma-font-heading'], 'Geist');
  });
}
