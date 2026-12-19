import type { Database, Json } from './database.types';

export type PackageRow = Database['public']['Tables']['packages']['Row'];
export type ServerRow = Database['public']['Tables']['mcp_servers']['Row'];
export type Signals = Omit<PackageRow, 'registry' | 'name'>;

export type BlockHit = Database['public']['Functions']['search_blocks']['Returns'][number];

export const PAGE_SIZE = 10;
export const TOP_SIZE = 5;

export interface Slice<T> {
  rows: T[];
  total: number;
}

export interface BlocksRepository {
  packages(page: number, size?: number): Promise<Slice<PackageRow>>;
  servers(page: number, size?: number): Promise<Slice<ServerRow>>;
  search(labels: string[], limit: number): Promise<BlockHit[]>;
}

const isRecord = (v: Json | undefined): v is { [key: string]: Json | undefined } =>
  typeof v === 'object' && v !== null && !Array.isArray(v);

export function issuesOf(value: Json | null): [string, string][] {
  if (!isRecord(value ?? null)) return [];
  return Object.entries(value as Record<string, Json>).map(([source, reason]) => [
    source,
    String(reason),
  ]);
}

const SEVERITIES = ['critical', 'high', 'moderate', 'low', 'unknown'] as const;

export function severitiesOf(value: Json | null): [string, number][] {
  if (!isRecord(value ?? null)) return [];
  const counts = value as Record<string, Json>;
  return SEVERITIES.filter((s) => Number(counts[s]) > 0).map((s) => [s, Number(counts[s])]);
}
