export type Json = string | number | boolean | null | { [key: string]: Json | undefined } | Json[];

export type Database = {
  public: {
    Tables: {
      packages: {
        Row: { registry: string; name: string; version: string | null; license: string | null; description: string | null; published: string | null; deprecated: boolean | null; deprecated_reason: string | null; known_vulnerabilities: number | null; downloads_last_month: number | null; download_trend: number | null; vulnerabilities_by_severity: Json | null; dependents: number | null; dependent_repos: number | null; repo: string | null; repo_host: string | null; stars: number | null; forks: number | null; open_issues: number | null; archived: boolean | null; topics: string[]; last_push: string | null; contributors: number | null; latest_release: string | null; commits_last_year: number | null; has_ci: boolean | null; ci_passing_ratio: number | null; coverage: number | null; scorecard: number | null; scorecard_ci_tests: number | null; scorecard_maintained: number | null; rank_score: number | null; tier: number | null; adoption_score: number | null; maintenance_score: number | null; quality_score: number | null; security_score: number | null; unavailable: Json | null; errors: Json | null; updated_at: string; labels: string[]; integrates_with: string[]; kind: string | null; labels_hash: string | null };
        Insert: { registry: string; name: string; version?: string | null; license?: string | null; description?: string | null; published?: string | null; deprecated?: boolean | null; deprecated_reason?: string | null; known_vulnerabilities?: number | null; downloads_last_month?: number | null; download_trend?: number | null; vulnerabilities_by_severity?: Json | null; dependents?: number | null; dependent_repos?: number | null; repo?: string | null; repo_host?: string | null; stars?: number | null; forks?: number | null; open_issues?: number | null; archived?: boolean | null; topics?: string[]; last_push?: string | null; contributors?: number | null; latest_release?: string | null; commits_last_year?: number | null; has_ci?: boolean | null; ci_passing_ratio?: number | null; coverage?: number | null; scorecard?: number | null; scorecard_ci_tests?: number | null; scorecard_maintained?: number | null; rank_score?: number | null; tier?: number | null; adoption_score?: number | null; maintenance_score?: number | null; quality_score?: number | null; security_score?: number | null; unavailable?: Json | null; errors?: Json | null; updated_at?: string; labels?: string[]; integrates_with?: string[]; kind?: string | null; labels_hash?: string | null };
        Update: { registry?: string; name?: string; version?: string | null; license?: string | null; description?: string | null; published?: string | null; deprecated?: boolean | null; deprecated_reason?: string | null; known_vulnerabilities?: number | null; downloads_last_month?: number | null; download_trend?: number | null; vulnerabilities_by_severity?: Json | null; dependents?: number | null; dependent_repos?: number | null; repo?: string | null; repo_host?: string | null; stars?: number | null; forks?: number | null; open_issues?: number | null; archived?: boolean | null; topics?: string[]; last_push?: string | null; contributors?: number | null; latest_release?: string | null; commits_last_year?: number | null; has_ci?: boolean | null; ci_passing_ratio?: number | null; coverage?: number | null; scorecard?: number | null; scorecard_ci_tests?: number | null; scorecard_maintained?: number | null; rank_score?: number | null; tier?: number | null; adoption_score?: number | null; maintenance_score?: number | null; quality_score?: number | null; security_score?: number | null; unavailable?: Json | null; errors?: Json | null; updated_at?: string; labels?: string[]; integrates_with?: string[]; kind?: string | null; labels_hash?: string | null };
        Relationships: [];
      };
      mcp_servers: {
        Row: { name: string; registry: string; title: string | null; server_version: string | null; in_registry: boolean; hosted: boolean; packages: string[]; repo_check: string; declared_repos: string[] | null; hosting: string | null; env_vars: string[] | null; version: string | null; license: string | null; description: string | null; published: string | null; deprecated: boolean | null; deprecated_reason: string | null; known_vulnerabilities: number | null; downloads_last_month: number | null; download_trend: number | null; vulnerabilities_by_severity: Json | null; dependents: number | null; dependent_repos: number | null; repo: string | null; repo_host: string | null; stars: number | null; forks: number | null; open_issues: number | null; archived: boolean | null; topics: string[]; last_push: string | null; contributors: number | null; latest_release: string | null; commits_last_year: number | null; has_ci: boolean | null; ci_passing_ratio: number | null; coverage: number | null; scorecard: number | null; scorecard_ci_tests: number | null; scorecard_maintained: number | null; rank_score: number | null; tier: number | null; adoption_score: number | null; maintenance_score: number | null; quality_score: number | null; security_score: number | null; unavailable: Json | null; errors: Json | null; updated_at: string; labels: string[]; integrates_with: string[]; kind: string | null; labels_hash: string | null };
        Insert: { name: string; registry?: string; title?: string | null; server_version?: string | null; in_registry?: boolean; hosted?: boolean; packages?: string[]; repo_check?: string; declared_repos?: string[] | null; hosting?: string | null; env_vars?: string[] | null; version?: string | null; license?: string | null; description?: string | null; published?: string | null; deprecated?: boolean | null; deprecated_reason?: string | null; known_vulnerabilities?: number | null; downloads_last_month?: number | null; download_trend?: number | null; vulnerabilities_by_severity?: Json | null; dependents?: number | null; dependent_repos?: number | null; repo?: string | null; repo_host?: string | null; stars?: number | null; forks?: number | null; open_issues?: number | null; archived?: boolean | null; topics?: string[]; last_push?: string | null; contributors?: number | null; latest_release?: string | null; commits_last_year?: number | null; has_ci?: boolean | null; ci_passing_ratio?: number | null; coverage?: number | null; scorecard?: number | null; scorecard_ci_tests?: number | null; scorecard_maintained?: number | null; rank_score?: number | null; tier?: number | null; adoption_score?: number | null; maintenance_score?: number | null; quality_score?: number | null; security_score?: number | null; unavailable?: Json | null; errors?: Json | null; updated_at?: string; labels?: string[]; integrates_with?: string[]; kind?: string | null; labels_hash?: string | null };
        Update: { name?: string; registry?: string; title?: string | null; server_version?: string | null; in_registry?: boolean; hosted?: boolean; packages?: string[]; repo_check?: string; declared_repos?: string[] | null; hosting?: string | null; env_vars?: string[] | null; version?: string | null; license?: string | null; description?: string | null; published?: string | null; deprecated?: boolean | null; deprecated_reason?: string | null; known_vulnerabilities?: number | null; downloads_last_month?: number | null; download_trend?: number | null; vulnerabilities_by_severity?: Json | null; dependents?: number | null; dependent_repos?: number | null; repo?: string | null; repo_host?: string | null; stars?: number | null; forks?: number | null; open_issues?: number | null; archived?: boolean | null; topics?: string[]; last_push?: string | null; contributors?: number | null; latest_release?: string | null; commits_last_year?: number | null; has_ci?: boolean | null; ci_passing_ratio?: number | null; coverage?: number | null; scorecard?: number | null; scorecard_ci_tests?: number | null; scorecard_maintained?: number | null; rank_score?: number | null; tier?: number | null; adoption_score?: number | null; maintenance_score?: number | null; quality_score?: number | null; security_score?: number | null; unavailable?: Json | null; errors?: Json | null; updated_at?: string; labels?: string[]; integrates_with?: string[]; kind?: string | null; labels_hash?: string | null };
        Relationships: [];
      };
    };
    Views: Record<string, never>;
    Functions: {
      set_package_labels: { Args: { items: Json }; Returns: number };
      set_server_labels: { Args: { items: Json }; Returns: number };
      search_blocks: {
        Args: {
          with_labels: string[];
          with_integrations?: string[];
          with_kind?: string | null;
          in_registry?: string | null;
          max_results?: number;
          skip?: number;
        };
        Returns: {
          registry: string;
          name: string;
          title: string | null;
          description: string | null;
          labels: string[];
          matched_labels: number;
          integrates_with: string[];
          kind: string | null;
          rank_score: number | null;
          tier: number | null;
          downloads_last_month: number | null;
          dependents: number | null;
          stars: number | null;
          scorecard: number | null;
          known_vulnerabilities: number | null;
          last_push: string | null;
         
          hosted: boolean | null;
          download_trend: number | null;
          contributors: number | null;
          repo: string | null;
        }[];
      };
    };
    Enums: Record<string, never>;
    CompositeTypes: Record<string, never>;
  };
};
