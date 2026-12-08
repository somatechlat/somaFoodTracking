// SPDX-License-Identifier: Apache-2.0
/// IndexedDB persistence for the offline outbox (the web substrate behind the
/// Dart SharedPreferences store) — same storage keys, same documents.
import { openDB, type IDBPDatabase } from 'idb';

interface SyncDbSchema {
  kv: {
    key: string;
    value: string;
  };
}

export interface SyncStorageOptions {
  /// Database name. Defaults to the app-wide database.
  dbName?: string;
}

export class SyncStorage {
  /// Storage keys — kept identical to the Dart store so previously persisted
  /// devices (and legacy payloads) migrate through the same redaction path.
  static readonly queueKey = 'soma_sync_queue_v1';
  static readonly deadLetterKey = 'soma_sync_dead_letter_v1';

  private readonly db: Promise<IDBPDatabase<SyncDbSchema>>;

  constructor(options: SyncStorageOptions = {}) {
    this.db = openDB<SyncDbSchema>(options.dbName ?? 'soma-sync', 1, {
      upgrade(database) {
        database.createObjectStore('kv');
      },
    });
  }

  async readRaw(key: string): Promise<string | null> {
    return (await (await this.db).get('kv', key)) ?? null;
  }

  async writeRaw(key: string, value: string): Promise<void> {
    await (await this.db).put('kv', value, key);
  }

  async removeRaw(key: string): Promise<void> {
    await (await this.db).delete('kv', key);
  }

  /// Every persisted value, verbatim — used to prove that sensitive KDE values
  /// never appear at rest.
  async readAllRaw(): Promise<string[]> {
    const values = await (await this.db).getAll('kv');
    return values.map((v) => String(v));
  }
}
