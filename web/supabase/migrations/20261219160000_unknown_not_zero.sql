alter table public.packages
  alter column rank_score drop not null, alter column rank_score drop default,
  alter column adoption_score drop not null, alter column adoption_score drop default,
  alter column maintenance_score drop not null, alter column maintenance_score drop default,
  alter column quality_score drop not null, alter column quality_score drop default,
  alter column security_score drop not null, alter column security_score drop default;

alter table public.mcp_servers
  alter column rank_score drop not null, alter column rank_score drop default,
  alter column adoption_score drop not null, alter column adoption_score drop default,
  alter column maintenance_score drop not null, alter column maintenance_score drop default,
  alter column quality_score drop not null, alter column quality_score drop default,
  alter column security_score drop not null, alter column security_score drop default;

create or replace function public.search_blocks(
  with_labels text[],
  with_integrations text[] default '{}',
  with_kind text default null,
  in_registry text default null,
  max_results integer default 10,
  skip integer default 0
) returns table (
  registry text,
  name text,
  title text,
  description text,
  labels text[],
  matched_labels integer,
  integrates_with text[],
  kind text,
  rank_score real,
  downloads_last_month bigint,
  dependents bigint,
  stars integer,
  scorecard real,
  known_vulnerabilities integer,
  last_push timestamptz,
  hosted boolean,
  download_trend real,
  contributors integer
)
language sql stable
set search_path = ''
as $$
  with blocks as (
    select p.registry, p.name, null::text as title, p.description, p.labels, p.primary_labels, p.integrates_with, p.kind,
           p.rank_score, p.downloads_last_month, p.dependents, p.stars, p.scorecard, p.known_vulnerabilities,
           p.last_push, null::boolean as hosted, p.download_trend, p.contributors
    from public.packages p
    where p.labels && with_labels
    union all
    select s.registry, s.name, s.title, s.description, s.labels, s.primary_labels, s.integrates_with, s.kind,
           s.rank_score, s.downloads_last_month, s.dependents, s.stars, s.scorecard, s.known_vulnerabilities,
           s.last_push, s.hosted, s.download_trend, s.contributors
    from public.mcp_servers s
    where s.labels && with_labels
  )
  select b.registry, b.name, b.title, b.description, b.labels,
         (select count(*) from unnest(b.labels) as label where label = any(with_labels))::integer as matched_labels,
         b.integrates_with, b.kind, b.rank_score, b.downloads_last_month, b.dependents, b.stars, b.scorecard,
         b.known_vulnerabilities, b.last_push, b.hosted, b.download_trend, b.contributors
  from blocks b
  where b.integrates_with @> coalesce(with_integrations, '{}')
    and (with_kind is null or b.kind = with_kind)
    and (in_registry is null or b.registry = in_registry)
  order by (select count(*) from unnest(b.primary_labels) as label where label = any(with_labels)) desc, matched_labels desc, b.rank_score desc nulls last, b.name
  limit least(greatest(coalesce(max_results, 10), 1), 50)
  offset greatest(coalesce(skip, 0), 0)
$$;

create index if not exists packages_rank_nulls_idx on public.packages (rank_score desc nulls last);
create index if not exists mcp_servers_rank_nulls_idx on public.mcp_servers (rank_score desc nulls last);
