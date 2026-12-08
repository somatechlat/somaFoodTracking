// SPDX-License-Identifier: Apache-2.0
/// Role-based home: every tile is gated by tenant feature flags (data), so one
/// build serves every tenant and platform variant (ADR-SFT-005).
import type { ReactNode } from 'react';
import {
  BadgeCheck,
  ChartNoAxesCombined,
  Handshake,
  Leaf,
  Megaphone,
  Moon,
  QrCode,
  Route,
  Sun,
  SunMoon,
  type LucideIcon,
} from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import type { ThemeMode } from '@soma/branding';

import { useBrandingState, useServices, useThemeMode } from '../../state/app_state';
import { Screen } from '../../ui/screen';

interface Tile {
  flag: string;
  label: string;
  icon: LucideIcon;
  route: string;
}

const tiles: Tile[] = [
  { flag: 'scan', label: 'Scan QR', icon: QrCode, route: '/scan' },
  { flag: 'journey', label: 'Product journey', icon: Route, route: '/journey/latest' },
  { flag: 'capture', label: 'Capture event', icon: ChartNoAxesCombined, route: '/capture' },
  { flag: 'recall', label: 'Recalls', icon: Megaphone, route: '/recall' },
  { flag: 'compliance', label: 'Compliance', icon: BadgeCheck, route: '/compliance' },
  { flag: 'sustainability', label: 'Sustainability', icon: Leaf, route: '/sustainability' },
  { flag: 'trust', label: 'Vendor trust', icon: Handshake, route: '/trust' },
];

const modeIcons: Record<ThemeMode, LucideIcon> = {
  dark: Moon,
  light: Sun,
  system: SunMoon,
};

export function HomeScreen(): ReactNode {
  const brandingState = useBrandingState();
  const navigate = useNavigate();
  if (brandingState.status !== 'ready') return <div className="spinner" />;
  const branding = brandingState.branding;

  return (
    <Screen
      title={branding.appName}
      actions={
        <>
          <ThemeToggle />
          {branding.logoUrl !== '' ? <img src={branding.logoUrl} alt="" height={28} /> : null}
        </>
      }
    >
      {branding.tagline !== '' ? <p className="tagline">{branding.tagline}</p> : null}
      <div className="tile-wrap">
        {tiles
          .filter((tile) => branding.flag(tile.flag))
          .map((tile) => (
            <button
              key={tile.route}
              type="button"
              className="tile"
              onClick={() => navigate(tile.route, { replace: true })}
            >
              <tile.icon size={32} aria-hidden />
              <span>{tile.label}</span>
            </button>
          ))}
      </div>
    </Screen>
  );
}

function ThemeToggle(): ReactNode {
  const mode = useThemeMode();
  const services = useServices();
  const Icon = modeIcons[mode];
  return (
    <button
      type="button"
      className="icon-button"
      title={`Theme: ${mode} (tap to switch)`}
      aria-label={`Theme: ${mode} (tap to switch)`}
      onClick={() => void services.themeMode.cycle()}
    >
      <Icon size={22} aria-hidden />
    </button>
  );
}
