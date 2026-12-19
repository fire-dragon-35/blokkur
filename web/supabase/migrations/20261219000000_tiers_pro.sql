insert into public.api_tiers (name, daily_limit) values ('pro', 50000);
update public.api_keys set tier = 'pro' where tier in ('free', 'paid');
delete from public.api_tiers where name in ('free', 'paid');
