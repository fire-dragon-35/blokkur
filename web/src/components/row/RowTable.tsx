import { Table } from '../../ui';
import type { RowColumn } from './RowColumn';

export function RowTable<T>({
  columns,
  rows,
  rowKey,
}: {
  columns: RowColumn<T>[];
  rows: T[];
  rowKey: (row: T) => string;
}) {
  return (
    <Table
      caption="Sorted by rank score"
      columns={columns.map((c) => c.toColumn())}
      rows={rows}
      rowKey={rowKey}
    />
  );
}
