import { render, screen, within } from '@testing-library/react';
import { expect, it } from 'vitest';
import { server, stated } from '../../test/rows';
import { ServerTable } from './ServerTable';

it('shows hosting and keys in the lead column', () => {
  render(
    <ServerTable
      rows={[
        server({
          env_vars: ['ACME_KEY'],
          hosting: 'remote',
          repo: 'acme/search',
          packages: ['npm:@acme/search-mcp', 'pypi:acme-search'],
        }),
        server({ name: 'solo/meh', title: null, in_registry: false, hosting: 'local' }),
      ]}
    />,
  );
  const [, first, second] = screen.getAllByRole('row');
  const row = within(first!);
  expect(row.getByText(stated('needs ACME_KEY'))).toBeInTheDocument();
  expect(row.getByText(stated('remote'))).toBeInTheDocument();
  expect(row.getByRole('link', { name: 'Search' })).toHaveAttribute(
    'href',
    'https://github.com/acme/search',
  );
  expect(row.getByRole('button', { name: 'Copy npx -y @acme/search-mcp' })).toBeInTheDocument();
  expect(row.getByRole('button', { name: 'Copy uvx acme-search' })).toBeInTheDocument();
  const other = within(second!);
  expect(other.getAllByText('solo/meh')[0]).toBeInTheDocument();
  expect(other.getByText(stated('not in registry'))).toBeInTheDocument();
  expect(other.getAllByText('no package, downloads counted as neutral')[0]).toBeInTheDocument();
  expect(other.getByText(stated('no keys needed'))).toBeInTheDocument();
});
