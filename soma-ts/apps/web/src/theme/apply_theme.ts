// SPDX-License-Identifier: Apache-2.0
/// Applies the branding-derived theme to the document (the web renderer of the
/// same ThemeEngine the Dart client consumes).
import type {
  BrandingConfig} from '@soma/branding';
import {
  ThemeEngine,
  type Theme,
  type ThemeMode,
} from '@soma/branding';

export function resolveBrightness(
  mode: ThemeMode,
  systemPrefersDark: boolean,
): 'light' | 'dark' {
  return mode === 'system' ? (systemPrefersDark ? 'dark' : 'light') : mode;
}

export function themeFor(
  branding: BrandingConfig,
  brightness: 'light' | 'dark',
): Theme {
  return brightness === 'dark' ? ThemeEngine.dark(branding) : ThemeEngine.light(branding);
}

/// Writes the theme (token CSS variables + active brightness values) onto the
/// document root and mirrors app-level metadata (title, locale).
export function applyTheme(branding: BrandingConfig, theme: Theme): void {
  const root = document.documentElement;
  for (const [key, value] of Object.entries(ThemeEngine.cssVariables(branding))) {
    root.style.setProperty(key, value);
  }
  root.dataset['theme'] = theme.brightness;
  root.style.colorScheme = theme.brightness;
  root.lang = branding.i18n.defaultLocale;
  document.title = branding.appName;

  root.style.setProperty('--soma-scaffold', theme.scaffoldBackgroundColor.toCss());
  root.style.setProperty('--soma-surface-active', theme.colorScheme.surface.toCss());
  root.style.setProperty('--soma-text-active', theme.textTheme.bodyColor.toCss());
  root.style.setProperty('--soma-appbar-bg', theme.appBarTheme.backgroundColor.toCss());
  root.style.setProperty('--soma-appbar-fg', theme.appBarTheme.foregroundColor.toCss());
  root.style.setProperty('--soma-card-border', theme.cardTheme.sideColor.toCss());
  root.style.setProperty('--soma-button-bg', theme.filledButtonTheme.backgroundColor.toCss());
  root.style.setProperty('--soma-button-fg', theme.filledButtonTheme.foregroundColor.toCss());
  root.style.setProperty('--soma-accent-active', theme.colorScheme.tertiary.toCss());
  root.style.setProperty('--soma-font-family-value', theme.fontFamily);
  root.style.setProperty('--soma-font-heading-value', theme.appBarTheme.titleTextStyle.fontFamily);
}
