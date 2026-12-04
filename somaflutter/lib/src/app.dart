// SPDX-License-Identifier: Apache-2.0
/// App shell — themes, locale and feature gating all come from the branding
/// document (personalization as data, ADR-SFT-005).
library;

import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import 'core/branding/branding_controller.dart';
import 'core/branding/theme_controller.dart';
import 'core/branding/theme_engine.dart';
import 'core/router/app_router.dart';

class SomaApp extends ConsumerWidget {
  const SomaApp({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final brandingAsync = ref.watch(brandingProvider);
    final router = ref.watch(_routerProvider);

    return brandingAsync.when(
      loading: () => const MaterialApp(
        home: Scaffold(body: Center(child: CircularProgressIndicator())),
      ),
      error: (e, _) => MaterialApp(
        home: Scaffold(body: Center(child: Text('Startup error: $e'))),
      ),
      data: (branding) => MaterialApp.router(
        title: branding.appName,
        debugShowCheckedModeBanner: false,
        theme: ThemeEngine.light(branding),
        darkTheme: ThemeEngine.dark(branding),
        themeMode: ref.watch(themeModeProvider),
        routerConfig: router,
        locale: Locale(branding.i18n.defaultLocale),
        supportedLocales:
            branding.i18n.supportedLocales.map((l) => Locale(l)).toList(),
        localizationsDelegates: const [
          GlobalMaterialLocalizations.delegate,
          GlobalWidgetsLocalizations.delegate,
          GlobalCupertinoLocalizations.delegate,
        ],
      ),
    );
  }
}

final _routerProvider = Provider((ref) => buildRouter());
