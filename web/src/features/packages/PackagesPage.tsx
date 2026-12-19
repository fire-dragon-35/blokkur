import type { Route } from '../../lib/route';
import { BlocksPage } from '../../components/BlocksPage';
import type { BlocksRepository } from '../../data/blocks-contract';
import { PackageTable } from './PackageTable';

export function PackagesPage({ blocks, route }: { blocks: BlocksRepository; route: Route }) {
  return (
    <BlocksPage
      title="Packages"
      intro="PyPI and npm packages, best first, with every signal we have in one row."
      noun="packages"
      route={route}
      load={blocks.packages}
      table={(rows) => <PackageTable rows={rows} />}
    />
  );
}
