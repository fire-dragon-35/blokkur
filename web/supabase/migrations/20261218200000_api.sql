create table public.api_tiers (
  name text primary key,
  daily_limit integer not null check (daily_limit > 0)
);

insert into public.api_tiers (name, daily_limit) values
  ('anon', 100),
  ('free', 1000),
  ('site', 100000),
  ('paid', 100000);

create table public.api_keys (
  id uuid primary key default gen_random_uuid(),
  owner_email text not null,
  name text not null,
  key_hash text not null unique,
  tier text not null references public.api_tiers (name),
  created_at timestamptz not null default now(),
  revoked_at timestamptz
);

create table public.api_usage (
  subject text not null,
  day date not null,
  count integer not null default 0,
  primary key (subject, day)
);

alter table public.api_tiers enable row level security;
alter table public.api_keys enable row level security;
alter table public.api_usage enable row level security;

revoke all on public.api_tiers, public.api_keys, public.api_usage from anon, authenticated;

create function public.api_hit(who text) returns integer
language sql
set search_path = ''
as $$
  insert into public.api_usage as u (subject, day, count)
  values (who, current_date, 1)
  on conflict (subject, day) do update set count = u.count + 1
  returning u.count;
$$;

create function public.api_labels() returns table (label text, blocks bigint)
language sql stable
set search_path = ''
as $$
  select l as label, count(*) as blocks
  from (
    select unnest(labels) as l from public.packages
    union all
    select unnest(labels) as l from public.mcp_servers
  ) all_labels
  group by l
  order by l
$$;

revoke execute on function public.api_hit(text), public.api_labels() from public, anon, authenticated;
grant execute on function public.api_hit(text), public.api_labels() to service_role;
