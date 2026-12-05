// SPDX-License-Identifier: Apache-2.0
/// Tenant header propagation (F-15): every request carries `X-Tenant` when a
/// tenant slug is configured, and omits it when not — the same optional-header
/// pattern as the bearer token.
library;

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:soma_app/src/core/api/api_client.dart';

void main() {
  late List<http.Request> seen;

  setUp(() => seen = []);

  MockClient recording({int status = 200, String body = '{"event_types": []}'}) =>
      MockClient((request) async {
        seen.add(request);
        return http.Response(body, status);
      });

  ApiClient client({String? tenantSlug, String? bearerToken, MockClient? httpClient}) =>
      ApiClient(
        baseUrl: 'https://api.test/api/v1',
        tenantSlug: tenantSlug,
        bearerToken: bearerToken,
        httpClient: httpClient ?? recording(),
      );

  test('X-Tenant is sent on GET requests when a tenant slug is configured', () async {
    await client(tenantSlug: 'soma-farms').getEventTypes();
    expect(seen.single.headers[ApiClient.tenantHeader], 'soma-farms');
    expect(seen.single.url.path, '/api/v1/config/event-types');
  });

  test('X-Tenant is sent on POST /events together with Idempotency-Key', () async {
    await client(tenantSlug: 'soma-farms', httpClient: recording(
      body: '{"event_id": "e1", "status": "accepted"}',
    )).postEvent({'cte_type': 'planting'}, idempotencyKey: 'k1');
    expect(seen.single.headers[ApiClient.tenantHeader], 'soma-farms');
    expect(seen.single.headers['idempotency-key'], 'k1');
  });

  test('X-Tenant is absent when no tenant slug is configured', () async {
    await client().getEventTypes();
    expect(seen.single.headers.containsKey(ApiClient.tenantHeader), isFalse);
  });

  test('X-Tenant is absent when the tenant slug is empty', () async {
    await client(tenantSlug: '').getEventTypes();
    expect(seen.single.headers.containsKey(ApiClient.tenantHeader), isFalse);
  });

  test('bearer token and tenant slug are independent optional headers', () async {
    await client(bearerToken: 'tok-1').getEventTypes();
    expect(seen.single.headers['authorization'], 'Bearer tok-1');
    expect(seen.single.headers.containsKey(ApiClient.tenantHeader), isFalse);
  });

  test('HTTP error responses surface as ApiException with status and problem detail',
      () async {
    final api = client(
      httpClient: recording(
        status: 400,
        body: '{"title": "Bad Request", "detail": "tenant-required"}',
      ),
    );
    try {
      await api.getEventTypes();
      fail('expected an ApiException');
    } on ApiException catch (e) {
      expect(e.statusCode, 400);
      expect(e.title, 'Bad Request');
      expect(e.detail, 'tenant-required');
    }
  });
}
