import { Panel, Text } from '../ui';
import type { ReactNode } from 'react';
import styles from './Framed.module.css';
import type { Load } from '../data/use-load';

export interface LoadStateProps<T> {
  state: Load<T>;
  empty?: (data: T) => boolean;
  emptyText?: string;
  children: (data: T) => ReactNode;
}

export function LoadState<T>({ state, empty, emptyText, children }: LoadStateProps<T>) {
  if (state.status === 'loading')
    return (
      <Panel className={`${styles.framed} ${styles.reserve}`}>
        <Text tone="secondary" role="status">
          Loading…
        </Text>
      </Panel>
    );
  if (state.status === 'error')
    return (
      <Panel className={styles.framed}>
        <Text role="alert">Could not load the data: {state.message}</Text>
      </Panel>
    );
  if (empty?.(state.data))
    return (
      <Panel className={styles.framed}>
        <Text tone="secondary">{emptyText ?? 'Nothing here yet.'}</Text>
      </Panel>
    );
  return <>{children(state.data)}</>;
}
