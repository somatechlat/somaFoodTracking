// SPDX-License-Identifier: Apache-2.0
/// Field capture: a form generated **from the server's CTE/KDE catalog**
/// (`GET /config/event-types`). One form engine covers every CTE type on every
/// platform — adding a CTE type or KDE needs zero app changes (SFT-06 §3).
library;

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../core/api/api_client.dart';
import '../../core/api/models.dart';
import '../../core/branding/branding_controller.dart';
import '../../core/offline/sync_queue.dart';

final eventTypesProvider = FutureProvider<List<EventTypeProfile>>((ref) async {
  return ref.watch(apiClientProvider).getEventTypes();
});

class CaptureScreen extends ConsumerStatefulWidget {
  const CaptureScreen({super.key});

  @override
  ConsumerState<CaptureScreen> createState() => _CaptureScreenState();
}

class _CaptureScreenState extends ConsumerState<CaptureScreen> {
  EventTypeProfile? _selected;
  final _formKey = GlobalKey<FormState>();
  final _values = <String, String>{};
  final _lotInput = TextEditingController();
  final _lotOutput = TextEditingController();
  bool _submitting = false;

  Future<void> _submit() async {
    if (!_formKey.currentState!.validate()) return;
    _formKey.currentState!.save();
    setState(() => _submitting = true);

    final envelope = <String, dynamic>{
      'cte_type': _selected!.cteType,
      'occurred_at': DateTime.now().toIso8601String(),
      'kdes': Map<String, String>.from(_values),
      'inputs': [
        if (_lotInput.text.trim().isNotEmpty)
          {'lot_ref': _lotInput.text.trim(), 'qty': 1, 'uom': 'unit'}
      ],
      'outputs': [
        if (_lotOutput.text.trim().isNotEmpty)
          {'lot_ref': _lotOutput.text.trim(), 'qty': 1, 'uom': 'unit'}
      ],
      'source': {'system': 'mobile', 'model': 'capture_screen'},
    };
    final key = ApiClient.newIdempotencyKey();

    try {
      await ref.read(apiClientProvider).postEvent(envelope, idempotencyKey: key);
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
            const SnackBar(content: Text('Event recorded')));
        context.go('/');
      }
    } catch (_) {
      // Offline: queue with a stable idempotency key; flush retries safely.
      final queue = await SyncQueue.load();
      final accepted = await queue.enqueue(QueuedEvent(
        idempotencyKey: key,
        envelope: envelope,
        queuedAt: DateTime.now(),
      ));
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(SnackBar(
            content: Text(accepted
                ? 'Offline — event queued and will sync automatically'
                : 'Offline and the sync queue is full — this event was NOT '
                    'queued. Reconnect to sync, then record it again.')));
        context.go('/');
      }
    } finally {
      if (mounted) setState(() => _submitting = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final types = ref.watch(eventTypesProvider);

    return Scaffold(
      appBar: AppBar(title: const Text('Capture event')),
      body: types.when(
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (e, _) => Center(
          child: Padding(
            padding: const EdgeInsets.all(24),
            child: Text(
              'Could not load event types (offline?). '
              'Queued capture is available when the catalog is cached.',
              textAlign: TextAlign.center,
            ),
          ),
        ),
        data: (profiles) => Form(
          key: _formKey,
          child: ListView(
            padding: const EdgeInsets.all(16),
            children: [
              DropdownButtonFormField<EventTypeProfile>(
                initialValue: _selected,
                decoration: const InputDecoration(
                  labelText: 'Event type (CTE)',
                  border: OutlineInputBorder(),
                ),
                items: profiles
                    .map((p) => DropdownMenuItem(value: p, child: Text(p.label)))
                    .toList(),
                onChanged: (p) => setState(() {
                  _selected = p;
                  _values.clear();
                }),
              ),
              const SizedBox(height: 16),
              if (_selected != null) ...[
                TextFormField(
                  controller: _lotInput,
                  decoration: const InputDecoration(
                    labelText: 'Input lot ref (optional)',
                    border: OutlineInputBorder(),
                  ),
                ),
                const SizedBox(height: 16),
                TextFormField(
                  controller: _lotOutput,
                  decoration: const InputDecoration(
                    labelText: 'Output lot ref (optional)',
                    border: OutlineInputBorder(),
                  ),
                ),
                const SizedBox(height: 16),
                for (final kde in _selected!.requiredKdes) ...[
                  TextFormField(
                    decoration: InputDecoration(
                      labelText: kde.replaceAll('_', ' '),
                      border: const OutlineInputBorder(),
                    ),
                    validator: (v) =>
                        (v == null || v.trim().isEmpty) ? 'Required KDE' : null,
                    onSaved: (v) => _values[kde] = v!.trim(),
                  ),
                  const SizedBox(height: 16),
                ],
                FilledButton(
                  onPressed: _submitting ? null : _submit,
                  child: Text(_submitting ? 'Submitting…' : 'Record event'),
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }
}
