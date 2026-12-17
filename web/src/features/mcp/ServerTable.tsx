import { Stack } from '@frame/core';
import { Badge, Table, Text, type Column } from '@frame/ui';
import { ScoreRing } from '../../components/ScoreRing';
import { StatList } from '../../components/StatList';
import { TierName } from '../../components/TierName';
import { toolsOf, type ServerRow } from '../../data/types';
import { ago, count, decimal, percent, yesNo } from '../../lib/format';
import { serverHref } from '../../lib/route';
import styles from './ServerTable.module.css';

const SHOWN_TOOLS = 3;

const HOSTING: Record<string, string> = {
  'remote-capable': 'Remote',
  hybrid: 'Remote or local',
  'local-only': 'Local',
};

export const hostingLabel = (s: Pick<ServerRow, 'hosting' | 'hosted'>) =>
  (s.hosting && HOSTING[s.hosting]) ?? (s.hosted ? 'Remote' : 'Local');

export function ServerBadges({ server }: { server: ServerRow }) {
  return (
    <Stack direction="row" gap={1} wrap>
      <Badge shape="pill">{hostingLabel(server)}</Badge>
      {server.official && <Badge shape="pill">Official</Badge>}
      {!server.in_registry && <Badge shape="pill">Not in registry</Badge>}
      {server.glama_deprecated && <Badge shape="pill">Deprecated</Badge>}
      {server.repo_check === 'mismatch' && <Badge shape="pill">Repo mismatch</Badge>}
    </Stack>
  );
}

function Tools({ server }: { server: ServerRow }) {
  const tools = toolsOf(server);
  const more = tools.length - SHOWN_TOOLS;
  return (
    <Stack gap={2}>
      <Stack direction="row" justify="between" gap={3}>
        <Text size="md">
          {tools.length} {tools.length === 1 ? 'tool' : 'tools'}
        </Text>
        <Text size="xs" tone="secondary" nowrap>
          Quality {decimal(server.tool_quality)} of 5
        </Text>
      </Stack>
      {tools.length > 0 && (
        <Stack as="ul" gap={2} className={styles.tools}>
          {tools.slice(0, SHOWN_TOOLS).map((t) => (
            <Stack as="li" key={t.name} gap={1}>
              <Text>{t.name}</Text>
              <Text size="xs" tone="secondary">
                {t.description ?? 'No description'}
              </Text>
            </Stack>
          ))}
        </Stack>
      )}
      {more > 0 && (
        <Text size="xs">
          <a href={serverHref(server.name)}>
            {more} more {more === 1 ? 'tool' : 'tools'}
          </a>
        </Text>
      )}
      <Text size="xs" tone="secondary">
        {server.env_vars?.length ? `Needs ${server.env_vars.join(', ')}` : 'No keys needed'}
      </Text>
    </Stack>
  );
}

const columns: Column<ServerRow>[] = [
  {
    key: 'server',
    header: 'Server',
    cell: (s) => (
      <Stack gap={1} className={styles.lead}>
        <TierName name={s.title ?? s.name} score={s.rank_score} href={serverHref(s.name)} />
        <Text size="xs" tone="secondary">
          {s.name}
        </Text>
        {s.description && (
          <Text tone="secondary" as="p">
            {s.description}
          </Text>
        )}
        <ServerBadges server={s} />
        <Text size="xs">
          <a href={s.glama_url}>View on Glama</a>
        </Text>
      </Stack>
    ),
  },
  {
    key: 'tools',
    header: 'What it does',
    cell: (s) => (
      <div className={styles.what}>
        <Tools server={s} />
      </div>
    ),
  },
  { key: 'score', header: 'Rank score', cell: (s) => <ScoreRing score={s.rank_score} /> },
  {
    key: 'downloads',
    header: 'Downloads',
    cell: (s) => (
      <StatList
        items={[['Per month', s.packages.length ? count(s.downloads_last_month) : 'No package']]}
      />
    ),
  },
  {
    key: 'repo',
    header: 'Repository',
    cell: (s) => (
      <StatList
        items={[
          ['Stars', count(s.stars)],
          ['Forks', count(s.forks)],
          ['Open issues', count(s.open_issues)],
          ['Contributors', count(s.contributors)],
          ['Last push', ago(s.last_push)],
        ]}
      />
    ),
  },
  {
    key: 'tests',
    header: 'Tests',
    cell: (s) => (
      <StatList
        items={[
          ['CI', yesNo(s.has_ci)],
          ['Passing', percent(s.ci_passing_ratio)],
          ['Scorecard CI-Tests', count(s.scorecard_ci_tests)],
        ]}
      />
    ),
  },
  {
    key: 'security',
    header: 'Security',
    cell: (s) => (
      <StatList
        items={[
          ['Scorecard', decimal(s.scorecard)],
          ['Maintained', count(s.scorecard_maintained)],
          ['Vulnerabilities', count(s.known_vulnerabilities)],
        ]}
      />
    ),
  },
];

export function ServerTable({ rows }: { rows: ServerRow[] }) {
  return (
    <Table
      caption="Sorted by rank score"
      captionHidden
      columns={columns}
      rows={rows}
      rowKey={(s) => s.name}
    />
  );
}
