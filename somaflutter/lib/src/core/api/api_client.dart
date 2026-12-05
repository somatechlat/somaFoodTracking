// SPDX-License-Identifier: Apache-2.0
/// SomaCommon API client (SFT-07) — the one contract every platform speaks.
///
/// Never talks to Odoo or the ledger directly (ADR-SFT-003 boundary): all
/// backend access goes through SomaCommon API.
library;

import 'dart:convert';
import 'dart:math';

import 'package:http/http.dart' as http;

import '../branding/branding_models.dart';
import 'models.dart';

class ApiException implements Exception {
  ApiException(this.statusCode, this.title, {this.detail = ''});

  final int statusCode;
  final String title;
  final String detail;

  @override
  String toString() => 'ApiException($statusCode: $title $detail)';
}

class ApiClient {
  ApiClient({
    required this.baseUrl,
    this.bearerToken,
    this.tenantSlug,
    http.Client? httpClient,
  }) : _http = httpClient ?? http.Client();

  /// Base URL of SomaCommon API, e.g. `https://api.somafoodtracking.pro/api/v1`.
  final String baseUrl;
  final String? bearerToken;

  /// Tenant slug sent as [tenantHeader] on every request when set (F-15).
  /// Resolved from the app's tenant config (`tenantProvider`) and updated on a
  /// tenant switch (QR deep link), mirroring how [bearerToken] is applied.
  final String? tenantSlug;
  final http.Client _http;

  /// Multi-tenant routing header understood by SomaCommon API
  /// (`X-Tenant: <slug>`, e.g. `soma-farms`).
  static const tenantHeader = 'X-Tenant';

  static String newCorrelationId() {
    final rnd = Random.secure();
    final bytes = List<int>.generate(16, (_) => rnd.nextInt(256));
    return bytes.map((b) => b.toRadixString(16).padLeft(2, '0')).join();
  }

  static String newIdempotencyKey() => newCorrelationId();

  Map<String, String> get _headers => {
        'Content-Type': 'application/json',
        'Accept': 'application/json',
        'X-Correlation-ID': newCorrelationId(),
        if (bearerToken != null) 'Authorization': 'Bearer $bearerToken',
        if (tenantSlug != null && tenantSlug!.isNotEmpty)
          tenantHeader: tenantSlug!,
      };

  Uri _uri(String path, [Map<String, String>? query]) =>
      Uri.parse('$baseUrl/$path').replace(queryParameters: query);

  Future<Map<String, dynamic>> _getJson(String path,
      [Map<String, String>? query]) async {
    final res = await _http.get(_uri(path, query), headers: _headers);
    return _decode(res);
  }

  Map<String, dynamic> _decode(http.Response res) {
    if (res.statusCode >= 200 && res.statusCode < 300) {
      return res.body.isEmpty ? const {} : jsonDecode(res.body) as Map<String, dynamic>;
    }
    String title = 'HTTP ${res.statusCode}';
    String detail = '';
    try {
      final problem = jsonDecode(res.body) as Map<String, dynamic>;
      title = problem['title'] as String? ?? title;
      detail = problem['detail'] as String? ?? '';
    } catch (_) {/* non-problem body */}
    throw ApiException(res.statusCode, title, detail: detail);
  }

  // --- Personalization (ADR-SFT-005) -----------------------------------------

  Future<BrandingConfig> getBranding(String tenant) async {
    final json = await _getJson('config/branding', {'tenant': tenant});
    return BrandingConfig.fromJson(json);
  }

  // --- Configuration API (SFT-07 §3) ----------------------------------------

  Future<List<EventTypeProfile>> getEventTypes() async {
    final json = await _getJson('config/event-types');
    return (json['event_types'] as List)
        .map((e) => EventTypeProfile.fromJson(e as Map<String, dynamic>))
        .toList();
  }

  // --- Event Collection API (SFT-07 §3) -------------------------------------

  /// Post one CTE event. `idempotencyKey` makes retries safe (SFT-07 §2).
  Future<EventAccepted> postEvent(
    Map<String, dynamic> envelope, {
    required String idempotencyKey,
  }) async {
    final res = await _http.post(
      _uri('events'),
      headers: {..._headers, 'Idempotency-Key': idempotencyKey},
      body: jsonEncode(envelope),
    );
    final json = _decode(res);
    return EventAccepted.fromJson(json);
  }

  Future<EventStatus> getEventStatus(String eventId) async {
    final json = await _getJson('events/$eventId/status');
    return EventStatus.fromJson(json);
  }

  // --- Lots & Genealogy (SFT-07 §3) -----------------------------------------

  Future<LotJourney> getLotJourney(String lotRef) async {
    final json = await _getJson('lots/$lotRef/journey');
    return LotJourney.fromJson(json);
  }
}
