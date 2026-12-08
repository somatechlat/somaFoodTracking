// SPDX-License-Identifier: Apache-2.0
import { describe, expect, it } from 'vitest';

import { lotFromCode } from '../src/features/scan/lot_from_code';

describe('lotFromCode', () => {
  it('resolves the lot from a GS1 Digital Link', () => {
    expect(lotFromCode('https://id.gs1.org/01/09506000134352/10/LOT-77')).toBe('LOT-77');
  });

  it('resolves the lot from a ?lot= query parameter', () => {
    expect(lotFromCode('https://trace.example/lookup?lot=LOT-9&x=1')).toBe('LOT-9');
    expect(lotFromCode('code?lot=LOT%2010')).toBe('LOT 10');
  });

  it('accepts a plain lot code', () => {
    expect(lotFromCode(' LOT-1 ')).toBe('LOT-1');
    expect(lotFromCode('BATCH-0042')).toBe('BATCH-0042');
  });

  it('rejects URLs without a lot and empty or oversized codes', () => {
    expect(lotFromCode('https://example.com/nothing')).toBeNull();
    expect(lotFromCode('')).toBeNull();
    expect(lotFromCode('   ')).toBeNull();
    expect(lotFromCode('x'.repeat(65))).toBeNull();
  });
});
