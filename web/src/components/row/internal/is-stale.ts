const STALE_DAYS = 365;

export function isStale(lastPush: string | null, now: Date = new Date()): boolean {
  return !!lastPush && (now.getTime() - new Date(lastPush).getTime()) / 86_400_000 > STALE_DAYS;
}
