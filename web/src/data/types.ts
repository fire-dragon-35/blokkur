import type { Database, Json } from './database.types';

export type PackageRow = Database['public']['Tables']['packages']['Row'];
export type ServerRow = Database['public']['Tables']['mcp_servers']['Row'];
export type Signals = Omit<PackageRow, 'registry' | 'name'>;

export interface Tool {
  name: string;
  description: string | null;
  inputs: string[];
}

const isRecord = (v: Json | undefined): v is { [key: string]: Json | undefined } =>
  typeof v === 'object' && v !== null && !Array.isArray(v);

export function toolsOf(row: Pick<ServerRow, 'tools'>): Tool[] {
  if (!Array.isArray(row.tools)) return [];
  return row.tools.filter(isRecord).map((t) => ({
    name: typeof t.name === 'string' ? t.name : '',
    description: typeof t.description === 'string' ? t.description : null,
    inputs: Array.isArray(t.inputs)
      ? t.inputs.filter((i): i is string => typeof i === 'string')
      : [],
  }));
}

export function issuesOf(value: Json | null): [string, string][] {
  if (!isRecord(value ?? null)) return [];
  return Object.entries(value as Record<string, Json>).map(([source, reason]) => [
    source,
    String(reason),
  ]);
}
