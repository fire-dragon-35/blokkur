import { render, screen, within } from '@testing-library/react';
import { expect, it } from 'vitest';
import { pkg } from '../../test/rows';
import { PackageTable } from './PackageTable';

it('shows each package with its tier, links and stats in one row', () => {
  render(
    <PackageTable
      rows={[
        pkg({
          name: 'httpx',
          rank_score: 91,
          repo: 'encode/httpx',
          stars: 14200,
          downloads_last_month: 212_400_000,
        }),
        pkg({ registry: 'npm', name: '@scope/tiny', rank_score: 12 }),
      ]}
    />,
  );
  const [, first, second] = screen.getAllByRole('row');
  const name = within(first!).getByText('httpx');
  expect(name).toHaveClass('t6');
  expect(name.closest('a')).toHaveAttribute('href', '#/packages/pypi/httpx');
  expect(within(first!).getByRole('link', { name: 'encode/httpx' })).toHaveAttribute(
    'href',
    'https://github.com/encode/httpx',
  );
  expect(within(first!).getByText('pip install httpx')).toBeInTheDocument();
  expect(within(second!).getByText('npm install @scope/tiny')).toBeInTheDocument();
  expect(within(first!).getByText('212.40m')).toBeInTheDocument();
  expect(within(first!).getByText('14.20k')).toBeInTheDocument();
  expect(within(second!).getByText('@scope/tiny')).toHaveClass('t1');
  expect(within(second!).getByText('npm')).toBeInTheDocument();
  expect(within(second!).getAllByText('—').length).toBeGreaterThan(5);
});
