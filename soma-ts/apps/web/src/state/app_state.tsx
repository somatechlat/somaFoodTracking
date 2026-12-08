// SPDX-License-Identifier: Apache-2.0
/// React bindings over the app services (useSyncExternalStore = the Riverpod
/// `ref.watch` equivalent).
import {
  createContext,
  useContext,
  useEffect,
  useMemo,
  useState,
  useSyncExternalStore,
  type ReactNode,
} from 'react';
import type { BrandingState, ThemeMode } from '@soma/branding';

import type { AppServices } from './app_services';

const ServicesContext = createContext<AppServices | null>(null);

export function ServicesProvider({
  services,
  children,
}: {
  services: AppServices;
  children: ReactNode;
}): ReactNode {
  return <ServicesContext.Provider value={services}>{children}</ServicesContext.Provider>;
}

export function useServices(): AppServices {
  const services = useContext(ServicesContext);
  if (!services) throw new Error('ServicesProvider missing');
  return services;
}

export function useBrandingState(): BrandingState {
  const services = useServices();
  const subscribe = useMemo(
    () => (listener: () => void) => services.branding.subscribe(listener),
    [services],
  );
  return useSyncExternalStore(subscribe, () => services.branding.state);
}

export function useThemeMode(): ThemeMode {
  const services = useServices();
  const subscribe = useMemo(
    () => (listener: () => void) => services.themeMode.subscribe(listener),
    [services],
  );
  return useSyncExternalStore(subscribe, () => services.themeMode.mode);
}

/// The OS-level preference behind `ThemeMode.system`.
export function useSystemPrefersDark(): boolean {
  const [prefersDark, setPrefersDark] = useState(
    () => globalThis.matchMedia?.('(prefers-color-scheme: dark)').matches ?? true,
  );
  useEffect(() => {
    const query = globalThis.matchMedia?.('(prefers-color-scheme: dark)');
    if (!query) return;
    const onChange = (event: MediaQueryListEvent): void => setPrefersDark(event.matches);
    query.addEventListener('change', onChange);
    return () => query.removeEventListener('change', onChange);
  }, []);
  return prefersDark;
}
