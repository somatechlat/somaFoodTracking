// SPDX-License-Identifier: Apache-2.0
/// Branding controller — loads personalization-as-data at startup.
///
/// Falls back to neutral branding when the API is unreachable (degradation
/// rule, SFT-04 §9): personalization is never a hard dependency.
library;

import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../api/api_client.dart';
import 'branding_models.dart';

/// Tenant slug resolved at startup (deep links / QR links may override).
///
/// Compile-time default via `--dart-define=SOMA_TENANT=<slug>`; a QR deep link
/// switches it at runtime through [BrandingController.reload], which rebuilds
/// the API client so `X-Tenant` follows the active tenant.
final tenantProvider = StateProvider<String>((ref) => const String.fromEnvironment(
      'SOMA_TENANT',
      defaultValue: 'default',
    ));

final apiClientProvider = Provider<ApiClient>((ref) {
  final baseUrl = const String.fromEnvironment(
    'SOMA_API_BASE',
    defaultValue: 'http://localhost:8000/api/v1',
  );
  return ApiClient(baseUrl: baseUrl, tenantSlug: ref.watch(tenantProvider));
});

class BrandingController extends AsyncNotifier<BrandingConfig> {
  @override
  Future<BrandingConfig> build() async {
    final client = ref.read(apiClientProvider);
    final tenant = ref.read(tenantProvider);
    try {
      return await client.getBranding(tenant);
    } catch (_) {
      // Degradation: neutral branding, app remains usable offline.
      return BrandingConfig.defaults();
    }
  }

  /// Force a refresh (e.g. tenant switch from a QR deep link).
  Future<void> reload(String tenant) async {
    ref.read(tenantProvider.notifier).state = tenant;
    state = const AsyncValue.loading();
    state = await AsyncValue.guard(
      () => ref.read(apiClientProvider).getBranding(tenant),
    );
  }
}

final brandingProvider =
    AsyncNotifierProvider<BrandingController, BrandingConfig>(BrandingController.new);
