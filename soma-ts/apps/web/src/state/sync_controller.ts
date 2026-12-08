// SPDX-License-Identifier: Apache-2.0
/// Automatic outbox flushing: the capture screen promises "will sync
/// automatically", so the app flushes on start, on reconnection and on a
/// jittered exponential backoff while entries remain queued.
import type { ApiClient } from '@soma/api-client';
import type { SyncQueue} from '@soma/sync';
import { nextRetryDelayMs } from '@soma/sync';

export class SyncController {
  private consecutiveFailures = 0;
  private timer: ReturnType<typeof setTimeout> | null = null;
  private running = false;
  private started = false;
  private readonly cleanups: (() => void)[] = [];

  constructor(
    private readonly queueProvider: () => Promise<SyncQueue>,
    private readonly clientProvider: () => ApiClient,
  ) {}

  start(): void {
    if (this.started) return;
    this.started = true;
    const onOnline = (): void => void this.flushNow();
    globalThis.addEventListener('online', onOnline);
    this.cleanups.push(() => globalThis.removeEventListener('online', onOnline));
    void this.flushNow();
  }

  stop(): void {
    this.clearTimer();
    for (const cleanup of this.cleanups.splice(0)) cleanup();
    this.started = false;
  }

  /// Flush now (also called after a capture enqueue). Safe to call any time.
  async flushNow(): Promise<void> {
    if (this.running) return;
    this.running = true;
    this.clearTimer();
    try {
      const queue = await this.queueProvider();
      await queue.flush(this.clientProvider());
      const remaining = (await queue.pending()).length;
      if (remaining === 0) {
        this.consecutiveFailures = 0;
      } else {
        // Transient failure kept entries at the head — retry with backoff so
        // order is preserved and a flaky link is not hammered.
        this.consecutiveFailures++;
        this.scheduleRetry();
      }
    } catch {
      this.consecutiveFailures++;
      this.scheduleRetry();
    } finally {
      this.running = false;
    }
  }

  private scheduleRetry(): void {
    this.clearTimer();
    this.timer = setTimeout(() => {
      this.timer = null;
      void this.flushNow();
    }, nextRetryDelayMs(this.consecutiveFailures));
  }

  private clearTimer(): void {
    if (this.timer !== null) {
      clearTimeout(this.timer);
      this.timer = null;
    }
  }
}
