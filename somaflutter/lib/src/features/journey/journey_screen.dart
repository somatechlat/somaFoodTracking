// SPDX-License-Identifier: Apache-2.0
/// Consumer/product journey timeline for one lot (the TrustQR experience).
/// Data is already redacted server-side (FR-SFT-16) — the app renders only.
library;

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../core/api/api_client.dart';
import '../../core/api/models.dart';
import '../../core/branding/branding_controller.dart';

final journeyProvider =
    FutureProvider.family<LotJourney, String>((ref, lotRef) async {
  final client = ref.watch(apiClientProvider);
  return client.getLotJourney(lotRef);
});

class JourneyScreen extends ConsumerWidget {
  const JourneyScreen({super.key, required this.lotRef});

  final String lotRef;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final journey = ref.watch(journeyProvider(lotRef));

    return Scaffold(
      appBar: AppBar(title: Text('Journey · $lotRef')),
      body: journey.when(
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (e, _) => Center(
          child: Padding(
            padding: const EdgeInsets.all(24),
            child: Text(
              e is ApiException
                  ? 'Could not load journey: ${e.title}'
                  : 'Could not load journey. Check your connection.',
              textAlign: TextAlign.center,
            ),
          ),
        ),
        data: (data) => ListView.builder(
          padding: const EdgeInsets.all(16),
          itemCount: data.events.length,
          itemBuilder: (context, index) {
            final event = data.events[index];
            final isLast = index == data.events.length - 1;
            return Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Column(
                  children: [
                    Icon(Icons.check_circle,
                        color: Theme.of(context).colorScheme.primary),
                    if (!isLast)
                      Container(width: 2, height: 48, color: Theme.of(context).dividerColor),
                  ],
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Card(
                    margin: const EdgeInsets.only(bottom: 12),
                    child: Padding(
                      padding: const EdgeInsets.all(16),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(event.label,
                              style: Theme.of(context).textTheme.titleMedium),
                          if (event.organization.isNotEmpty)
                            Text(event.organization,
                                style: Theme.of(context).textTheme.bodySmall),
                          if (event.occurredAt.isNotEmpty)
                            Text(event.occurredAt,
                                style: Theme.of(context).textTheme.bodySmall),
                          if (event.summary.isNotEmpty) ...[
                            const SizedBox(height: 8),
                            Wrap(
                              spacing: 8,
                              runSpacing: 4,
                              children: event.summary.entries
                                  .map((e) => Chip(
                                        label: Text('${e.key}: ${e.value}'),
                                        visualDensity: VisualDensity.compact,
                                      ))
                                  .toList(),
                            ),
                          ],
                        ],
                      ),
                    ),
                  ),
                ),
              ],
            );
          },
        ),
      ),
    );
  }
}
