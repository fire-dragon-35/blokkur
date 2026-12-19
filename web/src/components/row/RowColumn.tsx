import type { Column } from '../../ui';
import type { ReactNode } from 'react';
import type { Line } from './Line';
import { RowCell, type ColumnWidth } from './RowCell';

export class RowColumn<T> {
  constructor(
    readonly key: string,
    readonly header: string,
    private readonly lines: (row: T) => (Line | null)[],
    private readonly width: ColumnWidth = 'narrow',
    private readonly lead?: (row: T) => ReactNode,
  ) {}

  toColumn(): Column<T> {
    return {
      key: this.key,
      header: this.header,
      cell: (row) => <RowCell lead={this.lead?.(row)} lines={this.lines(row)} width={this.width} />,
    };
  }
}
