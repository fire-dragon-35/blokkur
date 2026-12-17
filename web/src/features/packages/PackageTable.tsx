import { Stack } from '@frame/core';
import { Badge, Table, Text, type Column } from '@frame/ui';
import { ScoreRing } from '../../components/ScoreRing';
import { StatList } from '../../components/StatList';
import { TierName } from '../../components/TierName';
import type { PackageRow } from '../../data/types';
import { ago, count, decimal, percent, text, yesNo } from '../../lib/format';
import { packageHref } from '../../lib/route';
import styles from './PackageTable.module.css';

const REGISTRY: Record<string, string> = { pypi: 'PyPI', npm: 'npm' };

export const registryLabel = (registry: string) => REGISTRY[registry] ?? registry;

const columns: Column<PackageRow>[] = [
  {
    key: 'package',
    header: 'Package',
    cell: (p) => (
      <Stack gap={1} className={styles.lead}>
        <Stack direction="row" gap={2} align="center" wrap>
          <TierName name={p.name} score={p.rank_score} href={packageHref(p.registry, p.name)} />
          <Text size="xs" tone="secondary">
            {text(p.version)}
          </Text>
          <Badge shape="pill">{registryLabel(p.registry)}</Badge>
          {p.deprecated && <Badge shape="pill">Deprecated</Badge>}
        </Stack>
        {p.description && (
          <Text tone="secondary" as="p">
            {p.description}
          </Text>
        )}
        <Stack direction="row">
          <Badge shape="pill">{installCommand(p.registry, p.name)}</Badge>
        </Stack>
        <Text size="xs" tone="secondary">
          {text(p.license)}
          {p.repo && (
            <>
              {' · '}
              <a href={repoUrl(p.repo_host, p.repo)}>{p.repo}</a>
            </>
          )}
        </Text>
      </Stack>
    ),
  },
  { key: 'score', header: 'Rank score', cell: (p) => <ScoreRing score={p.rank_score} /> },
  {
    key: 'downloads',
    header: 'Downloads',
    cell: (p) => <StatList items={[['Per month', count(p.downloads_last_month)]]} />,
  },
  {
    key: 'used',
    header: 'Used by',
    cell: (p) => (
      <StatList
        items={[
          ['Packages', count(p.dependents)],
          ['Directly', count(p.dependents_direct)],
        ]}
      />
    ),
  },
  {
    key: 'repo',
    header: 'Repository',
    cell: (p) => (
      <StatList
        items={[
          ['Stars', count(p.stars)],
          ['Forks', count(p.forks)],
          ['Open issues', count(p.open_issues)],
          ['Contributors', count(p.contributors)],
        ]}
      />
    ),
  },
  {
    key: 'activity',
    header: 'Activity',
    cell: (p) => (
      <StatList
        items={[
          ['Last push', ago(p.last_push)],
          ['Commits, 1y', count(p.commits_last_year)],
          ['Release', text(p.latest_release)],
          ['Published', ago(p.published)],
        ]}
      />
    ),
  },
  {
    key: 'tests',
    header: 'Tests',
    cell: (p) => (
      <StatList
        items={[
          ['CI', yesNo(p.has_ci)],
          ['Passing', percent(p.ci_passing_ratio)],
          ['Coverage', percent(p.coverage)],
          ['Scorecard CI-Tests', count(p.scorecard_ci_tests)],
        ]}
      />
    ),
  },
  {
    key: 'security',
    header: 'Security',
    cell: (p) => (
      <StatList
        items={[
          ['Scorecard', decimal(p.scorecard)],
          ['Maintained', count(p.scorecard_maintained)],
          ['Vulnerabilities', count(p.known_vulnerabilities)],
        ]}
      />
    ),
  },
];

export function installCommand(registry: string, name: string): string {
  return registry === 'npm' ? `npm install ${name}` : `pip install ${name}`;
}

export function repoUrl(host: string | null, repo: string): string {
  return `https://${host === 'gitlab' ? 'gitlab.com' : 'github.com'}/${repo}`;
}

export function PackageTable({ rows }: { rows: PackageRow[] }) {
  return (
    <Table
      caption="Sorted by rank score"
      captionHidden
      columns={columns}
      rows={rows}
      rowKey={(p) => `${p.registry}:${p.name}`}
    />
  );
}
