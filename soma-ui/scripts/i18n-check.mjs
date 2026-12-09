#!/usr/bin/env node
/**
 * soma-ui i18n catalog parity check (SFT-38 §3).
 *
 * Fails (exit 1) when keys are missing, extra, or empty in either locale
 * catalog, so "npm run i18n:check" can gate the build.
 *
 * Usage:
 *   node scripts/i18n-check.mjs                # checks the shipped catalogs
 *   node scripts/i18n-check.mjs <en.json> <es.json>
 */
import { realpathSync } from 'node:fs'
import { readFile } from 'node:fs/promises'
import { fileURLToPath } from 'node:url'
import { dirname, join, resolve } from 'node:path'

const here = dirname(fileURLToPath(import.meta.url))
const DEFAULT_EN = join(here, '..', 'src', 'i18n', 'en.json')
const DEFAULT_ES = join(here, '..', 'src', 'i18n', 'es.json')

/** Flatten nested message objects into sorted dot-separated keys. */
export function flattenKeys(messages, prefix = '') {
  const keys = []
  for (const [name, value] of Object.entries(messages)) {
    const key = prefix ? `${prefix}.${name}` : name
    if (value !== null && typeof value === 'object' && !Array.isArray(value)) {
      keys.push(...flattenKeys(value, key))
    } else {
      keys.push(key)
    }
  }
  return keys.sort()
}

function findEmpty(messages, prefix = '') {
  const empties = []
  for (const [name, value] of Object.entries(messages)) {
    const key = prefix ? `${prefix}.${name}` : name
    if (value !== null && typeof value === 'object' && !Array.isArray(value)) {
      empties.push(...findEmpty(value, key))
    } else if (typeof value !== 'string' || value.trim() === '') {
      empties.push(key)
    }
  }
  return empties.sort()
}

/**
 * Compare an English and a Spanish catalog.
 * Returns { ok, missingInEs, extraInEs, emptyInEn, emptyInEs } with sorted lists.
 */
export function checkParity(en, es) {
  const enKeys = flattenKeys(en)
  const esKeys = flattenKeys(es)
  const enSet = new Set(enKeys)
  const esSet = new Set(esKeys)
  const missingInEs = enKeys.filter((key) => !esSet.has(key))
  const extraInEs = esKeys.filter((key) => !enSet.has(key))
  const emptyInEn = findEmpty(en)
  const emptyInEs = findEmpty(es)
  const ok =
    missingInEs.length === 0 &&
    extraInEs.length === 0 &&
    emptyInEn.length === 0 &&
    emptyInEs.length === 0
  return { ok, missingInEs, extraInEs, emptyInEn, emptyInEs }
}

function reportList(label, keys) {
  if (keys.length === 0) return
  console.error(`  ${label}:`)
  for (const key of keys) console.error(`    - ${key}`)
}

async function main() {
  const [enPath = DEFAULT_EN, esPath = DEFAULT_ES] = process.argv.slice(2)
  const en = JSON.parse(await readFile(resolve(enPath), 'utf8'))
  const es = JSON.parse(await readFile(resolve(esPath), 'utf8'))
  const result = checkParity(en, es)

  if (result.ok) {
    const count = flattenKeys(en).length
    console.log(`i18n parity OK: ${count} keys in en and es.`)
    return
  }

  console.error('i18n parity FAILED:')
  reportList('missing in es.json', result.missingInEs)
  reportList('extra in es.json', result.extraInEs)
  reportList('empty in en.json', result.emptyInEn)
  reportList('empty in es.json', result.emptyInEs)
  process.exitCode = 1
}

if (process.argv[1] && realpathSync(process.argv[1]) === realpathSync(fileURLToPath(import.meta.url))) {
  await main()
}
