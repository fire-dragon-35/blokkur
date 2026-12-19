alter table public.packages add column tier smallint;
alter table public.mcp_servers add column tier smallint;

create function public.tier_of(top_share double precision) returns smallint
language sql immutable
set search_path = ''
as $$
  select case when top_share < 0.05 then 5 when top_share < 0.20 then 4 when top_share < 0.50 then 3 when top_share < 0.80 then 2 else 1 end::smallint
$$;

create function public.assign_tiers() returns void
language sql
set search_path = ''
as $$
  update public.packages t
  set tier = r.tier
  from (
    select registry, name, public.tier_of(percent_rank() over (partition by registry order by rank_score desc)) as tier
    from public.packages
    where rank_score is not null
  ) r
  where (t.registry, t.name) = (r.registry, r.name) and t.tier is distinct from r.tier;

  update public.packages set tier = null where rank_score is null and tier is not null;

  update public.mcp_servers t
  set tier = r.tier
  from (
    select registry, name, public.tier_of(percent_rank() over (order by rank_score desc)) as tier
    from public.mcp_servers
    where rank_score is not null
  ) r
  where (t.registry, t.name) = (r.registry, r.name) and t.tier is distinct from r.tier;

  update public.mcp_servers set tier = null where rank_score is null and tier is not null
$$;

revoke execute on function public.assign_tiers() from public, anon, authenticated;
grant execute on function public.assign_tiers() to service_role;

drop function public.search_blocks(text[], text[], text, text, integer, integer);
drop function public.compare_blocks(text[]);

create function public.search_blocks(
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
  tier smallint,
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
           p.rank_score, p.tier, p.downloads_last_month, p.dependents, p.stars, p.scorecard, p.known_vulnerabilities,
           p.last_push, null::boolean as hosted, p.download_trend, p.contributors
    from public.packages p
    where p.labels && with_labels
    union all
    select s.registry, s.name, s.title, s.description, s.labels, s.primary_labels, s.integrates_with, s.kind,
           s.rank_score, s.tier, s.downloads_last_month, s.dependents, s.stars, s.scorecard, s.known_vulnerabilities,
           s.last_push, s.hosted, s.download_trend, s.contributors
    from public.mcp_servers s
    where s.labels && with_labels
  )
  select b.registry, b.name, b.title, b.description, b.labels,
         (select count(*) from unnest(b.labels) as label where label = any(with_labels))::integer as matched_labels,
         b.integrates_with, b.kind, b.rank_score, b.tier, b.downloads_last_month, b.dependents, b.stars, b.scorecard,
         b.known_vulnerabilities, b.last_push, b.hosted, b.download_trend, b.contributors
  from blocks b
  where b.integrates_with @> coalesce(with_integrations, '{}')
    and (with_kind is null or b.kind = with_kind)
    and (in_registry is null or b.registry = in_registry)
  order by (select count(*) from unnest(b.primary_labels) as label where label = any(with_labels)) desc, matched_labels desc, b.rank_score desc nulls last, b.name
  limit least(greatest(coalesce(max_results, 10), 1), 50)
  offset greatest(coalesce(skip, 0), 0)
$$;

create function public.compare_blocks(names text[])
returns table (
  requested text,
  registry text,
  name text,
  title text,
  description text,
  labels text[],
  primary_labels text[],
  kind text,
  rank_score real,
  tier smallint,
  downloads_last_month bigint,
  dependents bigint,
  stars integer,
  scorecard real,
  known_vulnerabilities integer,
  last_push timestamptz,
  download_trend real,
  contributors integer,
  alternatives jsonb
)
language sql stable
set search_path = ''
as $$
  with wanted as (
    select n.requested, n.position, split_part(n.requested, ':', 1) as reg,
           substr(n.requested, position(':' in n.requested) + 1) as nm
    from unnest(names) with ordinality as n(requested, position)
    where n.position <= 10
  ),
  found as (
    select w.requested, w.position, p.registry, p.name, null::text as title, p.description, p.labels, p.primary_labels, p.kind,
           p.rank_score, p.tier, p.downloads_last_month, p.dependents, p.stars, p.scorecard, p.known_vulnerabilities,
           p.last_push, p.download_trend, p.contributors
    from wanted w join public.packages p on p.registry = w.reg and p.name = w.nm
    union all
    select w.requested, w.position, s.registry, s.name, s.title, s.description, s.labels, s.primary_labels, s.kind,
           s.rank_score, s.tier, s.downloads_last_month, s.dependents, s.stars, s.scorecard, s.known_vulnerabilities,
           s.last_push, s.download_trend, s.contributors
    from wanted w join public.mcp_servers s on s.registry = w.reg and s.name = w.nm
  )
  select f.requested, f.registry, f.name, f.title, f.description, f.labels, f.primary_labels, f.kind, f.rank_score, f.tier,
         f.downloads_last_month, f.dependents, f.stars, f.scorecard, f.known_vulnerabilities, f.last_push,
         f.download_trend, f.contributors,
         coalesce((
           select jsonb_agg(to_jsonb(a) order by a.rank_score desc, a.name)
           from (
             select c.registry, c.name, c.description, c.rank_score, c.downloads_last_month, c.known_vulnerabilities
             from public.packages c
             where f.registry <> 'mcp' and c.primary_labels && f.primary_labels and (c.registry, c.name) <> (f.registry, f.name)
             union all
             select c.registry, c.name, c.description, c.rank_score, c.downloads_last_month, c.known_vulnerabilities
             from public.mcp_servers c
             where f.registry = 'mcp' and c.primary_labels && f.primary_labels and (c.registry, c.name) <> (f.registry, f.name)
             order by rank_score desc, name
             limit 3
           ) a
         ), '[]'::jsonb) as alternatives
  from found f
  order by f.position
$$;


grant execute on function public.search_blocks(text[], text[], text, text, integer, integer)
  to anon, authenticated, service_role;

revoke execute on function public.compare_blocks(text[]) from public, anon, authenticated;
grant execute on function public.compare_blocks(text[]) to service_role, anon;
