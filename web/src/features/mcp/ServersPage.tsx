import { Page, Panel, Stack } from '@frame/core';
import { Heading, Text } from '@frame/ui';
import { LoadState } from '../../components/LoadState';
import { TierLegend } from '../../components/TierLegend';
import type { Blocks } from '../../data/client';
import { useLoad } from '../../data/useLoad';
import { ago, latest } from '../../lib/format';
import { ServerTable } from './ServerTable';

export function ServersPage({ blocks }: { blocks: Blocks }) {
  const state = useLoad(blocks.servers, 'servers');
  return (
    <Page>
      <Page.Header>
        <Heading level={1}>MCP servers</Heading>
        <Text tone="secondary">
          What each server does, and whether it is used, maintained, tested and safe to build on.
        </Text>
      </Page.Header>
      <Page.Content>
        <LoadState
          state={state}
          empty={(rows) => rows.length === 0}
          emptyText="No MCP servers yet. Run python -m blokkur sync to collect them."
        >
          {(rows) => (
            <Stack gap={3}>
              <Panel flush>
                <ServerTable rows={rows} />
              </Panel>
              <Stack gap={2}>
                <TierLegend what="the rank score" />
                <Text size="xs" tone="secondary">
                  Rank score: popularity 40% (stars and downloads, log scale), Scorecard 20%, CI
                  10%, freshness 20%, tool quality 10%. A server whose packages point at another
                  repo keeps 30%. An ordering aid, not the final blokkur score.
                </Text>
                <Text size="xs" tone="secondary">
                  Server list, tools and tool quality (how well each tool is described, 0 to 5):{' '}
                  <a href="https://glama.ai">Glama</a>. Packages: the official MCP Registry. Also
                  npm, pypistats.org, deps.dev and GitHub. {rows.length} servers, updated{' '}
                  {ago(latest(rows))} ago.
                </Text>
              </Stack>
            </Stack>
          )}
        </LoadState>
      </Page.Content>
    </Page>
  );
}
