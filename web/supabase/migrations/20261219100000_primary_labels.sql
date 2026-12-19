alter table public.packages add column primary_labels text[] not null default '{}';
alter table public.mcp_servers add column primary_labels text[] not null default '{}';

create index packages_primary_labels_idx on public.packages using gin (primary_labels);
create index mcp_servers_primary_labels_idx on public.mcp_servers using gin (primary_labels);

create or replace function public.set_package_labels(items jsonb) returns integer
language sql
set search_path = ''
as $$
  with changed as (
    update public.packages p
    set labels = array(select jsonb_array_elements_text(i -> 'labels')),
        primary_labels = array(select jsonb_array_elements_text(i -> 'primary_labels')),
        integrates_with = array(select jsonb_array_elements_text(i -> 'integrates_with')),
        kind = i ->> 'kind',
        labels_hash = i ->> 'labels_hash'
    from jsonb_array_elements(items) i
    where p.registry = i ->> 'registry' and p.name = i ->> 'name'
    returning 1
  )
  select count(*)::integer from changed;
$$;

create or replace function public.set_server_labels(items jsonb) returns integer
language sql
set search_path = ''
as $$
  with changed as (
    update public.mcp_servers s
    set labels = array(select jsonb_array_elements_text(i -> 'labels')),
        primary_labels = array(select jsonb_array_elements_text(i -> 'primary_labels')),
        integrates_with = array(select jsonb_array_elements_text(i -> 'integrates_with')),
        kind = i ->> 'kind',
        labels_hash = i ->> 'labels_hash'
    from jsonb_array_elements(items) i
    where s.name = i ->> 'name'
    returning 1
  )
  select count(*)::integer from changed;
$$;
