// SPDX-License-Identifier: Apache-2.0
/// App shell — themes, locale and feature gating all come from the branding
/// document (personalization as data, ADR-SFT-005). Routes mirror the Dart
/// `app_router.dart` exactly.
import { useEffect, type ReactNode } from 'react';
import { BrowserRouter, Route, Routes, useParams } from 'react-router-dom';

import { CaptureScreen } from './features/capture/CaptureScreen';
import { HomeScreen } from './features/home/HomeScreen';
import { JourneyScreen } from './features/journey/JourneyScreen';
import { ScanScreen } from './features/scan/ScanScreen';
import {
  useBrandingState,
  useServices,
  useSystemPrefersDark,
  useThemeMode,
} from './state/app_state';
import { applyTheme, resolveBrightness, themeFor } from './theme/apply_theme';
import { Screen } from './ui/screen';
import { ToastProvider } from './ui/toast';

function JourneyRoute(): ReactNode {
  const { lotRef } = useParams<{ lotRef: string }>();
  return <JourneyScreen key={lotRef ?? ''} />;
}

function NotFoundScreen(): ReactNode {
  return (
    <Screen title="SomaFoodTracking">
      <p className="center-message">Page not found.</p>
    </Screen>
  );
}

export function App(): ReactNode {
  const services = useServices();
  const brandingState = useBrandingState();

  useEffect(() => {
    void services.branding.load();
    services.sync.start();
    return () => services.sync.stop();
  }, [services]);

  if (brandingState.status === 'loading') {
    return (
      <div className="screen">
        <div className="spinner" />
      </div>
    );
  }
  if (brandingState.status === 'error') {
    return (
      <div className="screen">
        <p className="center-message">Startup error: {String(brandingState.error)}</p>
      </div>
    );
  }
  return <ThemedApp />;
}

function ThemedApp(): ReactNode {
  const brandingState = useBrandingState();
  const mode = useThemeMode();
  const prefersDark = useSystemPrefersDark();
  const branding = brandingState.status === 'ready' ? brandingState.branding : null;
  const theme = branding === null ? null : themeFor(branding, resolveBrightness(mode, prefersDark));

  useEffect(() => {
    if (branding !== null && theme !== null) applyTheme(branding, theme);
  });

  if (branding === null || theme === null) return null;

  return (
    <ToastProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<HomeScreen />} />
          <Route path="/scan" element={<ScanScreen />} />
          <Route path="/capture" element={<CaptureScreen />} />
          {/* GS1 Digital Link style target: /01/{gtin}/10/{lot} → journey of {lot} */}
          <Route path="/journey/:lotRef" element={<JourneyRoute />} />
          <Route path="/01/:gtin/10/:lotRef" element={<JourneyRoute />} />
          <Route path="*" element={<NotFoundScreen />} />
        </Routes>
      </BrowserRouter>
    </ToastProvider>
  );
}
