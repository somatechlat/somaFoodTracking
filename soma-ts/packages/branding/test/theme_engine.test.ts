// SPDX-License-Identifier: Apache-2.0
/// Personalization-as-data proof (ADR-SFT-005): the theme is entirely derived
/// from the branding document — identical behavior on every web target.
import { describe, expect, it } from 'vitest';

import { BrandingConfig } from '../src/branding_models';
import { ThemeEngine } from '../src/theme_engine';

describe('theme engine', () => {
  const branding = BrandingConfig.fromJson({
    tenant: 'cannachain',
    app_name: 'CannaChain Trace',
    tagline: 'Seed to sale, verified',
    design_tokens: {
      primary: '#4A148C',
      secondary: '#7B1FA2',
      accent: '#00E676',
      background: '#F3E5F5',
      surface: '#FFFFFF',
      text: '#212121',
      font_family: 'Roboto',
    },
    i18n: { default_locale: 'es', supported_locales: ['es', 'en'] },
    feature_flags: { scan: true, capture: true, cannabis_overlay: true },
    version: '1733310000.0',
  });

  it('design tokens map to theme colors', () => {
    const theme = ThemeEngine.light(branding);
    expect(theme.colorScheme.primary.value).toBe(0xff4a148c);
    expect(theme.colorScheme.secondary.value).toBe(0xff7b1fa2);
    expect(theme.colorScheme.tertiary.value).toBe(0xff00e676);
    expect(theme.scaffoldBackgroundColor.value).toBe(0xfff3e5f5);
  });

  it('same tokens produce CSS variables for portal pages', () => {
    const css = ThemeEngine.cssVariables(branding);
    expect(css['--soma-primary']).toBe('#4A148C');
    expect(css['--soma-font-family']).toBe('Roboto');
  });

  it('feature flags gate features as data', () => {
    expect(branding.flag('cannabis_overlay')).toBe(true);
    expect(branding.flag('recall')).toBe(false);
    expect(branding.flag('unknown_flag', { orElse: true })).toBe(true);
  });

  it('default branding keeps the app usable offline', () => {
    const fallback = BrandingConfig.defaults();
    expect(fallback.appName).toBe('SomaFoodTracking');
    expect(fallback.flag('capture')).toBe(true);
    expect(fallback.i18n.defaultLocale).toBe('en');
    expect(fallback.tokens.primary).toBe('#FF4D00'); // Soma brand
  });

  it('dark theme uses dark tokens (dark-first Soma look)', () => {
    const dark = ThemeEngine.dark(branding);
    expect(dark.scaffoldBackgroundColor.value).toBe(0xff0a0a0a);
    expect(dark.brightness).toBe('dark');

    const light = ThemeEngine.light(branding);
    expect(light.scaffoldBackgroundColor.value).toBe(0xfff3e5f5);
    expect(light.brightness).toBe('light');
  });

  it('CSS variables expose both themes', () => {
    const css = ThemeEngine.cssVariables(branding);
    expect(css['--soma-dark-background']).toBe('#0A0A0A');
    expect(css['--soma-font-heading']).toBe('Geist');
  });
});
