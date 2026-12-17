import { Page } from '@frame/core';
import { Heading, Text } from '@frame/ui';
import { LoadState } from '../../components/LoadState';
import type { Blocks } from '../../data/client';
import { useLoad } from '../../data/useLoad';
import { PackageDetail } from './PackageDetail';
import { ServerDetail } from './ServerDetail';

export function NotFound({ what }: { what: string }) {
  return (
    <Page>
      <Page.Header>
        <Heading level={1}>Not found</Heading>
        <Text tone="secondary">blokkur has no {what} by that name yet.</Text>
      </Page.Header>
    </Page>
  );
}

export function PackageDetailPage(props: { blocks: Blocks; registry: string; name: string }) {
  const { blocks, registry, name } = props;
  const state = useLoad(() => blocks.package(registry, name), `${registry}:${name}`);
  return (
    <LoadState state={state}>
      {(pkg) => (pkg ? <PackageDetail pkg={pkg} /> : <NotFound what="package" />)}
    </LoadState>
  );
}

export function ServerDetailPage({ blocks, name }: { blocks: Blocks; name: string }) {
  const state = useLoad(() => blocks.server(name), name);
  return (
    <LoadState state={state}>
      {(server) => (server ? <ServerDetail server={server} /> : <NotFound what="MCP server" />)}
    </LoadState>
  );
}
