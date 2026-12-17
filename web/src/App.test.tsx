import { act, render, screen } from '@testing-library/react';
import { afterEach, beforeAll, expect, it } from 'vitest';
import { App } from './App';
import { blocksOf, pkg, server } from './test/rows';

const blocks = blocksOf([pkg({ name: 'httpx', rank_score: 91 })], [server({ title: 'Search' })]);

const go = async (hash: string) => {
  await act(async () => {
    location.hash = hash;
    dispatchEvent(new HashChangeEvent('hashchange'));
  });
};

beforeAll(() => {
  window.scrollTo = () => undefined;
});

afterEach(() => {
  location.hash = '';
});

it('routes between the lists and the detail pages', async () => {
  render(<App blocks={blocks} />);
  expect(await screen.findByRole('link', { name: 'httpx' })).toBeInTheDocument();
  expect(screen.getAllByRole('link', { name: 'Packages', current: 'page' })).toHaveLength(2);

  await go('#/mcp');
  expect(await screen.findByRole('link', { name: 'Search' })).toBeInTheDocument();
  expect(screen.getAllByRole('link', { name: 'MCP servers', current: 'page' })).toHaveLength(2);

  await go('#/mcp/io.github.acme%2Fsearch');
  expect(await screen.findByRole('heading', { level: 1, name: 'Search' })).toBeInTheDocument();

  await go('#/packages/pypi/missing');
  expect(await screen.findByText('blokkur has no package by that name yet.')).toBeInTheDocument();
});

it('says when there is no data yet', async () => {
  render(<App blocks={blocksOf([], [])} />);
  expect(
    await screen.findByText('No packages yet. Run python -m blokkur sync to collect them.'),
  ).toBeInTheDocument();
});

it('shows a load error instead of an empty page', async () => {
  const failing = { ...blocks, packages: () => Promise.reject(new Error('offline')) };
  render(<App blocks={failing} />);
  expect(await screen.findByRole('alert')).toHaveTextContent('Could not load the data: offline');
});
