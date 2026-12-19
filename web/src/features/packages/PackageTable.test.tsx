import { act, fireEvent, render, screen, within } from '@testing-library/react';
import { expect, it, vi } from 'vitest';
import { pkg, stated } from '../../test/rows';
import { PackageTable } from './PackageTable';

const daysAgo = (days: number) => new Date(Date.now() - days * 86_400_000).toISOString();

it('keeps every field in the row as numbers with labelled icons, and flags problems', async () => {
  const writeText = vi.fn().mockResolvedValue(undefined);
  Object.assign(navigator, { clipboard: { writeText } });
  render(
    <PackageTable
      rows={[
        pkg({
          name: 'httpx',
          rank_score: 91,
          tier: 5,
          adoption_score: 88.4,
          security_score: 70,
          download_trend: 0.12,
          repo: 'encode/httpx',
          stars: 14200,
          forks: 850,
          dependents: 10363,
          dependent_repos: 16712,
          downloads_last_month: 212_400_000,
          last_push: daysAgo(3),
          commits_last_year: 403,
          version: '0.28.1',
          published: daysAgo(5),
          has_ci: true,
          ci_passing_ratio: 1,
          scorecard: 8.3,
          labels: ['http-client'],
          integrates_with: ['httpbin'],
          topics: ['http', 'python'],
        }),
        pkg({
          registry: 'npm',
          name: '@scope/tiny',
          rank_score: 12,
          known_vulnerabilities: 2,
          vulnerabilities_by_severity: { high: 1, low: 1 },
          download_trend: -0.032,
          has_ci: false,
          last_push: daysAgo(800),
        }),
      ]}
    />,
  );
  const [, first, second] = screen.getAllByRole('row');
  const row = within(first!);
  expect(row.getByText(stated('httpx'))).toHaveClass('t5');
  expect(row.getByText(stated('91'))).toBeInTheDocument();
  expect(row.getByRole('link', { name: 'httpx' })).toHaveAttribute('target', '_blank');
  expect(row.getByRole('link', { name: 'httpx' })).toHaveAttribute(
    'href',
    'https://github.com/encode/httpx',
  );
  await act(async () => {
    fireEvent.click(row.getByRole('button', { name: 'Copy pip install httpx' }));
  });
  expect(writeText).toHaveBeenCalledWith('pip install httpx');
  expect(row.getByText(stated('copied'))).toBeInTheDocument();
  expect(row.getByText(stated('212.40m downloads past 30 days'))).toBeInTheDocument();
  expect(row.getByText(stated('10.36k dependent packages'))).toBeInTheDocument();
  expect(row.getByText(stated('16.71k dependent repos'))).toBeInTheDocument();
  expect(row.getByText(stated('14.20k stars'))).toBeInTheDocument();
  expect(row.getByText(stated('850 forks'))).toBeInTheDocument();
  expect(row.getByText(stated('pushed to GitHub 3d ago'))).toBeInTheDocument();
  expect(row.getByText(stated('403 commits per year'))).toBeInTheDocument();
  expect(row.getByText(stated('v0.28.1 released 5d ago'))).toBeInTheDocument();
  expect(row.getByText(stated('100.00% CI passing'))).toBeInTheDocument();
  expect(row.getByText(stated('0 vulnerabilities'))).toBeInTheDocument();
  expect(row.getByText(stated('88/100'))).toBeInTheDocument();
  expect(row.getByText(stated('70/100'))).toBeInTheDocument();
  expect(row.getByText(stated('▲ 12.00% downloads past 90 days'))).toBeInTheDocument();
  expect(row.getByText(stated('8.30/10 Scorecard overall'))).toBeInTheDocument();
  expect(row.getByText(stated('httpbin'))).toBeInTheDocument();
  expect(row.getByText(stated('http-client'))).toBeInTheDocument();
  expect(row.getByText(stated('#http #python'))).toBeInTheDocument();
  expect(row.getByText(stated('MIT license'))).toBeInTheDocument();
  expect(row.getByText(stated('PyPI'))).toBeInTheDocument();
  expect(row.queryByText(/downloads a month/i)).not.toBeInTheDocument();

  const other = within(second!);
  expect(other.getByRole('button', { name: 'Copy npm install @scope/tiny' })).toBeInTheDocument();
  expect(other.queryByRole('link', { name: '@scope/tiny' })).not.toBeInTheDocument();
  expect(other.getByText(stated('▼ 3.20% downloads past 90 days'))).toBeInTheDocument();
  for (const problem of [
    '2 vulnerabilities: 1 high, 1 low',
    'no CI',
    'pushed to GitHub 2y ago, stale',
  ])
    expect(other.getByText(stated(problem)).closest('li')).toHaveClass(/problem/);
  expect(other.queryByText('—')).not.toBeInTheDocument();
});

it('never uses one icon in two different columns', () => {
  const { container } = render(
    <PackageTable
      rows={[
        pkg({
          name: 'full',
          repo: 'a/b',
          stars: 1,
          forks: 1,
          open_issues: 1,
          contributors: 1,
          dependents: 1,
          dependent_repos: 1,
          downloads_last_month: 1,
          download_trend: 0.1,
          last_push: daysAgo(1),
          published: daysAgo(1),
          commits_last_year: 1,
          has_ci: true,
          ci_passing_ratio: 1,
          coverage: 0.5,
          scorecard: 5,
          scorecard_ci_tests: 5,
          scorecard_maintained: 5,
          deprecated: true,
        }),
      ]}
    />,
  );
  const cells = [...container.querySelectorAll('tbody tr:first-child td')].slice(2);
  const seen = new Map<string, number>();
  const uses = new Map<string, number>();
  cells.forEach((cell, i) => {
    for (const p of cell.querySelectorAll('li:not(:first-child) svg path')) {
      const d = p.getAttribute('d') ?? '';
      expect(seen.get(d) ?? i).toBe(i);
      seen.set(d, i);
      uses.set(d, (uses.get(d) ?? 0) + 1);
    }
  });
  expect([...uses.values()].every((n) => n === 1)).toBe(true);
  expect(seen.size).toBeGreaterThan(10);
});
