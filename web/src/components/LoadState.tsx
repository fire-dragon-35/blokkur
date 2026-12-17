import { Panel } from '@frame/core';
import { Text } from '@frame/ui';
import type { ReactNode } from 'react';
import type { Load } from '../data/useLoad';

export interface LoadStateProps<T> {
  state: Load<T>;
  empty?: (data: T) => boolean;
  emptyText?: string;
  children: (data: T) => ReactNode;
}

export function LoadState<T>({ state, empty, emptyText, children }: LoadStateProps<T>) {
  if (state.status === 'loading')
    return (
      <Panel>
        <Text tone="secondary" role="status">
          Loading…
        </Text>
      </Panel>
    );
  if (state.status === 'error')
    return (
      <Panel>
        <Text role="alert">Could not load the data: {state.message}</Text>
      </Panel>
    );
  if (empty?.(state.data))
    return (
      <Panel>
        <Text tone="secondary">{emptyText ?? 'Nothing here yet.'}</Text>
      </Panel>
    );
  return <>{children(state.data)}</>;
}
