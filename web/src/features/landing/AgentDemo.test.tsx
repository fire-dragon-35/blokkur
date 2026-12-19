import { act, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { blocksOf, hit } from '../../test/rows';
import { AgentDemo } from './AgentDemo';

let visible: () => void;

beforeEach(() => {
  vi.stubGlobal(
    'IntersectionObserver',
    class {
      constructor(callback: (entries: { isIntersecting: boolean }[]) => void) {
        visible = () => callback([{ isIntersecting: true }]);
      }
      observe() {}
      disconnect() {}
    },
  );
  vi.stubGlobal('matchMedia', () => ({ matches: true }));
});

afterEach(() => vi.unstubAllGlobals());

const pool = () => [
  ...['a', 'b', 'c', 'd'].map((n, i) =>
    hit({ registry: i % 2 ? 'pypi' : 'npm', name: n, repo: `o/${n}`, rank_score: 90 - i }),
  ),
  hit({ registry: 'npm', name: 'a-dup', repo: 'o/a', rank_score: 50 }),
  hit({ registry: 'npm', name: 'low', repo: 'o/low', rank_score: 99, tier: 2 }),
  hit({ registry: 'npm', name: 'unrated', repo: 'o/u', rank_score: 98, tier: null }),
  ...['s1', 's2', 's3'].map((n, i) =>
    hit({ registry: 'mcp', name: n, title: `Server ${n}`, repo: `o/${n}`, rank_score: 80 - i }),
  ),
];

it('shows three packages and two servers, dropping low tiers and duplicates', async () => {
  const hits = pool();
  render(<AgentDemo blocks={blocksOf([], [], hits)} />);
  expect(screen.queryByText('a')).not.toBeInTheDocument();
  await act(async () => visible());
  expect(await screen.findAllByText('a')).not.toHaveLength(0);
  for (const name of ['b', 'c', 'Server s1', 'Server s2'])
    expect(screen.getAllByText(name)).not.toHaveLength(0);
  for (const name of ['a-dup', 'low', 'unrated', 'd', 'Server s3'])
    expect(screen.queryByText(name)).not.toBeInTheDocument();
  expect(screen.getAllByText(/I want to build a web scraper/)).not.toHaveLength(0);
  expect(screen.getAllByRole('button', { pressed: true })).toHaveLength(1);
});

it('skips scenarios that cannot fill three packages and two servers', async () => {
  render(<AgentDemo blocks={blocksOf([], [], pool().slice(0, 4))} />);
  await act(async () => visible());
  expect(screen.queryAllByRole('button')).toHaveLength(0);
  expect(screen.queryByText(/I want to build/)).not.toBeInTheDocument();
});

it('builds the full-stack scene with one npm package per layer', async () => {
  const layered = ['frontend/meta-frameworks', 'auth/auth-frameworks', 'database/orm'];
  const search = async (labels: string[]) =>
    labels[0]?.startsWith('database/agent')
      ? pool().filter((h) => h.registry === 'mcp')
      : [hit({ registry: 'npm', name: `pkg-${labels[0]}`, repo: `o/${labels[0]}` })];
  const blocks = { ...blocksOf([], [], []), search };
  render(<AgentDemo blocks={blocks} />);
  await act(async () => visible());
  expect(await screen.findAllByText('pkg-frontend/meta-frameworks')).not.toHaveLength(0);
  for (const label of layered) expect(screen.getAllByText(`pkg-${label}`)).not.toHaveLength(0);
  expect(screen.getAllByText('payments')).not.toHaveLength(0);
  expect(screen.getAllByText(/full-stack web app with login/)).not.toHaveLength(0);
  expect(screen.getAllByText('Server s1')).not.toHaveLength(0);
});
