import { execFileSync } from 'node:child_process'
import { mkdtempSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join, resolve } from 'node:path'
import { afterAll, describe, expect, it } from 'vitest'

// Vitest runs this suite with the soma-ui package as cwd (see package.json scripts).
const scriptPath = resolve(process.cwd(), 'scripts', 'i18n-check.mjs')

interface ParityResult {
  ok: boolean
  missingInEs: string[]
  extraInEs: string[]
  emptyInEn: string[]
  emptyInEs: string[]
}

interface ParityModule {
  flattenKeys: (messages: Record<string, unknown>, prefix?: string) => string[]
  checkParity: (en: Record<string, unknown>, es: Record<string, unknown>) => ParityResult
}

function runCli(args: string[]): { status: number; stdout: string; stderr: string } {
  try {
    const stdout = execFileSync(process.execPath, [scriptPath, ...args], { encoding: 'utf8' })
    return { status: 0, stdout, stderr: '' }
  } catch (error) {
    const failure = error as { status?: number; stdout?: string; stderr?: string }
    return {
      status: failure.status ?? -1,
      stdout: failure.stdout ?? '',
      stderr: failure.stderr ?? '',
    }
  }
}

const tempDirs: string[] = []

function writeCatalogs(en: Record<string, unknown>, es: Record<string, unknown>): [string, string] {
  const dir = mkdtempSync(join(tmpdir(), 'soma-ui-i18n-'))
  tempDirs.push(dir)
  const enPath = join(dir, 'en.json')
  const esPath = join(dir, 'es.json')
  writeFileSync(enPath, JSON.stringify(en))
  writeFileSync(esPath, JSON.stringify(es))
  return [enPath, esPath]
}

afterAll(() => {
  for (const dir of tempDirs) rmSync(dir, { recursive: true, force: true })
})

describe('i18n parity script (scripts/i18n-check.mjs)', () => {
  it('passes on the shipped catalogs and reports the key count', () => {
    const result = runCli([])
    expect(result.status).toBe(0)
    expect(result.stdout).toMatch(/i18n parity OK: \d+ keys/)
  })

  it('fails with exit code 1 and names keys missing in es.json', () => {
    const [enPath, esPath] = writeCatalogs({ a: 'A', b: 'B' }, { a: 'A' })
    const result = runCli([enPath, esPath])
    expect(result.status).toBe(1)
    expect(result.stderr).toContain('missing in es.json')
    expect(result.stderr).toContain('- b')
  })

  it('fails with exit code 1 and names keys extra in es.json', () => {
    const [enPath, esPath] = writeCatalogs({ a: 'A' }, { a: 'A', ghost: 'G' })
    const result = runCli([enPath, esPath])
    expect(result.status).toBe(1)
    expect(result.stderr).toContain('extra in es.json')
    expect(result.stderr).toContain('- ghost')
  })

  it('fails when a value is empty or missing text', () => {
    const [enPath, esPath] = writeCatalogs({ a: 'A' }, { a: '   ' })
    const result = runCli([enPath, esPath])
    expect(result.status).toBe(1)
    expect(result.stderr).toContain('empty in es.json')
    expect(result.stderr).toContain('- a')
  })

  it('fails when a key is missing from en.json', () => {
    const [enPath, esPath] = writeCatalogs({ a: 'A' }, { a: 'A', b: 'B' })
    const result = runCli([enPath, esPath])
    expect(result.status).toBe(1)
    expect(result.stderr).toContain('extra in es.json')
    expect(result.stderr).toContain('- b')
  })

  it('detects missing keys inside nested message objects', async () => {
    const mod = (await import(scriptPath)) as unknown as ParityModule
    const result = mod.checkParity(
      { combobox: { empty: 'No results' }, clear: 'Clear' },
      { combobox: { empty: 'Sin resultados' } },
    )
    expect(result.ok).toBe(false)
    expect(result.missingInEs).toEqual(['clear'])
    expect(mod.flattenKeys({ a: { b: 'x' }, c: 'y' })).toEqual(['a.b', 'c'])
  })
})
