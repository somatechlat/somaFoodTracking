// SPDX-License-Identifier: Apache-2.0
/// Routing — deep links map QR / GS1 Digital Link scans straight to journeys.
library;

import 'package:go_router/go_router.dart';

import '../../features/capture/capture_screen.dart';
import '../../features/home/home_screen.dart';
import '../../features/journey/journey_screen.dart';
import '../../features/scan/scan_screen.dart';

GoRouter buildRouter() => GoRouter(
      initialLocation: '/',
      routes: [
        GoRoute(path: '/', builder: (context, state) => const HomeScreen()),
        GoRoute(path: '/scan', builder: (context, state) => const ScanScreen()),
        GoRoute(path: '/capture', builder: (context, state) => const CaptureScreen()),
        GoRoute(
          path: '/journey/:lotRef',
          builder: (context, state) =>
              JourneyScreen(lotRef: state.pathParameters['lotRef']!),
        ),
        // GS1 Digital Link style target: /01/{gtin}/10/{lot} → journey of {lot}
        GoRoute(
          path: '/01/:gtin/10/:lotRef',
          builder: (context, state) =>
              JourneyScreen(lotRef: state.pathParameters['lotRef']!),
        ),
      ],
    );
