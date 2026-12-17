import { Page, Stack } from '@frame/core';
import { Badge, Heading, Text } from '@frame/ui';
import { Cube } from '../../components/Cube';
import { ScoreRing } from '../../components/ScoreRing';
import type { PackageRow } from '../../data/types';
import { text, tier } from '../../lib/format';
import { packagesHref } from '../../lib/route';
import { registryLabel, repoUrl } from '../packages/PackageTable';
import { SignalPanels } from './SignalPanels';

export function PackageDetail({ pkg }: { pkg: PackageRow }) {
  return (
    <Page>
      <Page.Header>
        <Text size="xs">
          <a href={packagesHref}>Packages</a>
        </Text>
        <Stack direction="row" gap={2} align="center" wrap>
          <Cube tier={tier(pkg.rank_score)} size={16} />
          <Heading level={1}>{pkg.name}</Heading>
          <Text tone="secondary">{text(pkg.version)}</Text>
          <Badge shape="pill">{registryLabel(pkg.registry)}</Badge>
          {pkg.deprecated && <Badge shape="pill">Deprecated</Badge>}
        </Stack>
        {pkg.description && (
          <Text as="p" tone="secondary">
            {pkg.description}
          </Text>
        )}
        {pkg.deprecated_reason && <Text as="p">Deprecated: {pkg.deprecated_reason}</Text>}
        <Stack direction="row" gap={4} align="center" wrap>
          <ScoreRing score={pkg.rank_score} />
          <Text size="xs" tone="secondary">
            {text(pkg.license)}
            {pkg.repo && (
              <>
                {' · '}
                <a href={repoUrl(pkg.repo_host, pkg.repo)}>{pkg.repo}</a>
              </>
            )}
          </Text>
        </Stack>
      </Page.Header>
      <Page.Content>
        <SignalPanels row={pkg} />
      </Page.Content>
    </Page>
  );
}
