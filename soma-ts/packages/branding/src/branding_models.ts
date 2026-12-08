// SPDX-License-Identifier: Apache-2.0
/// Branding / personalization contract.
///
/// Mirrors, field by field, the Django `BrandingConfig.tokens()` document
/// (apps/portal/models.py) — the single source of personalization for every
/// platform (ADR-SFT-005).
import type { Color} from './color';
import { colorFromHex } from './color';

type JsonMap = Record<string, unknown>;

function asOptionalString(value: unknown): string | undefined {
  return value === undefined || value === null ? undefined : asString(value);
}

function asString(value: unknown): string {
  if (typeof value !== 'string') throw new TypeError('expected string');
  return value;
}

function asStringList(value: unknown, fallback: string[]): string[] {
  if (value === undefined || value === null) return fallback;
  if (!Array.isArray(value)) throw new TypeError('expected list');
  return value.map(asString);
}

function asOptionalMap(value: unknown): JsonMap {
  if (value === undefined || value === null) return {};
  if (typeof value !== 'object' || Array.isArray(value)) throw new TypeError('expected map');
  return value as JsonMap;
}

/// Design tokens (Soma brand: #FF4D00 accent, Inter/Geist) as hex strings,
/// e.g. `#FF4D00`. Includes the dark-theme triple (dark-first design).
export class DesignTokens {
  readonly primary: string;
  readonly secondary: string;
  readonly accent: string;
  readonly background: string;
  readonly surface: string;
  readonly text: string;
  readonly fontFamily: string;
  readonly headingFontFamily: string;
  readonly darkBackground: string;
  readonly darkSurface: string;
  readonly darkText: string;

  constructor(init: {
    primary: string;
    secondary: string;
    accent: string;
    background: string;
    surface: string;
    text: string;
    fontFamily: string;
    headingFontFamily?: string;
    darkBackground?: string;
    darkSurface?: string;
    darkText?: string;
  }) {
    this.primary = init.primary;
    this.secondary = init.secondary;
    this.accent = init.accent;
    this.background = init.background;
    this.surface = init.surface;
    this.text = init.text;
    this.fontFamily = init.fontFamily;
    this.headingFontFamily = init.headingFontFamily ?? 'Geist';
    this.darkBackground = init.darkBackground ?? '#0A0A0A';
    this.darkSurface = init.darkSurface ?? '#121212';
    this.darkText = init.darkText ?? '#F5F5F5';
  }

  get primaryColor(): Color {
    return colorFromHex(this.primary);
  }
  get secondaryColor(): Color {
    return colorFromHex(this.secondary);
  }
  get accentColor(): Color {
    return colorFromHex(this.accent);
  }
  get backgroundColor(): Color {
    return colorFromHex(this.background);
  }
  get surfaceColor(): Color {
    return colorFromHex(this.surface);
  }
  get textColor(): Color {
    return colorFromHex(this.text);
  }
  get darkBackgroundColor(): Color {
    return colorFromHex(this.darkBackground);
  }
  get darkSurfaceColor(): Color {
    return colorFromHex(this.darkSurface);
  }
  get darkTextColor(): Color {
    return colorFromHex(this.darkText);
  }

  static fromJson(json: JsonMap): DesignTokens {
    const dark = asOptionalMap(json['dark']);
    return new DesignTokens({
      primary: asOptionalString(json['primary']) ?? '#FF4D00',
      secondary: asOptionalString(json['secondary']) ?? '#1F1F1F',
      accent: asOptionalString(json['accent']) ?? '#FF4D00',
      background: asOptionalString(json['background']) ?? '#FAFAFA',
      surface: asOptionalString(json['surface']) ?? '#FFFFFF',
      text: asOptionalString(json['text']) ?? '#121212',
      fontFamily: asOptionalString(json['font_family']) ?? 'Inter',
      headingFontFamily: asOptionalString(json['heading_font_family']) ?? 'Geist',
      darkBackground: asOptionalString(dark['background']) ?? '#0A0A0A',
      darkSurface: asOptionalString(dark['surface']) ?? '#121212',
      darkText: asOptionalString(dark['text']) ?? '#F5F5F5',
    });
  }

  toJson(): JsonMap {
    return {
      primary: this.primary,
      secondary: this.secondary,
      accent: this.accent,
      background: this.background,
      surface: this.surface,
      text: this.text,
      font_family: this.fontFamily,
      heading_font_family: this.headingFontFamily,
      dark: {
        background: this.darkBackground,
        surface: this.darkSurface,
        text: this.darkText,
      },
    };
  }
}

export class I18nConfig {
  readonly defaultLocale: string;
  readonly supportedLocales: string[];

  constructor(init: { defaultLocale: string; supportedLocales: string[] }) {
    this.defaultLocale = init.defaultLocale;
    this.supportedLocales = init.supportedLocales;
  }

  static fromJson(json: JsonMap): I18nConfig {
    return new I18nConfig({
      defaultLocale: asOptionalString(json['default_locale']) ?? 'en',
      supportedLocales: asStringList(json['supported_locales'], ['en', 'es']),
    });
  }
}

/// The personalization document served by `GET /api/v1/config/branding`.
export class BrandingConfig {
  readonly tenant: string;
  readonly appName: string;
  readonly tagline: string;
  readonly logoUrl: string;
  readonly tokens: DesignTokens;
  readonly i18n: I18nConfig;

  /// Feature gates as data: tiles, routes and workflows are shown/hidden from
  /// this map — one config change personalizes every platform at runtime.
  readonly featureFlags: Record<string, boolean>;
  readonly version: string;

  constructor(init: {
    tenant: string;
    appName: string;
    tagline: string;
    logoUrl: string;
    tokens: DesignTokens;
    i18n: I18nConfig;
    featureFlags: Record<string, boolean>;
    version: string;
  }) {
    this.tenant = init.tenant;
    this.appName = init.appName;
    this.tagline = init.tagline;
    this.logoUrl = init.logoUrl;
    this.tokens = init.tokens;
    this.i18n = init.i18n;
    this.featureFlags = init.featureFlags;
    this.version = init.version;
  }

  flag(name: string, options: { orElse?: boolean } = {}): boolean {
    return this.featureFlags[name] ?? options.orElse ?? false;
  }

  static fromJson(json: JsonMap): BrandingConfig {
    const flags: Record<string, boolean> = {};
    for (const [key, value] of Object.entries(asOptionalMap(json['feature_flags']))) {
      flags[key] = value === true;
    }
    return new BrandingConfig({
      tenant: asOptionalString(json['tenant']) ?? '',
      appName: asOptionalString(json['app_name']) ?? 'SomaFoodTracking',
      tagline: asOptionalString(json['tagline']) ?? '',
      logoUrl: asOptionalString(json['logo_url']) ?? '',
      tokens: DesignTokens.fromJson(asOptionalMap(json['design_tokens'])),
      i18n: I18nConfig.fromJson(asOptionalMap(json['i18n'])),
      featureFlags: flags,
      version: asOptionalString(json['version']) ?? '',
    });
  }

  /// Offline/degradation default (SFT-04 §9 degradation rule): the app stays
  /// usable with neutral Soma branding when the API is unreachable.
  static defaults(): BrandingConfig {
    return BrandingConfig.fromJson({
      tenant: 'default',
      app_name: 'SomaFoodTracking',
      tagline: 'Farm to fork, verified',
      design_tokens: {
        primary: '#FF4D00',
        secondary: '#1F1F1F',
        accent: '#FF4D00',
        background: '#FAFAFA',
        surface: '#FFFFFF',
        text: '#121212',
        font_family: 'Inter',
        heading_font_family: 'Geist',
        dark: {
          background: '#0A0A0A',
          surface: '#121212',
          text: '#F5F5F5',
        },
      },
      i18n: { default_locale: 'en', supported_locales: ['en', 'es'] },
      feature_flags: {
        scan: true,
        journey: true,
        capture: true,
        recall: false,
        compliance: false,
        sustainability: false,
        trust: false,
        analytics_scans: false,
        cannabis_overlay: false,
      },
    });
  }
}
