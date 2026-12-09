/**
 * Theme parity — token matrix and content-context scopes (SFT-38 §2.1
 * "Visual language — normative" + §2.2 "Brand tokens — AUTHORITATIVE").
 *
 * "Both dark and light themes must be perfect" is the acceptance criterion,
 * so the parity proof runs in three layers (split across two files under the
 * REQ-QUAL-04 650-line cap):
 *
 *  1. TOKEN MATRIX (this file) — every theme-scoped token is read through the
 *     real cascade (`getComputedStyle` on <html>) under `data-theme="dark"`
 *     and `data-theme="light"` and checked against the normative values.
 *  2. CONTENT-CONTEXT SCOPES (this file) — the cream data card, the panel
 *     card and the dark hero are checked to keep their own text/background
 *     context in *both* themes (the signature light-on-dark contrast).
 *  3. COMPONENTS (`theme-parity-components.test.ts`) — every component's
 *     stylesheet is checked to reference only tokens that actually exist,
 *     and every component is mounted in both themes to prove identical,
 *     complete rendering (DOM + ARIA).
 */
import { describe, expect, it } from 'vitest'
import {
  TOKENS_CSS,
  THEMES,
  declaredTokens,
  installThemeHarness,
  normalize,
  probe,
  setTheme,
  styled,
  cleanupProbes,
  tokenValue,
} from './theme-parity.helpers'

installThemeHarness()

/* ------------------------------------------------- 1. token matrix, both themes */

describe('theme parity — brand tokens (§2.2, AUTHORITATIVE)', () => {
  it('keeps the brand identity identical in both themes', () => {
    for (const theme of THEMES) {
      setTheme(theme)
      expect(tokenValue('--sft-accent'), theme).toBe('#ff4d00')
      expect(tokenValue('--sft-accent-gradient'), theme).toBe(
        'linear-gradient(135deg, #ff6a2a, #ff3d00)',
      )
      expect(tokenValue('--sft-ink'), theme).toBe('#050505')
      expect(tokenValue('--sft-accent-fg'), theme).toBe('#ffffff')
    }
  })

  it('uses the normative brand-glow shadow per theme', () => {
    setTheme('dark')
    expect(tokenValue('--sft-shadow-glow')).toBe('0 18px 40px rgba(255, 77, 0, 0.18)')
    setTheme('light')
    expect(tokenValue('--sft-shadow-glow')).toBe('0 18px 40px rgba(255, 77, 0, 0.12)')
  })

  it('uses the normative type stack: Geist display, Inter body, JetBrains Mono data', () => {
    for (const theme of THEMES) {
      setTheme(theme)
      expect(tokenValue('--sft-font-display'), theme).toContain('Geist')
      expect(tokenValue('--sft-font-sans'), theme).toContain('Inter Variable')
      expect(tokenValue('--sft-font-mono'), theme).toContain('JetBrains Mono Variable')
    }
  })

  it('uses the normative hero type scale (900 / -0.06em / 0.85)', () => {
    for (const theme of THEMES) {
      setTheme(theme)
      expect(tokenValue('--sft-weight-black'), theme).toBe('900')
      expect(tokenValue('--sft-tracking-hero'), theme).toBe('-0.06em')
      expect(tokenValue('--sft-leading-hero'), theme).toBe('0.85')
    }
  })
})

describe('theme parity — surfaces per theme (§2.1/§2.2)', () => {
  it('renders the dark canvas, chrome, cards and panel as specified', () => {
    setTheme('dark')
    expect(tokenValue('--sft-canvas')).toBe('#050505')
    expect(tokenValue('--sft-chrome')).toBe('#141416')
    expect(tokenValue('--sft-chrome-border')).toBe('rgba(255, 255, 255, 0.07)')
    expect(tokenValue('--sft-card')).toBe('#f5f5f5')
    expect(tokenValue('--sft-panel')).toBe('#121212')
    expect(tokenValue('--sft-shadow-card')).toBe('0 20px 50px rgba(0, 0, 0, 0.45)')
  })

  it('renders the light canvas, chrome, cards and panel as specified', () => {
    setTheme('light')
    expect(tokenValue('--sft-canvas')).toBe('#f5f4f1')
    expect(tokenValue('--sft-chrome')).toBe('#ffffff')
    expect(tokenValue('--sft-chrome-border')).toBe('rgba(0, 0, 0, 0.06)')
    expect(tokenValue('--sft-card')).toBe('#f5f5f5')
    expect(tokenValue('--sft-shadow-card')).toBe('0 8px 24px rgba(20, 20, 25, 0.08)')
  })

  it('flips the page text/border context with the theme', () => {
    setTheme('dark')
    expect(probe('--sft-text').color).toBe('#fafaf7')
    expect(probe('--sft-border').background).toBe('rgba(255, 255, 255, 0.08)')
    cleanupProbes()

    setTheme('light')
    expect(probe('--sft-text').color).toBe('#050505')
    expect(probe('--sft-border').background).toBe('rgba(0, 0, 0, 0.05)')
    cleanupProbes()
  })

  it('resolves every declared token in both themes', () => {
    const declared = declaredTokens(TOKENS_CSS)
    expect(declared.size).toBeGreaterThan(80)
    for (const theme of THEMES) {
      setTheme(theme)
      for (const name of declared) {
        const value = getComputedStyle(document.documentElement).getPropertyValue(name)
        // Every token must resolve to *something* in every theme; empty means
        // a component could render unstyled in one of the two themes.
        expect(value.trim(), `${name} in ${theme}`).not.toBe('')
      }
    }
  })
})

/* ------------------------------------ 2. content-context scopes in both themes */

describe('theme parity — content-context scopes', () => {
  it('keeps the data card light with ink text in both themes (signature contrast)', () => {
    for (const theme of THEMES) {
      setTheme(theme)
      const card = probe('--sft-text', 's-card')
      expect(card.color, theme).toBe('#050505')
      cleanupProbes()
    }
  })

  it('keeps the dark hero dark with cream text in both themes', () => {
    for (const theme of THEMES) {
      setTheme(theme)
      const hero = probe('--sft-text', 's-surface-dark')
      expect(hero.color, theme).toBe('#fafaf7')
      cleanupProbes()
    }
  })

  it('adapts the panel card context to the theme', () => {
    setTheme('dark')
    const darkPanel = probe('--sft-text', 's-card s-card--panel')
    expect(darkPanel.color).toBe('#fafaf7')
    // The panel background comes from the card rule, not from an inline style.
    expect(styled('s-card s-card--panel').background).toBe('#121212')
    cleanupProbes()

    setTheme('light')
    const lightPanel = probe('--sft-text', 's-card s-card--panel')
    expect(lightPanel.color).toBe('#050505')
    expect(styled('s-card s-card--panel').background).toBe('#e8e8e6')
    cleanupProbes()
  })

  it('propagates the card context to nested content (auto-adapting components)', () => {
    for (const theme of THEMES) {
      setTheme(theme)
      const card = document.createElement('div')
      card.className = 's-card'
      document.body.appendChild(card)
      const inner = document.createElement('span')
      inner.style.color = 'var(--sft-text)'
      inner.style.borderColor = 'var(--sft-border)'
      card.appendChild(inner)
      const style = getComputedStyle(inner)
      expect(normalize(style.color), theme).toBe('#050505')
      expect(normalize(style.borderTopColor), theme).toBe('rgba(0, 0, 0, 0.05)')
      cleanupProbes()
    }
  })
})
