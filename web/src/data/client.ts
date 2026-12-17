import { createClient, type SupabaseClient } from '@supabase/supabase-js';
import type { Database } from './database.types';
import type { PackageRow, ServerRow } from './types';

const PAGE = 1000;

export type Blocks = ReturnType<typeof blocksApi>;

type Page<T> = PromiseLike<{ data: T[] | null; error: { message: string } | null }>;

export async function fetchAll<T>(page: (from: number, to: number) => Page<T>): Promise<T[]> {
  const rows: T[] = [];
  for (let from = 0; ; from += PAGE) {
    const { data, error } = await page(from, from + PAGE - 1);
    if (error) throw new Error(error.message);
    rows.push(...(data ?? []));
    if (!data || data.length < PAGE) return rows;
  }
}

async function one<T>(query: PromiseLike<{ data: T | null; error: { message: string } | null }>) {
  const { data, error } = await query;
  if (error) throw new Error(error.message);
  return data;
}

export function blocksApi(db: SupabaseClient<Database>) {
  return {
    packages: (): Promise<PackageRow[]> =>
      fetchAll((from, to) =>
        db
          .from('packages')
          .select('*')
          .order('rank_score', { ascending: false })
          .order('name')
          .range(from, to),
      ),
    servers: (): Promise<ServerRow[]> =>
      fetchAll((from, to) =>
        db
          .from('mcp_servers')
          .select('*')
          .order('rank_score', { ascending: false })
          .order('name')
          .range(from, to),
      ),
    package: (registry: string, name: string): Promise<PackageRow | null> =>
      one(db.from('packages').select('*').eq('registry', registry).eq('name', name).maybeSingle()),
    server: (name: string): Promise<ServerRow | null> =>
      one(db.from('mcp_servers').select('*').eq('name', name).maybeSingle()),
  };
}

export function connect(): Blocks {
  const db = createClient<Database>(
    import.meta.env.VITE_SUPABASE_URL ?? 'http://127.0.0.1:54321',
    import.meta.env.VITE_SUPABASE_ANON_KEY ?? 'missing-anon-key',
    { auth: { persistSession: false } },
  );
  return blocksApi(db);
}
