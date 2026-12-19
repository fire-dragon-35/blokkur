create index if not exists packages_list_idx on public.packages (rank_score desc nulls last, name);
create index if not exists mcp_servers_list_idx on public.mcp_servers (rank_score desc nulls last, name);
drop index if exists public.packages_rank_idx;
drop index if exists public.mcp_servers_rank_idx;
drop index if exists public.packages_rank_nulls_idx;
drop index if exists public.mcp_servers_rank_nulls_idx;
