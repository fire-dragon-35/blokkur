import { render, screen } from '@testing-library/react';
import { expect, it } from 'vitest';
import { server } from '../../test/rows';
import { ServerDetail } from './ServerDetail';

it('lists every tool with its inputs, and links the packages', () => {
  render(
    <ServerDetail
      server={server({
        tools: [
          { name: 'search', description: 'Find things.', inputs: ['query', 'limit'] },
          { name: 'fetch', description: null, inputs: [] },
        ],
        packages: ['npm:@acme/search-mcp', 'oci:ghcr.io/acme/search'],
        repo_check: 'mismatch',
        declared_repos: ['other/repo'],
        unavailable: { scorecard: 'no data: not scanned by OpenSSF Scorecard' },
      })}
    />,
  );
  expect(screen.getByRole('heading', { level: 1, name: 'Search' })).toBeInTheDocument();
  expect(screen.getByText('2 tools')).toBeInTheDocument();
  expect(screen.getByText('Inputs: query, limit')).toBeInTheDocument();
  expect(screen.getByText('No description')).toBeInTheDocument();
  expect(screen.getByRole('link', { name: 'npm:@acme/search-mcp' })).toHaveAttribute(
    'href',
    '#/packages/npm/%40acme%2Fsearch-mcp',
  );
  expect(screen.getByText('oci:ghcr.io/acme/search')).not.toHaveAttribute('href');
  expect(screen.getByText('Mismatch: its package points at another repo')).toBeInTheDocument();
  expect(
    screen.getByText('No data from scorecard: no data: not scanned by OpenSSF Scorecard'),
  ).toBeInTheDocument();
});
