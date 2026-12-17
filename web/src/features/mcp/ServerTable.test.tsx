import { render, screen, within } from '@testing-library/react';
import { expect, it } from 'vitest';
import { server } from '../../test/rows';
import { ServerTable } from './ServerTable';

const tools = Array.from({ length: 5 }, (_, i) => ({
  name: `tool_${i}`,
  description: i === 1 ? null : `Does thing ${i}.`,
  inputs: [],
}));

it('says what each server does and links to Glama', () => {
  render(
    <ServerTable
      rows={[
        server({
          tools,
          tool_quality: 4.25,
          env_vars: ['ACME_KEY'],
          official: true,
          hosting: 'remote-capable',
        }),
        server({ name: 'solo/meh', title: null, in_registry: false, hosting: 'local-only' }),
      ]}
    />,
  );
  const [, first, second] = screen.getAllByRole('row');
  const row = within(first!);
  expect(row.getByText('5 tools')).toBeInTheDocument();
  expect(row.getByText('Quality 4.25 of 5')).toBeInTheDocument();
  expect(row.getByText('tool_0')).toBeInTheDocument();
  expect(row.getByText('No description')).toBeInTheDocument();
  expect(row.queryByText('tool_3')).not.toBeInTheDocument();
  expect(row.getByRole('link', { name: '2 more tools' })).toHaveAttribute(
    'href',
    '#/mcp/io.github.acme%2Fsearch',
  );
  expect(row.getByText('Needs ACME_KEY')).toBeInTheDocument();
  expect(row.getByText('Remote')).toBeInTheDocument();
  expect(row.getByText('Official')).toBeInTheDocument();
  expect(row.getByRole('link', { name: 'View on Glama' })).toHaveAttribute(
    'href',
    'https://glama.ai/mcp/servers/acme/search',
  );
  const other = within(second!);
  expect(other.getByText('solo/meh', { selector: 'a span' })).toBeInTheDocument();
  expect(other.getByText('Not in registry')).toBeInTheDocument();
  expect(other.getByText('No package')).toBeInTheDocument();
  expect(other.getByText('No keys needed')).toBeInTheDocument();
});
