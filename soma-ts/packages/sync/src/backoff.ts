// SPDX-License-Identifier: Apache-2.0
/// Exponential backoff for transient sync failures: the outbox keeps FIFO and
/// the flush scheduler spaces retries so a flaky link is not hammered.
export interface BackoffOptions {
  baseMs?: number;
  maxMs?: number;

  /// Jitter source in [0, 1) — injectable for deterministic tests.
  random?: () => number;
}

/// Delay before retry number [consecutiveFailures] (1-based). The first retry
/// waits `baseMs`, doubling per failure up to `maxMs`, with ±20% jitter so
/// several devices do not retry in lockstep.
export function nextRetryDelayMs(consecutiveFailures: number, options: BackoffOptions = {}): number {
  const baseMs = options.baseMs ?? 2_000;
  const maxMs = options.maxMs ?? 300_000;
  const random = options.random ?? Math.random;
  if (consecutiveFailures <= 0) return 0;
  const exponential = Math.min(maxMs, baseMs * 2 ** (consecutiveFailures - 1));
  const jittered = exponential * (0.8 + 0.4 * random());
  return Math.round(Math.min(maxMs, jittered));
}
