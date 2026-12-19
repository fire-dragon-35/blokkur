alter table public.packages
  add column download_trend real,
  add column vulnerabilities_by_severity jsonb,
  add column adoption_score real not null default 0,
  add column maintenance_score real not null default 0,
  add column quality_score real not null default 0,
  add column security_score real not null default 0;

alter table public.mcp_servers
  add column download_trend real,
  add column vulnerabilities_by_severity jsonb,
  add column adoption_score real not null default 0,
  add column maintenance_score real not null default 0,
  add column quality_score real not null default 0,
  add column security_score real not null default 0;
