alter table public.packages rename column dependents_direct to dependent_repos;
alter table public.mcp_servers rename column dependents_direct to dependent_repos;
