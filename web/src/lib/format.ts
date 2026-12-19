export const DASH = '—';

export type Tier = 1 | 2 | 3 | 4 | 5;

export function tier(value: number | null | undefined): Tier {
  return value === 2 || value === 3 || value === 4 || value === 5 ? value : 1;
}

export function count(n: number | null | undefined): string {
  if (n === null || n === undefined) return DASH;
  const abs = Math.abs(n);
  const sign = n < 0 ? '−' : '';
  if (abs >= 1e9) return `${sign}${(abs / 1e9).toFixed(2)}b`;
  if (abs >= 1e6) return `${sign}${(abs / 1e6).toFixed(2)}m`;
  if (abs >= 1e3) return `${sign}${(abs / 1e3).toFixed(2)}k`;
  return `${sign}${Math.round(abs)}`;
}

export function score(n: number | null | undefined): string {
  return n === null || n === undefined ? DASH : String(Math.floor(n));
}

export function decimal(n: number | null | undefined): string {
  return n === null || n === undefined ? DASH : n.toFixed(2);
}

export function percent(ratio: number | null | undefined): string {
  return ratio === null || ratio === undefined ? DASH : `${(ratio * 100).toFixed(2)}%`;
}

export function change(ratio: number | null | undefined): string {
  if (ratio === null || ratio === undefined) return DASH;
  const value = `${Math.abs(ratio * 100).toFixed(2)}%`;
  return ratio > 0 ? `▲ ${value}` : ratio < 0 ? `▼ ${value}` : value;
}

export function text(value: string | null | undefined): string {
  return value ? value : DASH;
}

export function ago(iso: string | null | undefined, now: Date = new Date()): string {
  if (!iso) return DASH;
  const minutes = Math.max(0, (now.getTime() - new Date(iso).getTime()) / 60000);
  if (minutes < 60) return `${Math.floor(minutes)}m`;
  const hours = minutes / 60;
  if (hours < 24) return `${Math.floor(hours)}h`;
  const days = hours / 24;
  if (days < 90) return `${Math.floor(days)}d`;
  if (days < 365) return `${Math.floor(days / 30)}mo`;
  return `${Math.floor(days / 365)}y`;
}

export function latest(rows: { updated_at: string }[]): string | null {
  return rows.reduce<string | null>(
    (max, r) => (max === null || r.updated_at > max ? r.updated_at : max),
    null,
  );
}
