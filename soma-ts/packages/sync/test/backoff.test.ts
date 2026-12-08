// SPDX-License-Identifier: Apache-2.0
/// Retry/backoff for transient sync failures.
import { describe, expect, it } from 'vitest';

import { nextRetryDelayMs } from '../src/backoff';

describe('backoff', () => {
  const steady = { random: () => 0.5 }; // midpoint of the jitter window

  it('no failure means no delay', () => {
    expect(nextRetryDelayMs(0, steady)).toBe(0);
  });

  it('doubles the delay per consecutive failure', () => {
    expect(nextRetryDelayMs(1, steady)).toBe(2_000);
    expect(nextRetryDelayMs(2, steady)).toBe(4_000);
    expect(nextRetryDelayMs(5, steady)).toBe(32_000);
  });

  it('is capped at maxMs however long the outage', () => {
    expect(nextRetryDelayMs(20, steady)).toBe(300_000);
    expect(nextRetryDelayMs(100, steady)).toBe(300_000);
  });

  it('applies ±20% jitter so devices do not retry in lockstep', () => {
    expect(nextRetryDelayMs(1, { random: () => 0 })).toBe(1_600);
    expect(nextRetryDelayMs(1, { random: () => 1 })).toBe(2_400);
  });
});
