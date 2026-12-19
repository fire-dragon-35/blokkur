import { Heading, Page, Panel, Stack, Text } from '../ui';
import { useEffect, useRef, type ReactNode } from 'react';
import type { Slice } from '../data/blocks-contract';
import { useLoad } from '../data/use-load';
import type { Route } from '../lib/route';
import styles from './Framed.module.css';
import { LoadState } from './LoadState';
import { Pager } from './Pager';

export interface BlocksPageProps<T extends { updated_at: string }> {
  title: string;
  intro: string;
  noun: string;
  route: Route;
  load: (page: number) => Promise<Slice<T>>;
  table: (rows: T[]) => ReactNode;
}

export function BlocksPage<T extends { updated_at: string }>({
  title,
  intro,
  noun,
  route,
  load,
  table,
}: BlocksPageProps<T>) {
  const top = useRef<HTMLDivElement>(null);
  const first = useRef(true);
  useEffect(() => {
    if (first.current) {
      first.current = false;
      return;
    }
    if (top.current)
      window.scrollTo({
        top: top.current.getBoundingClientRect().top + window.scrollY,
        behavior: 'instant',
      });
  }, [route.number]);
  const state = useLoad(() => load(route.number), `${noun}:${route.number}`);
  return (
    <Page>
      <Page.Header>
        <Heading level={1}>{title}</Heading>
        <Text tone="secondary">{intro}</Text>
      </Page.Header>
      <Page.Content>
        <LoadState
          state={state}
          empty={(slice) => slice.total === 0}
          emptyText={`No ${noun} yet. Run python -m blokkur sync to collect them.`}
        >
          {(slice) => (
            <Stack>
              <div ref={top} className={styles.fade} key={route.number}>
                <Panel flush className={styles.framed}>
                  {table(slice.rows)}
                </Panel>
              </div>
              <Pager route={route} total={slice.total} />
            </Stack>
          )}
        </LoadState>
      </Page.Content>
    </Page>
  );
}
