// SPDX-License-Identifier: Apache-2.0
/// QR scan → journey. Resolves GS1 Digital Link style codes
/// (`…/01/{gtin}/10/{lot}`) and plain lot codes to the journey screen.
library;

import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:mobile_scanner/mobile_scanner.dart';

class ScanScreen extends StatefulWidget {
  const ScanScreen({super.key});

  @override
  State<ScanScreen> createState() => _ScanScreenState();
}

class _ScanScreenState extends State<ScanScreen> {
  bool _handled = false;

  /// Extract the lot reference from a scanned code (GS1 Digital Link or plain).
  static String? lotFromCode(String code) {
    final digitalLink = RegExp(r'/10/([^/?\s]+)').firstMatch(code);
    if (digitalLink != null) return digitalLink.group(1);
    final lotParam = RegExp(r'[?&]lot=([^&\s]+)').firstMatch(code);
    if (lotParam != null) return Uri.decodeComponent(lotParam.group(1)!);
    if (code.trim().isNotEmpty && !code.contains('://') && code.length <= 64) {
      return code.trim(); // plain lot code
    }
    return null;
  }

  void _onDetect(BarcodeCapture capture) {
    if (_handled) return;
    for (final barcode in capture.barcodes) {
      final value = barcode.rawValue;
      if (value == null) continue;
      final lot = lotFromCode(value);
      if (lot != null) {
        _handled = true;
        context.go('/journey/$lot');
        return;
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Scan product QR')),
      body: Column(
        children: [
          Expanded(
            child: MobileScanner(
              onDetect: _onDetect,
              errorBuilder: (context, error, child) => Center(
                child: Padding(
                  padding: const EdgeInsets.all(24),
                  child: Text(
                    'Camera unavailable (${error.errorCode.name}).\n'
                    'Enter the lot code manually below.',
                    textAlign: TextAlign.center,
                  ),
                ),
              ),
            ),
          ),
          Padding(
            padding: const EdgeInsets.all(16),
            child: _ManualLotEntry(onSubmit: (lot) => context.go('/journey/$lot')),
          ),
        ],
      ),
    );
  }
}

class _ManualLotEntry extends StatefulWidget {
  const _ManualLotEntry({required this.onSubmit});

  final void Function(String lotRef) onSubmit;

  @override
  State<_ManualLotEntry> createState() => _ManualLotEntryState();
}

class _ManualLotEntryState extends State<_ManualLotEntry> {
  final _controller = TextEditingController();

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        Expanded(
          child: TextField(
            controller: _controller,
            decoration: const InputDecoration(
              labelText: 'Lot code',
              border: OutlineInputBorder(),
            ),
            onSubmitted: (v) => widget.onSubmit(v.trim()),
          ),
        ),
        const SizedBox(width: 8),
        FilledButton(
          onPressed: () => widget.onSubmit(_controller.text.trim()),
          child: const Text('Trace'),
        ),
      ],
    );
  }
}
