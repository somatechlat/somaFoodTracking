// SPDX-License-Identifier: Apache-2.0
/// Role-based home: every tile is gated by tenant feature flags (data), so one
/// binary serves every tenant and platform variant (ADR-SFT-005).
library;

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../core/branding/branding_controller.dart';
import '../../core/branding/theme_controller.dart';

class _Tile {
  const _Tile(this.flag, this.label, this.icon, this.route);

  final String flag;
  final String label;
  final IconData icon;
  final String route;
}

const _tiles = [
  _Tile('scan', 'Scan QR', Icons.qr_code_scanner, '/scan'),
  _Tile('journey', 'Product journey', Icons.timeline, '/journey/latest'),
  _Tile('capture', 'Capture event', Icons.add_chart, '/capture'),
  _Tile('recall', 'Recalls', Icons.campaign, '/recall'),
  _Tile('compliance', 'Compliance', Icons.verified, '/compliance'),
  _Tile('sustainability', 'Sustainability', Icons.eco, '/sustainability'),
  _Tile('trust', 'Vendor trust', Icons.handshake, '/trust'),
];

class HomeScreen extends ConsumerWidget {
  const HomeScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final branding = ref.watch(brandingProvider).valueOrNull;
    if (branding == null) {
      return const Scaffold(body: Center(child: CircularProgressIndicator()));
    }
    final tiles = _tiles.where((t) => branding.flag(t.flag)).toList();

    return Scaffold(
      appBar: AppBar(
        title: Text(branding.appName),
        actions: [
          Consumer(builder: (context, ref, _) {
            final mode = ref.watch(themeModeProvider);
            return IconButton(
              tooltip: 'Theme: ${mode.name} (tap to switch)',
              icon: Icon(switch (mode) {
                ThemeMode.dark => Icons.dark_mode,
                ThemeMode.light => Icons.light_mode,
                ThemeMode.system => Icons.brightness_auto,
              }),
              onPressed: () => ref.read(themeModeProvider.notifier).cycle(),
            );
          }),
          if (branding.logoUrl.isNotEmpty)
            Padding(
              padding: const EdgeInsets.only(right: 12),
              child: Image.network(branding.logoUrl, height: 28),
            ),
        ],
      ),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          if (branding.tagline.isNotEmpty)
            Padding(
              padding: const EdgeInsets.only(bottom: 16),
              child: Text(branding.tagline, style: Theme.of(context).textTheme.titleMedium),
            ),
          Wrap(
            spacing: 12,
            runSpacing: 12,
            children: [
              for (final tile in tiles)
                SizedBox(
                  width: 160,
                  child: Card(
                    child: InkWell(
                      borderRadius: BorderRadius.circular(16),
                      onTap: () => context.go(tile.route),
                      child: Padding(
                        padding: const EdgeInsets.all(16),
                        child: Column(
                          mainAxisSize: MainAxisSize.min,
                          children: [
                            Icon(tile.icon,
                                size: 32, color: Theme.of(context).colorScheme.primary),
                            const SizedBox(height: 8),
                            Text(tile.label, textAlign: TextAlign.center),
                          ],
                        ),
                      ),
                    ),
                  ),
                ),
            ],
          ),
        ],
      ),
    );
  }
}
