import { Text } from '@frame/ui';
import type { ReactNode } from 'react';
import styles from './StatList.module.css';

export type Stat = [label: string, value: ReactNode];

export function StatList({ items }: { items: Stat[] }) {
  return (
    <dl className={styles.list}>
      {items.map(([label, value]) => (
        <div key={label} className={styles.row}>
          <Text as="dt" size="xs" tone="secondary" nowrap>
            {label}
          </Text>
          <Text as="dd" nowrap className={styles.value}>
            {value}
          </Text>
        </div>
      ))}
    </dl>
  );
}
