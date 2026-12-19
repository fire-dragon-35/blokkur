import { Line } from '../../components/row/Line';
import { RowColumn } from '../../components/row/RowColumn';
import { RowLead } from '../../components/row/RowLead';
import { RowTable } from '../../components/row/RowTable';
import { SignalLines, signalColumns } from '../../components/row/SignalLines';
import type { ServerRow } from '../../data/blocks-contract';
import { count } from '../../lib/format';
import { hostingLabel } from './internal/hosting-label';
import { runCommand } from './internal/run-command';

const badges = (s: ServerRow) => [
  hostingLabel(s),
  ...(s.in_registry ? [] : ['not in registry']),
  ...(s.repo_check === 'mismatch' ? ['repo mismatch'] : []),
];

const columns = [
  new RowColumn<ServerRow>(
    'server',
    'Server',
    (s) => [
      Line.text('id', 'server', s.name),
      Line.list('kind', 'package', badges(s)),
      Line.text(
        'keys',
        'key',
        s.env_vars?.length ? `needs ${s.env_vars.join(', ')}` : 'no keys needed',
      ),
      s.packages.length === 0 ? Line.text('no-package', 'package', 'no package to install') : null,
      ...new SignalLines(s).details(),
    ],
    'lead',
    (s) => (
      <RowLead
        name={s.title ?? s.name}
        tier={s.tier}
        repo={{ host: s.repo_host, path: s.repo }}
        description={s.description}
        installs={s.packages.map(runCommand)}
      />
    ),
  ),
  ...signalColumns<ServerRow>((s) =>
    s.packages.length
      ? Line.counted('download', count(s.downloads_last_month), 'downloads past 30 days')
      : Line.missing('downloads', 'download', 'no package, downloads counted as neutral'),
  ),
];

export function ServerTable({ rows }: { rows: ServerRow[] }) {
  return <RowTable columns={columns} rows={rows} rowKey={(s) => s.name} />;
}
