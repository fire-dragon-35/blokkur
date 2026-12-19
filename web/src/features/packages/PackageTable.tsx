import { Line } from '../../components/row/Line';
import { RowColumn } from '../../components/row/RowColumn';
import { RowLead } from '../../components/row/RowLead';
import { RowTable } from '../../components/row/RowTable';
import { SignalLines, signalColumns } from '../../components/row/SignalLines';
import type { PackageRow } from '../../data/blocks-contract';
import { count, text } from '../../lib/format';
import { installCommand } from './internal/install-command';
import { registryLabel } from './internal/registry-label';

const columns = [
  new RowColumn<PackageRow>(
    'package',
    'Package',
    (p) => [
      Line.list('kind', 'package', [registryLabel(p.registry), ...(p.kind ? [p.kind] : [])]),
      ...new SignalLines(p).details(),
    ],
    'lead',
    (p) => (
      <RowLead
        name={p.name}
        tier={p.tier}
        repo={{ host: p.repo_host, path: p.repo }}
        version={text(p.version)}
        description={p.description}
        installs={[installCommand(p.registry, p.name)]}
      />
    ),
  ),
  ...signalColumns<PackageRow>((p) =>
    Line.counted('download', count(p.downloads_last_month), 'downloads past 30 days'),
  ),
];

export function PackageTable({ rows }: { rows: PackageRow[] }) {
  return <RowTable columns={columns} rows={rows} rowKey={(p) => `${p.registry}:${p.name}`} />;
}
