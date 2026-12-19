import {
  PAGE_SIZE,
  type BlockHit,
  type BlocksRepository,
  type PackageRow,
  type ServerRow,
} from '../data/blocks-contract';

const signals = {
  version: '1.0.0',
  license: 'MIT',
  description: null,
  published: null,
  deprecated: false,
  deprecated_reason: null,
  known_vulnerabilities: 0,
  downloads_last_month: null,
  download_trend: null,
  vulnerabilities_by_severity: null,
  dependents: null,
  dependent_repos: null,
  repo: null,
  repo_host: 'github',
  stars: null,
  forks: null,
  open_issues: null,
  archived: false,
  topics: [],
  last_push: null,
  contributors: null,
  latest_release: null,
  commits_last_year: null,
  has_ci: null,
  ci_passing_ratio: null,
  coverage: null,
  scorecard: null,
  scorecard_ci_tests: null,
  scorecard_maintained: null,
  rank_score: 0,
  tier: 1,
  adoption_score: 0,
  maintenance_score: 0,
  quality_score: 0,
  security_score: 0,
  labels: [],
  integrates_with: [],
  kind: null,
  labels_hash: null,
  unavailable: null,
  errors: null,
  updated_at: '2026-12-17T00:00:00Z',
};

export const pkg = (o: Partial<PackageRow> = {}): PackageRow => ({
  ...signals,
  registry: 'pypi',
  name: 'httpx',
  ...o,
});

export const server = (o: Partial<ServerRow> = {}): ServerRow => ({
  ...signals,
  name: 'io.github.acme/search',
  registry: 'mcp',
  title: 'Search',
  server_version: '1.2.0',
  in_registry: true,
  hosted: false,
  packages: [],
  repo_check: 'unknown',
  declared_repos: null,
  hosting: null,
  env_vars: null,
  ...o,
});

const slice = <T>(all: T[], page: number, size: number) =>
  all.slice((page - 1) * size, page * size);

export const blocksOf = (
  packages: PackageRow[],
  servers: ServerRow[],
  hits: BlockHit[] = [],
): BlocksRepository => ({
  packages: async (page, size = PAGE_SIZE) => ({
    rows: slice(packages, page, size),
    total: packages.length,
  }),
  servers: async (page, size = PAGE_SIZE) => ({
    rows: slice(servers, page, size),
    total: servers.length,
  }),
  search: async (_labels, limit) => hits.slice(0, limit),
});

export const hit = (o: Partial<BlockHit> = {}): BlockHit => ({
  registry: 'pypi',
  name: 'httpx',
  title: null,
  description: null,
  labels: [],
  matched_labels: 1,
  integrates_with: [],
  kind: null,
  rank_score: 80,
  tier: 3,
  downloads_last_month: 1_000_000,
  dependents: null,
  stars: null,
  scorecard: 7.5,
  known_vulnerabilities: 0,
  last_push: null,
  hosted: null,
  download_trend: 0.12,
  contributors: 40,
  repo: null,
  ...o,
});

export const stated = (text: string) => (_: string, el: Element | null) =>
  el?.textContent === text && Array.from(el.children).every((c) => c.textContent !== text);
