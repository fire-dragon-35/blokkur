import { describe, expect, it } from 'vitest';
import { createApiRepository } from './api-repository';

const answer = (status: number, body: unknown) => {
  const asked: [string, RequestInit | undefined][] = [];
  const request = ((url: string, init?: RequestInit) => {
    asked.push([url, init]);
    return Promise.resolve(new Response(JSON.stringify(body), { status }));
  }) as typeof fetch;
  return { request, asked };
};

describe('createApiRepository', () => {
  it('asks the API for one page and sends the key', async () => {
    const { request, asked } = answer(200, { rows: [{ name: 'a' }], total: 7 });
    const slice = await createApiRepository('https://x/api', 'blk_1', request).packages(3, 5);
    expect(asked).toEqual([
      [
        'https://x/api/v1/top?type=packages&page=3&size=5',
        { headers: { Authorization: 'Bearer blk_1' } },
      ],
    ]);
    expect(slice).toEqual({ rows: [{ name: 'a' }], total: 7 });
  });

  it('searches by labels and stays anonymous without a key', async () => {
    const { request, asked } = answer(200, {
      'a/b': [{ registry: 'npm', name: 'a' }],
      'c/d': [
        { registry: 'npm', name: 'a' },
        { registry: 'npm', name: 'b' },
      ],
    });
    const hits = await createApiRepository('https://x/api', undefined, request).search(
      ['a/b', 'c/d'],
      20,
    );
    expect(hits.map((hit) => hit.name)).toEqual(['a', 'b']);
    expect(asked).toEqual([
      ['https://x/api/v1/search?labels=a%2Fb%2Cc%2Fd&limit=20', { headers: {} }],
    ]);
  });

  it('fails loudly with the API message', async () => {
    const { request } = answer(429, { error: 'daily limit reached' });
    await expect(
      createApiRepository('https://x/api', undefined, request).servers(1),
    ).rejects.toThrow('daily limit reached');
  });
});
