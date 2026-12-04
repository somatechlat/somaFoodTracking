// SPDX-License-Identifier: Apache-2.0
/// SomaFoodTracking client entry point.
///
/// One codebase → Android, iOS, Web, Desktop (ADR-SFT-005). Personalization
/// (branding, tokens, feature flags) is fetched as data from SomaCommon API:
/// `GET /api/v1/config/branding` — never compiled into any platform.
library;

import 'package:flutter/widgets.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'src/app.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  runApp(const ProviderScope(child: SomaApp()));
}
