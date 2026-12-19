drop policy "packages_public_read" on public.packages;
drop policy "mcp_servers_public_read" on public.mcp_servers;

revoke select on public.packages, public.mcp_servers from anon, authenticated;
revoke execute on function public.search_blocks(text[], text[], text, text, integer, integer)
  from public, anon, authenticated;
revoke execute on function public.labels_overview(), public.compare_blocks(text[])
  from public, anon, authenticated;
drop policy "label_definitions_read" on public.label_definitions;
