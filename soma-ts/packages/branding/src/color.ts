// SPDX-License-Identifier: Apache-2.0
/// Color value — ARGB, mirroring Flutter's `Color` so token parsing and the
/// theme parity tests compare identical numbers.

export class Color {
  constructor(readonly value: number) {
    if (!Number.isInteger(value) || value < 0 || value > 0xffffffff) {
      throw new TypeError(`invalid color value: ${value}`);
    }
  }

  /// `#rrggbb` (alpha dropped — CSS consumers use [toCss]).
  toHex(): string {
    return `#${(this.value & 0xffffff).toString(16).padStart(6, '0')}`;
  }

  /// CSS color: `#rrggbb`, or `rgba(...)` when the alpha channel is partial.
  toCss(): string {
    const alpha = (this.value >>> 24) & 0xff;
    const red = (this.value >>> 16) & 0xff;
    const green = (this.value >>> 8) & 0xff;
    const blue = this.value & 0xff;
    if (alpha === 0xff) return this.toHex();
    return `rgba(${red}, ${green}, ${blue}, ${+(alpha / 0xff).toFixed(3)})`;
  }
}

/// Parses `#RRGGBB` (opaque) or `#AARRGGBB` hex strings — same rules as the
/// Dart design-token parser.
export function colorFromHex(value: string): Color {
  const v = value.startsWith('#') ? value.slice(1) : value;
  const full = v.length === 6 ? `ff${v}` : v;
  const parsed = Number.parseInt(full, 16);
  if (!/^[0-9a-fA-F]+$/.test(full) || Number.isNaN(parsed)) {
    throw new TypeError(`invalid hex color: ${value}`);
  }
  return new Color(parsed >>> 0);
}

/// Material palette constants used by the theme engine.
export const Colors = {
  white: new Color(0xffffffff),
  black12: new Color(0x1f000000),
  white12: new Color(0x1fffffff),
} as const;
