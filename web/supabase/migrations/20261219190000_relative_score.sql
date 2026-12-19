alter table public.packages add column raw_score real;
alter table public.mcp_servers add column raw_score real;

update public.packages set raw_score = rank_score;
update public.mcp_servers set raw_score = rank_score;



drop function public.assign_tiers();
drop function public.tier_of(double precision);

create function public.tier_of(score numeric) returns smallint
language sql immutable
set search_path = ''
as $$
  select case when score >= 95 then 5 when score >= 80 then 4 when score >= 50 then 3 when score >= 20 then 2 else 1 end::smallint
$$;

create function public.assign_scores() returns void
language sql
set search_path = ''
as $$
  update public.packages t
  set rank_score = r.score, tier = public.tier_of(r.score)
  from (
    select registry, name, round((100 * (1 - percent_rank() over (partition by registry order by raw_score desc)))::numeric, 2) as score
    from public.packages
    where raw_score is not null
  ) r
  where (t.registry, t.name) = (r.registry, r.name)
    and (t.rank_score is distinct from r.score or t.tier is distinct from public.tier_of(r.score));

  update public.packages set rank_score = null, tier = null
  where raw_score is null and (rank_score is not null or tier is not null);

  update public.mcp_servers t
  set rank_score = r.score, tier = public.tier_of(r.score)
  from (
    select registry, name, round((100 * (1 - percent_rank() over (order by raw_score desc)))::numeric, 2) as score
    from public.mcp_servers
    where raw_score is not null
  ) r
  where (t.registry, t.name) = (r.registry, r.name)
    and (t.rank_score is distinct from r.score or t.tier is distinct from public.tier_of(r.score));

  update public.mcp_servers set rank_score = null, tier = null
  where raw_score is null and (rank_score is not null or tier is not null)
$$;

revoke execute on function public.assign_scores() from public, anon, authenticated;
grant execute on function public.assign_scores() to service_role;
