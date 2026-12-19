import { render, screen, within } from '@testing-library/react';
import { expect, it } from 'vitest';
import { blocksOf, pkg, server } from '../../test/rows';
import { TopLists } from './TopLists';

it('lists five packages and five servers with links to the full lists', async () => {
  const packages = Array.from({ length: 8 }, (_, i) =>
    pkg({ name: `pkg-${i + 1}`, repo: `o/pkg-${i + 1}`, rank_score: 90 - i }),
  );
  const servers = Array.from({ length: 8 }, (_, i) =>
    server({ name: `srv-${i + 1}`, title: `srv-${i + 1}`, rank_score: 90 - i }),
  );
  render(<TopLists blocks={blocksOf(packages, servers)} />);
  const list = within(await screen.findByRole('region', { name: 'Top 5 packages' }));
  expect(list.getAllByRole('listitem')).toHaveLength(5);
  expect(list.getByText('pkg-5')).toBeInTheDocument();
  expect(list.queryByText('pkg-6')).not.toBeInTheDocument();
  expect(list.getByRole('link', { name: 'See all packages' })).toHaveAttribute(
    'href',
    '#/packages',
  );
  expect(list.getAllByRole('link')).toHaveLength(6);
  const mcp = within(await screen.findByRole('region', { name: 'Top 5 MCP servers' }));
  expect(await mcp.findAllByRole('listitem')).toHaveLength(5);
  expect(mcp.getByRole('link', { name: 'See all MCP servers' })).toHaveAttribute('href', '#/mcp');
  expect(await screen.findAllByText('8 total listed')).toHaveLength(2);
});
