// SPDX-License-Identifier: Apache-2.0
/// Theme mode controller — persisted light/dark/system toggle.
///
/// The Soma UI ships dark-first with a first-class light theme; the user's
/// choice persists locally per device (visual preference is device state, not
/// tenant personalization).

export type ThemeMode = 'light' | 'dark' | 'system';

const storageKey = 'soma_theme_mode';

/// Minimal persistent string store (SharedPreferences on Dart; localStorage
/// on the web). Injectable so tests can supply a fixture.
export interface StringStore {
  getItem(key: string): string | null;
  setItem(key: string, value: string): void | Promise<void>;
}

function defaultStringStore(): StringStore {
  const store = globalThis.localStorage;
  if (!store) throw new Error('localStorage is required for theme persistence');
  return store;
}

type Listener = () => void;

export class ThemeModeController {
  private current: ThemeMode = 'dark'; // Soma default: dark-first
  private readonly listeners = new Set<Listener>();
  private readonly storage: StringStore;

  constructor(storage?: StringStore) {
    this.storage = storage ?? defaultStringStore();
    void this.load();
  }

  get mode(): ThemeMode {
    return this.current;
  }

  subscribe(listener: Listener): () => void {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  }

  async load(): Promise<void> {
    const saved = this.storage.getItem(storageKey);
    this.set(
      saved === 'light' || saved === 'dark' || saved === 'system' ? saved : 'dark',
    );
  }

  async setMode(mode: ThemeMode): Promise<void> {
    this.set(mode);
    await this.storage.setItem(storageKey, mode);
  }

  /// Cycle: dark → light → system.
  async cycle(): Promise<void> {
    await this.setMode(
      this.current === 'dark' ? 'light' : this.current === 'light' ? 'system' : 'dark',
    );
  }

  private set(mode: ThemeMode): void {
    if (this.current === mode) return;
    this.current = mode;
    for (const listener of [...this.listeners]) listener();
  }
}
