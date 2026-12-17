import { Grid, Page, Panel, Stack } from '@frame/core';
import { Heading, Text } from '@frame/ui';
import { Cube } from '../../components/Cube';
import { ScoreRing } from '../../components/ScoreRing';
import { StatList } from '../../components/StatList';
import { toolsOf, type ServerRow } from '../../data/types';
import { decimal, text, tier, yesNo } from '../../lib/format';
import { packageHref, serversHref } from '../../lib/route';
import { hostingLabel, ServerBadges } from '../mcp/ServerTable';
import { repoUrl } from '../packages/PackageTable';
import { SignalPanels } from './SignalPanels';
import styles from './ServerDetail.module.css';

const REPO_CHECK: Record<string, string> = {
  verified: 'Verified: its package points at the same repo',
  mismatch: 'Mismatch: its package points at another repo',
  unknown: 'Unknown: nothing to compare',
};

function PackageLink({ id }: { id: string }) {
  const [registry, ...rest] = id.split(':');
  const name = rest.join(':');
  return registry === 'npm' || registry === 'pypi' ? (
    <a href={packageHref(registry, name)}>{id}</a>
  ) : (
    <>{id}</>
  );
}

export function ServerDetail({ server }: { server: ServerRow }) {
  const tools = toolsOf(server);
  return (
    <Page>
      <Page.Header>
        <Text size="xs">
          <a href={serversHref}>MCP servers</a>
        </Text>
        <Stack direction="row" gap={2} align="center" wrap>
          <Cube tier={tier(server.rank_score)} size={16} />
          <Heading level={1}>{server.title ?? server.name}</Heading>
          <Text tone="secondary">{text(server.server_version)}</Text>
        </Stack>
        <Text size="xs" tone="secondary">
          {server.name}
        </Text>
        {server.description && (
          <Text as="p" tone="secondary">
            {server.description}
          </Text>
        )}
        <ServerBadges server={server} />
        <Stack direction="row" gap={4} align="center" wrap>
          <ScoreRing score={server.rank_score} />
          <Text size="xs" tone="secondary">
            {text(server.license)}
            {server.repo && (
              <>
                {' · '}
                <a href={repoUrl(server.repo_host, server.repo)}>{server.repo}</a>
              </>
            )}
            {' · '}
            <a href={server.glama_url}>View on Glama</a>
          </Text>
        </Stack>
      </Page.Header>
      <Page.Content>
        <Grid gap={4}>
          <Grid.Item span={{ base: 12, lg: 8 }}>
            <Panel>
              <Stack gap={3}>
                <Stack direction="row" justify="between" gap={3} wrap>
                  <Heading level={2}>
                    {tools.length} {tools.length === 1 ? 'tool' : 'tools'}
                  </Heading>
                  <Text size="xs" tone="secondary">
                    Quality {decimal(server.tool_quality)} of 5, from Glama
                  </Text>
                </Stack>
                {tools.length === 0 ? (
                  <Text tone="secondary">Glama lists no tools for this server.</Text>
                ) : (
                  <Stack as="ul" gap={3} className={styles.list}>
                    {tools.map((t) => (
                      <Stack as="li" key={t.name} gap={1}>
                        <Text size="md" weight="medium">
                          {t.name}
                        </Text>
                        <Text tone="secondary">{t.description ?? 'No description'}</Text>
                        {t.inputs.length > 0 && (
                          <Text size="xs" tone="secondary">
                            Inputs: {t.inputs.join(', ')}
                          </Text>
                        )}
                      </Stack>
                    ))}
                  </Stack>
                )}
              </Stack>
            </Panel>
          </Grid.Item>
          <Grid.Item span={{ base: 12, lg: 4 }}>
            <Stack gap={4}>
              <Panel>
                <Stack gap={3}>
                  <Heading level={2}>Setup</Heading>
                  <StatList
                    items={[
                      ['Runs', hostingLabel(server)],
                      ['Official', yesNo(server.official)],
                      ['In the official registry', yesNo(server.in_registry)],
                    ]}
                  />
                  <Stack gap={1}>
                    <Text size="xs" tone="secondary">
                      Keys it needs
                    </Text>
                    <Text>{server.env_vars?.length ? server.env_vars.join(', ') : 'None'}</Text>
                  </Stack>
                  <Stack gap={1}>
                    <Text size="xs" tone="secondary">
                      Packages
                    </Text>
                    {server.packages.length ? (
                      server.packages.map((p) => (
                        <Text key={p}>
                          <PackageLink id={p} />
                        </Text>
                      ))
                    ) : (
                      <Text>None published</Text>
                    )}
                  </Stack>
                </Stack>
              </Panel>
              <Panel>
                <Stack gap={3}>
                  <Heading level={2}>Repo check</Heading>
                  <Text>{REPO_CHECK[server.repo_check] ?? server.repo_check}</Text>
                  {server.declared_repos?.length ? (
                    <Text size="xs" tone="secondary">
                      Packages declare: {server.declared_repos.join(', ')}
                    </Text>
                  ) : null}
                </Stack>
              </Panel>
            </Stack>
          </Grid.Item>
        </Grid>
        <SignalPanels row={server} />
      </Page.Content>
    </Page>
  );
}
