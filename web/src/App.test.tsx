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

it('switches between the two lists, with no links into rows', async () => {
  render(<App blocks={blocks} />);
  await go('#/packages');
  expect(await screen.findByText('httpx')).toBeInTheDocument();
  expect(screen.queryByRole('link', { name: 'httpx' })).not.toBeInTheDocument();
  expect(screen.getAllByRole('link', { name: 'Packages', current: 'page' })).toHaveLength(2);

  await go('#/mcp');
  expect(await screen.findByText('Search')).toBeInTheDocument();
  expect(screen.getAllByRole('link', { name: 'MCP servers', current: 'page' })).toHaveLength(2);
});

it('has a How it works page with the score and its components', async () => {
  render(<App blocks={blocks} />);
  await go('#/how');
  expect(
    await screen.findByRole('heading', { name: 'How it works', level: 1 }),
  ).toBeInTheDocument();
  expect(screen.getAllByRole('link', { name: 'How it works', current: 'page' })).toHaveLength(2);
  for (const part of ['Score', 'Tiers', 'Components'])
    expect(screen.getByRole('heading', { name: part, level: 2 })).toBeInTheDocument();
});

it('has a Sources page with every source and the ecosyste.ms licence', async () => {
  render(<App blocks={blocks} />);
  await go('#/sources');
  expect(
    await screen.findByRole('heading', { name: 'Sources and licences', level: 1 }),
  ).toBeInTheDocument();
  expect(screen.queryByRole('link', { name: 'Glama' })).not.toBeInTheDocument();
  expect(screen.getAllByRole('link', { name: 'ecosyste.ms' })).toHaveLength(2);
  expect(screen.getByRole('link', { name: 'CC BY-SA 4.0' })).toBeInTheDocument();
});

it('keeps the formula off the packages page', async () => {
  render(<App blocks={blocks} />);
  await go('#/packages');
  await screen.findByText('httpx');
  expect(screen.queryByText(/Score = 35%/)).not.toBeInTheDocument();
  expect(screen.queryByText(/Missing core data/)).not.toBeInTheDocument();
});

it('says when there is no data yet', async () => {
  render(<App blocks={blocksOf([], [])} />);
  await go('#/packages');
  expect(
    await screen.findByText('No packages yet. Run python -m blokkur sync to collect them.'),
  ).toBeInTheDocument();
});

it('shows a load error instead of an empty page', async () => {
  const failing = { ...blocks, packages: () => Promise.reject(new Error('offline')) };
  render(<App blocks={failing} />);
  await go('#/packages');
  expect(await screen.findByRole('alert')).toHaveTextContent('Could not load the data: offline');
});

it('pages through the list ten rows at a time', async () => {
  const many = Array.from({ length: 25 }, (_, i) =>
    pkg({ name: `pkg-${String(i + 1).padStart(2, '0')}`, rank_score: 100 - i }),
  );
  render(<App blocks={blocksOf(many, [])} />);
  await go('#/packages');
  expect(await screen.findByText('pkg-01')).toBeInTheDocument();
  expect(screen.queryByText('pkg-11')).not.toBeInTheDocument();
  expect(screen.getByText('Page 1 of 3')).toBeInTheDocument();
  expect(screen.getByRole('button', { name: '‹ Prev' })).toBeDisabled();

  await act(async () => screen.getByRole('button', { name: 'Next ›' }).click());
  await act(async () => dispatchEvent(new HashChangeEvent('hashchange')));
  expect(location.hash).toBe('#/packages?page=2');
  expect(await screen.findByText('pkg-11')).toBeInTheDocument();
  expect(screen.getByText('pkg-20')).toBeInTheDocument();
  expect(screen.queryByText('pkg-10')).not.toBeInTheDocument();
  expect(screen.queryByText('pkg-21')).not.toBeInTheDocument();
});

it('shows the landing page with the hero and five rows', async () => {
  const many = Array.from({ length: 12 }, (_, i) =>
    pkg({ name: `pkg-${i + 1}`, rank_score: 90 - i }),
  );
  render(<App blocks={blocksOf(many, [])} />);
  expect(
    screen.getByRole('heading', { name: 'Package and MCP server lists for your agent' }),
  ).toBeInTheDocument();
  expect(await screen.findByText('pkg-5')).toBeInTheDocument();
  expect(screen.queryByText('pkg-6')).not.toBeInTheDocument();
});

it('redirects an old #/?page=3 link to the package list', async () => {
  location.hash = '#/?page=3';
  render(<App blocks={blocks} />);
  expect(location.hash).toBe('#/packages?page=3');
});
