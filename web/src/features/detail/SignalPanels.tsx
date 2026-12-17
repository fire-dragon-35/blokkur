import { Grid, Panel, Stack } from '@frame/core';
import { Heading, Text } from '@frame/ui';
import { StatList, type Stat } from '../../components/StatList';
import { issuesOf, type Signals } from '../../data/types';
import { ago, count, decimal, percent, text, yesNo } from '../../lib/format';

function Section({ title, items }: { title: string; items: Stat[] }) {
  return (
    <Grid.Item span={{ base: 12, md: 6, lg: 3 }}>
      <Panel>
        <Stack gap={3}>
          <Heading level={2}>{title}</Heading>
          <StatList items={items} />
        </Stack>
      </Panel>
    </Grid.Item>
  );
}

export function SignalPanels({ row }: { row: Signals }) {
  const unavailable = issuesOf(row.unavailable);
  const errors = issuesOf(row.errors);
  return (
    <Grid gap={4}>
      <Section
        title="Usage"
        items={[
          ['Downloads per month', count(row.downloads_last_month)],
          ['Used by packages', count(row.dependents)],
          ['Used directly', count(row.dependents_direct)],
          ['Stars', count(row.stars)],
          ['Forks', count(row.forks)],
        ]}
      />
      <Section
        title="Maintenance"
        items={[
          ['Last push', ago(row.last_push)],
          ['Latest release', text(row.latest_release)],
          ['Commits, last year', count(row.commits_last_year)],
          ['Contributors', count(row.contributors)],
          ['Open issues', count(row.open_issues)],
          ['Archived', yesNo(row.archived)],
        ]}
      />
      <Section
        title="Tests"
        items={[
          ['CI', yesNo(row.has_ci)],
          ['Runs passing', percent(row.ci_passing_ratio)],
          ['Coverage', percent(row.coverage)],
          ['Scorecard CI-Tests', count(row.scorecard_ci_tests)],
        ]}
      />
      <Section
        title="Security"
        items={[
          ['Scorecard', decimal(row.scorecard)],
          ['Scorecard Maintained', count(row.scorecard_maintained)],
          ['Known vulnerabilities', count(row.known_vulnerabilities)],
          ['Deprecated', yesNo(row.deprecated)],
        ]}
      />
      <Grid.Item span={12}>
        <Panel>
          <Stack gap={2}>
            <Heading level={2}>Data status</Heading>
            {unavailable.length === 0 && errors.length === 0 && (
              <Text tone="secondary">Every source answered.</Text>
            )}
            {unavailable.map(([source, reason]) => (
              <Text key={`u-${source}`} tone="secondary">
                No data from {source}: {reason}
              </Text>
            ))}
            {errors.map(([source, reason]) => (
              <Text key={`e-${source}`}>
                {source} failed: {reason}
              </Text>
            ))}
            <Text size="xs" tone="secondary">
              Updated {ago(row.updated_at)} ago.
            </Text>
          </Stack>
        </Panel>
      </Grid.Item>
    </Grid>
  );
}
