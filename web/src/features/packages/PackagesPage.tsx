import { Page, Panel, Stack } from '@frame/core';
import { Heading, Text } from '@frame/ui';
import { LoadState } from '../../components/LoadState';
import { TierLegend } from '../../components/TierLegend';
import type { Blocks } from '../../data/client';
import { useLoad } from '../../data/useLoad';
import { ago, latest } from '../../lib/format';
import { PackageTable } from './PackageTable';

export function PackagesPage({ blocks }: { blocks: Blocks }) {
  const state = useLoad(blocks.packages, 'packages');
  return (
    <Page>
      <Page.Header>
        <Heading level={1}>Packages</Heading>
        <Text tone="secondary">
          PyPI and npm packages with their usage, maintenance, tests and security in one row.
        </Text>
      </Page.Header>
      <Page.Content>
        <LoadState
          state={state}
          empty={(rows) => rows.length === 0}
          emptyText="No packages yet. Run python -m blokkur sync to collect them."
        >
          {(rows) => (
            <Stack gap={3}>
              <Panel flush>
                <PackageTable rows={rows} />
              </Panel>
              <Stack gap={2}>
                <TierLegend what="the rank score" />
                <Text size="xs" tone="secondary">
                  Rank score: popularity 50% (stars and downloads, log scale), Scorecard 20%, CI
                  10%, freshness 20%. An ordering aid, not the final blokkur score.
                </Text>
                <Text size="xs" tone="secondary">
                  Sources: pypi.org, npm, pypistats.org, deps.dev (versions, advisories, OpenSSF
                  Scorecard), GitHub and GitLab. {rows.length} packages, updated {ago(latest(rows))}{' '}
                  ago.
                </Text>
              </Stack>
            </Stack>
          )}
        </LoadState>
      </Page.Content>
    </Page>
  );
}
