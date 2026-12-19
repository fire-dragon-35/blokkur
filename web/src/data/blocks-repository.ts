import { createClient, type SupabaseClient } from '@supabase/supabase-js';
import {
  PAGE_SIZE,
  type BlocksRepository,
  type PackageRow,
  type Slice,
  type ServerRow,
} from './blocks-contract';
import { createApiRepository } from './api-repository';
import type { Database } from './database.types';

const TABLES = { packages: 'packages', servers: 'mcp_servers' } as const;

export function createBlocksRepository(db: SupabaseClient<Database>): BlocksRepository {
  const ranked = async <T extends (typeof TABLES)[keyof typeof TABLES]>(
    table: T,
    page: number,
    size: number,
  ) => {
    const from = (page - 1) * size;
    const { data, count, error } = await db
      .from(table)
      .select('*', { count: 'exact' })
      .order('rank_score', { ascending: false, nullsFirst: false })
      .order('name')
      .range(from, from + size - 1);
    if (error) throw new Error(error.message);
    return { rows: data ?? [], total: count ?? 0 };
  };
  return {
    packages: (page, size = PAGE_SIZE) =>
      ranked(TABLES.packages, page, size) as Promise<Slice<PackageRow>>,
    servers: (page, size = PAGE_SIZE) =>
      ranked(TABLES.servers, page, size) as Promise<Slice<ServerRow>>,
    search: async (labels, limit) => {
      const { data, error } = await db.rpc('search_blocks', {
        with_labels: labels,
        max_results: limit,
      });
      if (error) throw new Error(error.message);
      return data ?? [];
    },
  };
}

export function connectBlocks(): BlocksRepository {
  const api = import.meta.env.VITE_BLOKKUR_API_URL;
  if (api) return createApiRepository(api, import.meta.env.VITE_BLOKKUR_API_KEY);
  const db = createClient<Database>(
    import.meta.env.VITE_SUPABASE_URL ?? 'http://127.0.0.1:54321',
    import.meta.env.VITE_SUPABASE_ANON_KEY ?? 'missing-anon-key',
    { auth: { persistSession: false } },
  );
  return createBlocksRepository(db);
}
