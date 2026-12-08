// SPDX-License-Identifier: Apache-2.0
/// Theme engine: maps the tenant design tokens (data) to app themes.
///
/// Soma brand system (yachaq.ai / somatech.dev): #FF4D00 accent, Inter/Geist,
/// dark-first with a first-class light theme. This is the personalization
/// mechanism of ADR-SFT-005 — the same tokens power every web build; nothing
/// about look & feel is compiled per platform or per tenant.
import type { BrandingConfig } from './branding_models';
import type { Color} from './color';
import { Colors } from './color';

export type Brightness = 'light' | 'dark';

export interface ColorScheme {
  readonly primary: Color;
  readonly secondary: Color;
  readonly tertiary: Color;
  readonly surface: Color;
}

export interface ThemeTextStyle {
  readonly fontFamily: string;
  readonly fontSize: number;
  readonly fontWeight: number;
  readonly color: Color;
}

export interface Theme {
  readonly brightness: Brightness;
  readonly colorScheme: ColorScheme;
  readonly scaffoldBackgroundColor: Color;
  readonly fontFamily: string;
  readonly textTheme: {
    readonly bodyColor: Color;
    readonly displayColor: Color;
    readonly fontFamily: string;
  };
  readonly appBarTheme: {
    readonly backgroundColor: Color;
    readonly foregroundColor: Color;
    readonly elevation: number;
    readonly titleTextStyle: ThemeTextStyle;
  };
  readonly floatingActionButtonTheme: {
    readonly backgroundColor: Color;
    readonly foregroundColor: Color;
  };
  readonly filledButtonTheme: {
    readonly backgroundColor: Color;
    readonly foregroundColor: Color;
    readonly borderRadius: number;
  };
  readonly cardTheme: {
    readonly elevation: number;
    readonly borderRadius: number;
    readonly sideColor: Color;
    readonly color: Color;
  };
  readonly chipTheme: {
    readonly sideColor: Color;
  };
}

export class ThemeEngine {
  static light(branding: BrandingConfig): Theme {
    return ThemeEngine.build(branding, 'light');
  }

  static dark(branding: BrandingConfig): Theme {
    return ThemeEngine.build(branding, 'dark');
  }

  private static build(branding: BrandingConfig, brightness: Brightness): Theme {
    const t = branding.tokens;
    const isDark = brightness === 'dark';
    const scheme: ColorScheme = {
      primary: t.primaryColor,
      secondary: t.secondaryColor,
      tertiary: t.accentColor,
      surface: isDark ? t.darkSurfaceColor : t.surfaceColor,
    };
    const textOrDark = isDark ? t.darkTextColor : t.textColor;
    return {
      brightness,
      colorScheme: scheme,
      scaffoldBackgroundColor: isDark ? t.darkBackgroundColor : t.backgroundColor,
      fontFamily: t.fontFamily,
      textTheme: {
        bodyColor: textOrDark,
        displayColor: textOrDark,
        fontFamily: t.fontFamily,
      },
      appBarTheme: {
        backgroundColor: isDark ? t.darkSurfaceColor : t.primaryColor,
        foregroundColor: isDark ? t.darkTextColor : Colors.white,
        elevation: 0,
        titleTextStyle: {
          fontFamily: t.headingFontFamily,
          fontSize: 19,
          fontWeight: 700,
          color: isDark ? t.darkTextColor : Colors.white,
        },
      },
      floatingActionButtonTheme: {
        backgroundColor: scheme.tertiary,
        foregroundColor: Colors.white,
      },
      filledButtonTheme: {
        backgroundColor: scheme.primary,
        foregroundColor: Colors.white,
        borderRadius: 12,
      },
      cardTheme: {
        elevation: 0,
        borderRadius: 16,
        sideColor: isDark ? Colors.white12 : Colors.black12,
        color: isDark ? t.darkSurfaceColor : t.surfaceColor,
      },
      chipTheme: {
        sideColor: isDark ? Colors.white12 : Colors.black12,
      },
    };
  }

  /// The same tokens expressed as CSS custom properties, for server-rendered
  /// portal pages — one personalization source, two renderers (light + dark).
  static cssVariables(branding: BrandingConfig): Record<string, string> {
    const t = branding.tokens;
    return {
      '--soma-primary': t.primary,
      '--soma-secondary': t.secondary,
      '--soma-accent': t.accent,
      '--soma-background': t.background,
      '--soma-surface': t.surface,
      '--soma-text': t.text,
      '--soma-font-family': t.fontFamily,
      '--soma-font-heading': t.headingFontFamily,
      '--soma-dark-background': t.darkBackground,
      '--soma-dark-surface': t.darkSurface,
      '--soma-dark-text': t.darkText,
    };
  }
}
