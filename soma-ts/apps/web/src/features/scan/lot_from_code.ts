// SPDX-License-Identifier: Apache-2.0
/// Extract the lot reference from a scanned code (GS1 Digital Link or plain) —
/// the exact rules of the Dart `ScanScreen.lotFromCode`.
export function lotFromCode(code: string): string | null {
  const digitalLink = /\/10\/([^/?\s]+)/.exec(code);
  if (digitalLink !== null) return digitalLink[1];
  const lotParam = /[?&]lot=([^&\s]+)/.exec(code);
  if (lotParam !== null) return decodeURIComponent(lotParam[1]);
  if (code.trim() !== '' && !code.includes('://') && code.length <= 64) {
    return code.trim(); // plain lot code
  }
  return null;
}
