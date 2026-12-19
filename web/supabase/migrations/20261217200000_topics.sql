alter table public.packages add column topics text[] not null default '{}';
alter table public.mcp_servers add column topics text[] not null default '{}';
