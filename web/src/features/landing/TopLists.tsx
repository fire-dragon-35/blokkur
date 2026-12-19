import { Grid, Heading, Stack, Text } from '../../ui';
import { LoadState } from '../../components/LoadState';
import { TierName } from '../../components/TierName';
import { TOP_SIZE, type BlocksRepository } from '../../data/blocks-contract';
import { useLoad, type Load } from '../../data/use-load';
import { count, score } from '../../lib/format';
import { repoUrl } from '../../lib/repo-url';
import { packagesHref, serversHref } from '../../lib/route';
import { registryLabel } from '../packages/internal/registry-label';
import styles from './Landing.module.css';

interface Ranked {
  registry: string;
  name: string;
  title?: string | null;
  rank_score: number | null;
  tier: number | null;
  repo: string | null;
  repo_host: string | null;
}

interface Top {
  rows: Ranked[];
  total: number;
}

function TopList({
  title,
  id,
  state,
  href,
  all,
  listed,
}: {
  title: string;
  id: string;
  state: Load<Top>;
  href: string;
  all: string;
  listed: string;
}) {
  return (
    <Stack as="section" aria-labelledby={id}>
      <Heading level={2} id={id}>
        {title}
      </Heading>
      <LoadState state={state} empty={(slice) => slice.rows.length === 0}>
        {(slice) => (
          <Stack as="ol" gap="line" className={styles.list}>
            {slice.rows.map((row) => (
              <li key={`${row.registry}:${row.name}`}>
                <Grid gap="line">
                  <Grid.Item span={8} className={styles.name}>
                    <TierName
                      name={row.title ?? row.name}
                      tier={row.tier}
                      href={row.repo ? repoUrl(row.repo_host, row.repo) : undefined}
                    />
                  </Grid.Item>
                  <Grid.Item span={2}>
                    <Text tone="secondary">{registryLabel(row.registry)}</Text>
                  </Grid.Item>
                  <Grid.Item span={2}>
                    <Text>{score(row.rank_score)}</Text>
                  </Grid.Item>
                </Grid>
              </li>
            ))}
          </Stack>
        )}
      </LoadState>
      <Text tone="secondary">{listed} total listed</Text>
      <Text>
        <a href={href}>{all}</a>
      </Text>
    </Stack>
  );
}

export function TopLists({ blocks }: { blocks: BlocksRepository }) {
  const packages = useLoad(() => blocks.packages(1, TOP_SIZE), 'top:packages');
  const servers = useLoad(() => blocks.servers(1, TOP_SIZE), 'top:servers');
  const total = (state: Load<Top>) => (state.status === 'ready' ? count(state.data.total) : '—');
  return (
    <Stack>
      <Grid>
        <Grid.Item mdSpan={6}>
          <TopList
            title="Top 5 packages"
            id="top-packages"
            state={packages}
            listed={total(packages)}
            href={packagesHref}
            all="See all packages"
          />
        </Grid.Item>
        <Grid.Item mdSpan={6}>
          <TopList
            title="Top 5 MCP servers"
            id="top-servers"
            state={servers}
            listed={total(servers)}
            href={serversHref}
            all="See all MCP servers"
          />
        </Grid.Item>
      </Grid>
    </Stack>
  );
}
