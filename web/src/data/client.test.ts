import { describe, expect, it } from 'vitest';
import { fetchAll } from './client';
import { issuesOf, toolsOf } from './types';

describe('fetchAll', () => {
  it('reads every page, not just the first 1000 rows', async () => {
    const all = Array.from({ length: 2500 }, (_, i) => i);
    const asked: [number, number][] = [];
    const rows = await fetchAll((from, to) => {
      asked.push([from, to]);
      return Promise.resolve({ data: all.slice(from, to + 1), error: null });
    });
    expect(rows).toHaveLength(2500);
    expect(asked).toEqual([
      [0, 999],
      [1000, 1999],
      [2000, 2999],
    ]);
  });

  it('fails loudly on an error', async () => {
    await expect(
      fetchAll(() => Promise.resolve({ data: null, error: { message: 'boom' } })),
    ).rejects.toThrow('boom');
  });
});

describe('row parsing', () => {
  it('keeps only well-formed tools', () => {
    const tools = toolsOf({
      tools: [{ name: 'search', description: 'Find things', inputs: ['query', 3] }, 'junk', null],
    });
    expect(tools).toEqual([{ name: 'search', description: 'Find things', inputs: ['query'] }]);
    expect(toolsOf({ tools: 'nope' })).toEqual([]);
  });

  it('lists data issues by source', () => {
    expect(issuesOf({ scorecard: 'no data: not scanned' })).toEqual([
      ['scorecard', 'no data: not scanned'],
    ]);
    expect(issuesOf(null)).toEqual([]);
  });
});
