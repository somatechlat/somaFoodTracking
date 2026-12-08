// SPDX-License-Identifier: Apache-2.0
/// Build-time configuration — the web twin of the Dart `--dart-define` values
/// (`SOMA_API_BASE`, `SOMA_TENANT`).

export const apiBase: string =
  (import.meta.env.VITE_SOMA_API_BASE as string | undefined) ?? 'http://localhost:8000/api/v1';

export const initialTenant: string =
  (import.meta.env.VITE_SOMA_TENANT as string | undefined) ?? 'default';
