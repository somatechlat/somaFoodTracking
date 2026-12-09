/**
 * Shared harness for the theme-parity suites (split across
 * `theme-parity.test.ts` and `theme-parity-components.test.ts` to stay under
 * the REQ-QUAL-04 650-line cap).
 *
 * happy-dom resolves `var()` for the element it is set on and honours
 * stylesheet custom properties, so the parity suites read tokens through the
 * real cascade instead of parsing CSS by hand.
 */
import { afterEach, beforeEach } from 'vitest'
import { readFileSync, readdirSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { dirname, join } from 'node:path'
import type { STheme } from '../src/types'

const here = dirname(fileURLToPath(import.meta.url))

/** Absolute path of `soma-ui/src`. */
export const SRC = join(here, '..', 'src')

/** Raw `tokens.css` source, injected into the document for cascade reads. */
export const TOKENS_CSS = readFileSync(join(SRC, 'tokens.css'), 'utf8')

export const THEMES: readonly STheme[] = ['dark', 'light'] as const

export function normalize(value: string): string {
  return value.trim().replace(/\s+/g, ' ')
}

/** Collects every custom property name declared anywhere in a stylesheet. */
export function declaredTokens(css: string): Set<string> {
  const names = new Set<string>()
  for (const match of css.matchAll(/(--[a-z0-9-]+)\s*:/g)) {
    names.add(match[1] ?? '')
  }
  return names
}

/** Collects every custom property name referenced via `var(--…)` or `var(--…,`. */
export function referencedTokens(css: string): Set<string> {
  const names = new Set<string>()
  for (const match of css.matchAll(/var\(\s*(--[a-z0-9-]+)/g)) {
    names.add(match[1] ?? '')
  }
  return names
}

export function tokenValue(name: string): string {
  return normalize(getComputedStyle(document.documentElement).getPropertyValue(name))
}

export function setTheme(theme: STheme): void {
  document.documentElement.setAttribute('data-theme', theme)
}

/**
 * Builds a detached probe element whose resolved color/background come from
 * the token. happy-dom resolves `var()` for the element it is set on, and
 * resolves a fresh element correctly per theme.
 */
export function probe(token: string, className = ''): { color: string; background: string } {
  const el = document.createElement('div')
  el.setAttribute('data-theme-probe', '')
  el.className = className
  el.style.color = `var(${token})`
  el.style.background = `var(${token})`
  document.body.appendChild(el)
  const style = getComputedStyle(el)
  return {
    color: normalize(style.color),
    background: normalize(style.backgroundColor),
  }
}

/** Reads a value that must come from the stylesheet, not from an inline style. */
export function styled(className: string): { color: string; background: string } {
  const el = document.createElement('div')
  el.setAttribute('data-theme-probe', '')
  el.className = className
  document.body.appendChild(el)
  const style = getComputedStyle(el)
  return {
    color: normalize(style.color),
    background: normalize(style.backgroundColor),
  }
}

export function cleanupProbes(): void {
  for (const el of Array.from(document.body.querySelectorAll('div[data-theme-probe]'))) {
    el.remove()
  }
}

/** Every stylesheet that contributes tokens or component styling. */
export function allStylesheets(): string {
  const componentStyles = readdirSync(join(SRC, 'components'))
    .filter((file) => file.endsWith('.vue'))
    .map((file) => readFileSync(join(SRC, 'components', file), 'utf8'))
    .map((source) => /<style[^>]*>([\s\S]*?)<\/style>/.exec(source)?.[1] ?? '')
    .join('\n')
  return [
    TOKENS_CSS,
    readFileSync(join(SRC, 'styles.css'), 'utf8'),
    componentStyles,
  ].join('\n')
}

/** The full source text of every component SFC, joined. */
export function componentSources(): string {
  return readdirSync(join(SRC, 'components'))
    .filter((file) => file.endsWith('.vue'))
    .map((file) => readFileSync(join(SRC, 'components', file), 'utf8'))
    .join('\n')
}

/** Component SFC file names. */
export function componentFiles(): string[] {
  return readdirSync(join(SRC, 'components')).filter((file) => file.endsWith('.vue'))
}

/** Reads the `<style>` block of a component SFC. */
export function componentStyle(file: string): string {
  const source = readFileSync(join(SRC, 'components', file), 'utf8')
  return /<style[^>]*>([\s\S]*?)<\/style>/.exec(source)?.[1] ?? ''
}

/**
 * Installs the shared fixture lifecycle: `tokens.css` in the document and the
 * dark theme active before each test, clean DOM afterwards.
 */
export function installThemeHarness(): void {
  beforeEach(() => {
    const style = document.createElement('style')
    style.id = 'theme-parity-tokens'
    style.textContent = TOKENS_CSS
    document.body.appendChild(style)
    setTheme('dark')
  })

  afterEach(() => {
    document.getElementById('theme-parity-tokens')?.remove()
    cleanupProbes()
    document.documentElement.removeAttribute('data-theme')
    document.body.innerHTML = ''
  })
}
