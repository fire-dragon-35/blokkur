import { describe, expect, it } from 'vitest';
import { ago, change, count, decimal, latest, percent, score, tier } from './format';

describe('format', () => {
  it('writes counts as DESIGN.md says', () => {
    expect(count(31)).toBe('31');
    expect(count(14200)).toBe('14.20k');
    expect(count(212_400_000)).toBe('212.40m');
    expect(count(1_100_000_000)).toBe('1.10b');
    expect(count(-1500)).toBe('−1.50k');
    expect(count(null)).toBe('—');
  });

  it('writes scores, decimals and percentages', () => {
    expect(score(86.9)).toBe('86');
    expect(decimal(7.1)).toBe('7.10');
    expect(percent(0.94)).toBe('94.00%');
    expect(percent(null)).toBe('—');
  });

  it('writes relative time with short units', () => {
    const now = new Date('2026-12-17T12:00:00Z');
    expect(ago('2026-12-17T11:51:00Z', now)).toBe('9m');
    expect(ago('2026-12-17T09:00:00Z', now)).toBe('3h');
    expect(ago('2026-11-27T12:00:00Z', now)).toBe('20d');
    expect(ago('2026-08-01T12:00:00Z', now)).toBe('4mo');
    expect(ago('2024-12-01T12:00:00Z', now)).toBe('2y');
    expect(ago(null, now)).toBe('—');
  });

  it('reads tiers', () => {
    expect([5, 4, 3, 2, 1, null].map(tier)).toEqual([5, 4, 3, 2, 1, 1]);
  });

  it('finds the latest update', () => {
    expect(latest([{ updated_at: '2026-12-01' }, { updated_at: '2026-12-16' }])).toBe('2026-12-16');
    expect(latest([])).toBeNull();
    expect(change(0.12)).toBe('▲ 12.00%');
    expect(change(-0.032)).toBe('▼ 3.20%');
    expect(change(0)).toBe('0.00%');
  });
});
