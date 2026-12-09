#!/usr/bin/env node
/**
 * i18n catalog parity check (SFT-38 §3) — `npm run i18n:check`.
 *
 * Fails (exit 1) when a key exists in one locale catalog but not the other, or
 * when any value is empty/whitespace, so no screen ships half-translated.
 */
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const catalogDir = join(dirname(fileURLToPath(import.meta.url)), "..", "src", "i18n");

function flatten(prefix, value, out) {
  if (value !== null && typeof value === "object") {
    for (const [key, child] of Object.entries(value)) {
      flatten(prefix ? `${prefix}.${key}` : key, child, out);
    }
    return out;
  }
  out.set(prefix, value);
  return out;
}

const catalogs = {};
for (const locale of ["en", "es"]) {
  const raw = readFileSync(join(catalogDir, `${locale}.json`), "utf8");
  catalogs[locale] = flatten("", JSON.parse(raw), new Map());
}

const problems = [];
for (const key of catalogs.en.keys()) {
  if (!catalogs.es.has(key)) problems.push(`missing in es.json: ${key}`);
}
for (const key of catalogs.es.keys()) {
  if (!catalogs.en.has(key)) problems.push(`missing in en.json: ${key}`);
}
for (const [locale, catalog] of Object.entries(catalogs)) {
  for (const [key, value] of catalog) {
    if (typeof value !== "string" || value.trim() === "") {
      problems.push(`empty value in ${locale}.json: ${key}`);
    }
  }
}

if (problems.length > 0) {
  console.error(`i18n:check failed (${problems.length} problem(s)):`);
  for (const problem of problems) console.error(`  - ${problem}`);
  process.exit(1);
}
console.log(`i18n:check OK — ${catalogs.en.size} keys per locale`);
