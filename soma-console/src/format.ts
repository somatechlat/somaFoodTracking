import type { AppLocale } from "./types";

/**
 * Number/date formatting through `Intl` (SFT-38 §3) — never hand-rolled
 * separators or hardcoded date orders.
 */
export function formatNumber(locale: AppLocale, value: number): string {
  return new Intl.NumberFormat(locale).format(value);
}

export function formatDate(locale: AppLocale, iso: string): string {
  if (!iso) return "";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "";
  return new Intl.DateTimeFormat(locale, { dateStyle: "medium" }).format(date);
}
