alter table public.packages
  add column labels text[] not null default '{}',
  add column integrates_with text[] not null default '{}',
  add column kind text,
  add column labels_hash text;

alter table public.mcp_servers
  add column labels text[] not null default '{}',
  add column integrates_with text[] not null default '{}',
  add column kind text,
  add column labels_hash text;

create index packages_labels_idx on public.packages using gin (labels);
create index packages_integrates_idx on public.packages using gin (integrates_with);
create index mcp_servers_labels_idx on public.mcp_servers using gin (labels);
create index mcp_servers_integrates_idx on public.mcp_servers using gin (integrates_with);

create function public.set_package_labels(items jsonb) returns integer
language sql
set search_path = ''
as $$
  with changed as (
    update public.packages p
    set labels = array(select jsonb_array_elements_text(i -> 'labels')),
        integrates_with = array(select jsonb_array_elements_text(i -> 'integrates_with')),
        kind = i ->> 'kind',
        labels_hash = i ->> 'labels_hash'
    from jsonb_array_elements(items) i
    where p.registry = i ->> 'registry' and p.name = i ->> 'name'
    returning 1
  )
  select count(*)::integer from changed;
$$;

create function public.set_server_labels(items jsonb) returns integer
language sql
set search_path = ''
as $$
  with changed as (
    update public.mcp_servers s
    set labels = array(select jsonb_array_elements_text(i -> 'labels')),
        integrates_with = array(select jsonb_array_elements_text(i -> 'integrates_with')),
        kind = i ->> 'kind',
        labels_hash = i ->> 'labels_hash'
    from jsonb_array_elements(items) i
    where s.name = i ->> 'name'
    returning 1
  )
  select count(*)::integer from changed;
$$;

revoke execute on function public.set_package_labels(jsonb) from public, anon, authenticated;
revoke execute on function public.set_server_labels(jsonb) from public, anon, authenticated;
grant execute on function public.set_package_labels(jsonb) to service_role;
grant execute on function public.set_server_labels(jsonb) to service_role;
