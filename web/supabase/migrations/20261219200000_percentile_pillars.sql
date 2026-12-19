create or replace function public.assign_scores() returns void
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
  where raw_score is null and (rank_score is not null or tier is not null);

  update public.packages t
  set adoption_score = r.adoption, maintenance_score = r.maintenance, security_score = r.security, quality_score = r.quality
  from (
    select registry, name, round((100 * (1 - percent_rank() over (partition by registry order by adoption_score desc)))::numeric, 2) as adoption, round((100 * (1 - percent_rank() over (partition by registry order by maintenance_score desc)))::numeric, 2) as maintenance, round((100 * (1 - percent_rank() over (partition by registry order by security_score desc)))::numeric, 2) as security, round((100 * (1 - percent_rank() over (partition by registry order by quality_score desc)))::numeric, 2) as quality
    from public.packages
    where raw_score is not null
  ) r
  where (t.registry, t.name) = (r.registry, r.name)
    and (t.adoption_score is distinct from r.adoption or t.maintenance_score is distinct from r.maintenance or t.security_score is distinct from r.security or t.quality_score is distinct from r.quality);

  update public.mcp_servers t
  set adoption_score = r.adoption, maintenance_score = r.maintenance, security_score = r.security, quality_score = r.quality
  from (
    select registry, name, round((100 * (1 - percent_rank() over (order by adoption_score desc)))::numeric, 2) as adoption, round((100 * (1 - percent_rank() over (order by maintenance_score desc)))::numeric, 2) as maintenance, round((100 * (1 - percent_rank() over (order by security_score desc)))::numeric, 2) as security, round((100 * (1 - percent_rank() over (order by quality_score desc)))::numeric, 2) as quality
    from public.mcp_servers
    where raw_score is not null
  ) r
  where (t.registry, t.name) = (r.registry, r.name)
    and (t.adoption_score is distinct from r.adoption or t.maintenance_score is distinct from r.maintenance or t.security_score is distinct from r.security or t.quality_score is distinct from r.quality)
$$;
