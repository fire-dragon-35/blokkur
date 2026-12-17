import type { Blocks } from '../data/client';
import type { PackageRow, ServerRow } from '../data/types';

const signals = {
  version: '1.0.0',
  license: 'MIT',
  description: null,
  published: null,
  deprecated: false,
  deprecated_reason: null,
  known_vulnerabilities: 0,
  downloads_last_month: null,
  dependents: null,
  dependents_direct: null,
  repo: null,
  repo_host: 'github',
  stars: null,
  forks: null,
  open_issues: null,
  archived: false,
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
  tools: [],
  tool_count: 0,
  tool_quality: null,
  hosting: null,
  official: false,
  env_vars: null,
  glama_deprecated: false,
  glama_url: 'https://glama.ai/mcp/servers/acme/search',
  ...o,
});

export const blocksOf = (packages: PackageRow[], servers: ServerRow[]): Blocks => ({
  packages: async () => packages,
  servers: async () => servers,
  package: async (registry, name) =>
    packages.find((p) => p.registry === registry && p.name === name) ?? null,
  server: async (name) => servers.find((s) => s.name === name) ?? null,
});
