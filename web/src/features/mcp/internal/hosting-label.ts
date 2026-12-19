import type { ServerRow } from '../../../data/blocks-contract';

export const hostingLabel = (s: Pick<ServerRow, 'hosting' | 'hosted'>): string =>
  s.hosting ?? (s.hosted ? 'remote' : 'local');
