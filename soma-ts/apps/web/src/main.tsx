// SPDX-License-Identifier: Apache-2.0
/// SomaFoodTracking client entry point (web PWA).
///
/// Personalization (branding, tokens, feature flags) is fetched as data from
/// SomaCommon API: `GET /api/v1/config/branding` — never compiled in.
import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';

import { App } from './app';
import { AppServices } from './state/app_services';
import { ServicesProvider } from './state/app_state';
import './styles.css';

const container = document.getElementById('root');
if (!container) throw new Error('#root missing from index.html');

createRoot(container).render(
  <StrictMode>
    <ServicesProvider services={new AppServices()}>
      <App />
    </ServicesProvider>
  </StrictMode>,
);
