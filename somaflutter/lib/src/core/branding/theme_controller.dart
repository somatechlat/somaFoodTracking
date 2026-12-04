// SPDX-License-Identifier: Apache-2.0
/// Theme mode controller — persisted light/dark/system toggle.
///
/// The Soma UI ships dark-first with a first-class light theme; the user's
/// choice persists locally per device (visual preference is device state, not
/// tenant personalization).
library;

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:shared_preferences/shared_preferences.dart';

const _storageKey = 'soma_theme_mode';

class ThemeModeController extends Notifier<ThemeMode> {
  @override
  ThemeMode build() {
    _load();
    return ThemeMode.dark; // Soma default: dark-first
  }

  Future<void> _load() async {
    final prefs = await SharedPreferences.getInstance();
    final saved = prefs.getString(_storageKey);
    state = switch (saved) {
      'light' => ThemeMode.light,
      'dark' => ThemeMode.dark,
      'system' => ThemeMode.system,
      _ => ThemeMode.dark,
    };
  }

  Future<void> setMode(ThemeMode mode) async {
    state = mode;
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_storageKey, mode.name);
  }

  /// Cycle: dark → light → system.
  Future<void> cycle() => setMode(switch (state) {
        ThemeMode.dark => ThemeMode.light,
        ThemeMode.light => ThemeMode.system,
        ThemeMode.system => ThemeMode.dark,
      });
}

final themeModeProvider =
    NotifierProvider<ThemeModeController, ThemeMode>(ThemeModeController.new);
