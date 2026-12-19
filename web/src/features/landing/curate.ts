import type { BlockHit } from '../../data/blocks-contract';

const MIN_TIER = 3;

export const stemOf = (hit: BlockHit) =>
  hit.repo ?? /^@[^/]+/.exec(hit.name)?.[0] ?? hit.title ?? hit.name;

const byScore = (a: BlockHit, b: BlockHit) => (b.rank_score ?? 0) - (a.rank_score ?? 0);

export function curate(hits: BlockHit[], taken: Set<string> = new Set()): BlockHit[] {
  const best = new Map<string, BlockHit>();
  for (const hit of hits) {
    if (hit.tier === null || hit.tier < MIN_TIER) continue;
    const key = `${hit.registry === 'mcp' ? 'mcp' : 'pkg'}:${stemOf(hit)}`;
    const seen = best.get(key);
    if (!seen || byScore(seen, hit) > 0) best.set(key, hit);
  }
  return [...best.values()].filter((h) => !taken.has(stemOf(h))).sort(byScore);
}
