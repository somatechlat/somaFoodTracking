// SPDX-License-Identifier: Apache-2.0
/// Offline outbox — bounded, redacted, FIFO with dead-lettering on IndexedDB.
export { nextRetryDelayMs, type BackoffOptions } from './backoff';
export { SyncStorage, type SyncStorageOptions } from './storage';
export {
  DeadLetterEntry,
  QueuedEvent,
  SyncQueue,
  redactEnvelope,
  sensitiveKdeKeys,
  type Envelope,
  type QueuedEventJson,
  type SyncQueueOptions,
} from './sync_queue';
