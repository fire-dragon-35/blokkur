import type { Route } from '../../lib/route';
import { BlocksPage } from '../../components/BlocksPage';
import type { BlocksRepository } from '../../data/blocks-contract';
import { ServerTable } from './ServerTable';

export function ServersPage({ blocks, route }: { blocks: BlocksRepository; route: Route }) {
  return (
    <BlocksPage
      title="MCP servers"
      intro="What each server does, and whether it is used, maintained, tested and safe to build on."
      noun="servers"
      route={route}
      load={blocks.servers}
      table={(rows) => <ServerTable rows={rows} />}
    />
  );
}
