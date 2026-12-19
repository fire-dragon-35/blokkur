import { describe, expect, it } from 'vitest';
import type { SupabaseClient } from '@supabase/supabase-js';
import { createBlocksRepository } from './blocks-repository';
import type { Database } from './database.types';
import { issuesOf } from './blocks-contract';

describe('createBlocksRepository', () => {
  const fake = (result: {
    data: unknown[] | null;
    count: number | null;
    error: { message: string } | null;
  }) => {
    const asked: unknown[] = [];
    const query = {
      select: (...a: unknown[]) => (asked.push(a), query),
      order: () => query,
      range: (...a: unknown[]) => (asked.push(a), Promise.resolve(result)),
    };
    return { db: { from: () => query } as unknown as SupabaseClient<Database>, asked };
  };

  it('asks for exactly one page of 10 and the exact total', async () => {
    const { db, asked } = fake({ data: [{ name: 'a' }], count: 4321, error: null });
    const slice = await createBlocksRepository(db).packages(3);
    expect(asked).toEqual([
      ['*', { count: 'exact' }],
      [20, 29],
    ]);
    expect(slice).toEqual({ rows: [{ name: 'a' }], total: 4321 });
  });

  it('asks for a smaller slice when given a size', async () => {
    const { db, asked } = fake({ data: [], count: 0, error: null });
    await createBlocksRepository(db).packages(1, 5);
    expect(asked[1]).toEqual([0, 4]);
  });

  it('searches by labels with a limit', async () => {
    const calls: unknown[] = [];
    const db = {
      rpc: (...a: unknown[]) => (
        calls.push(a),
        Promise.resolve({ data: [{ name: 'a' }], error: null })
      ),
    } as unknown as SupabaseClient<Database>;
    expect(await createBlocksRepository(db).search(['http-client'], 20)).toEqual([{ name: 'a' }]);
    expect(calls).toEqual([['search_blocks', { with_labels: ['http-client'], max_results: 20 }]]);
  });

  it('fails loudly on an error', async () => {
    const { db } = fake({ data: null, count: null, error: { message: 'boom' } });
    await expect(createBlocksRepository(db).servers(1)).rejects.toThrow('boom');
  });
});

describe('row parsing', () => {
  it('lists data issues by source', () => {
    expect(issuesOf({ scorecard: 'no data: not scanned' })).toEqual([
      ['scorecard', 'no data: not scanned'],
    ]);
    expect(issuesOf(null)).toEqual([]);
  });
});
