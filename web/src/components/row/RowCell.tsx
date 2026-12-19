import type { ReactNode } from 'react';
import { Icon } from '../Icon';
import type { Line } from './Line';
import styles from './Row.module.css';

export type ColumnWidth = 'narrow' | 'lead' | 'wide';

export function RowCell({
  lead,
  lines,
  width,
}: {
  lead?: ReactNode;
  lines: (Line | null)[];
  width: ColumnWidth;
}) {
  const shown = lines.filter((l): l is Line => l !== null);
  return (
    <div className={[styles.cell, styles[width]].join(' ')}>
      {lead}
      {shown.length > 0 && (
        <ul className={styles.lines}>
          {shown.map((l) => (
            <li
              key={l.key}
              className={[
                styles.line,
                l.icon ? '' : styles.bare,
                l.problem ? styles.problem : '',
                l.headline ? styles.headline : '',
              ]
                .filter(Boolean)
                .join(' ')}
            >
              {l.icon && <Icon name={l.icon} />}
              <span>{l.content}</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
