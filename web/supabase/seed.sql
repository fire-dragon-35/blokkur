insert into public.packages
  (registry, name, version, license, description, published, deprecated, known_vulnerabilities,
   downloads_last_month, dependents, dependent_repos, repo, repo_host, stars, forks, open_issues,
   archived, last_push, contributors, latest_release, commits_last_year, has_ci, ci_passing_ratio,
   scorecard, scorecard_ci_tests, scorecard_maintained, rank_score)
values
  ('pypi', 'httpx', '0.28.1', 'BSD-3-Clause', 'The next generation HTTP client.', now() - interval '20 days',
   false, 0, 212400000, 85834, 18400, 'encode/httpx', 'github', 14200, 1000, 31, false,
   now() - interval '3 days', 210, '0.28.1', 140, true, 0.94, 7.1, 10, 10, 86.4),
  ('npm', 'express', '5.1.0', 'MIT', 'Fast, unopinionated, minimalist web framework.', now() - interval '60 days',
   false, 0, 160000000, 95000, 80000, 'expressjs/express', 'github', 67000, 17000, 180, false,
   now() - interval '6 days', 340, 'v5.1.0', 90, true, 0.97, 8.2, 10, 10, 84.1);

insert into public.mcp_servers
  (name, title, server_version, in_registry, hosted, packages, repo_check, declared_repos,
   hosting, env_vars, description, license,
   downloads_last_month, repo, repo_host, stars, forks, open_issues, last_push, contributors,
   has_ci, ci_passing_ratio, scorecard, scorecard_ci_tests, scorecard_maintained, rank_score)
values
  ('io.github.upstash/context7', 'Context7', '2.4.1', true, true, '{npm:@upstash/context7-mcp}',
   'verified', '{upstash/context7}',
   'remote', '{CONTEXT7_API_KEY}',
   'Up-to-date, version-specific library docs for coding agents.', 'MIT', 4800000, 'upstash/context7',
   'github', 60500, 2800, 35, now() - interval '2 days', 124, true, 0.96, 6.2, 10, 10, 88.0);
