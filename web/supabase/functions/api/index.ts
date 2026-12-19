import { createClient } from 'npm:@supabase/supabase-js@2';

const db = createClient(Deno.env.get('SUPABASE_URL')!, Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')!, {
  auth: { persistSession: false },
});
const origin = Deno.env.get('API_ALLOWED_ORIGIN') ?? 'http://localhost:5173';
const TABLES: Record<string, string> = { packages: 'packages', servers: 'mcp_servers' };
const COLUMNS: Record<string, string> = {
  packages:
    'registry,name,version,license,description,published,deprecated,deprecated_reason,known_vulnerabilities,downloads_last_month,dependents,dependent_repos,repo,repo_host,stars,forks,open_issues,archived,last_push,contributors,latest_release,commits_last_year,has_ci,ci_passing_ratio,coverage,scorecard,scorecard_ci_tests,scorecard_maintained,rank_score,tier,unavailable,errors,updated_at,labels,integrates_with,kind,labels_hash,topics,download_trend,vulnerabilities_by_severity,adoption_score,maintenance_score,quality_score,security_score,primary_labels',
  mcp_servers:
    'name,registry,title,server_version,in_registry,hosted,packages,repo_check,declared_repos,hosting,env_vars,version,license,description,published,deprecated,deprecated_reason,known_vulnerabilities,downloads_last_month,dependents,dependent_repos,repo,repo_host,stars,forks,open_issues,archived,last_push,contributors,latest_release,commits_last_year,has_ci,ci_passing_ratio,coverage,scorecard,scorecard_ci_tests,scorecard_maintained,rank_score,tier,unavailable,errors,updated_at,labels,integrates_with,kind,labels_hash,topics,download_trend,vulnerabilities_by_severity,adoption_score,maintenance_score,quality_score,security_score,primary_labels',
};
const MAX_LABELS = 10;

const sha256 = async (text: string) =>
  [...new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(text)))]
    .map((b) => b.toString(16).padStart(2, '0'))
    .join('');

const reply = (status: number, body: unknown, headers: Record<string, string> = {}) =>
  new Response(JSON.stringify(body), {
    status,
    headers: {
      'Content-Type': 'application/json',
      'Access-Control-Allow-Origin': origin,
      'Access-Control-Allow-Headers': 'authorization',
      Vary: 'Origin',
      ...(status === 200 ? { 'Cache-Control': 'public, max-age=60' } : {}),
      ...headers,
    },
  });

const list = (value: string | null) => (value ? value.split(',').filter(Boolean) : []);
const whole = (value: string | null, fallback: number) => {
  const n = Number(value);
  return Number.isInteger(n) && n >= 0 && value !== null ? n : fallback;
};

async function caller(req: Request) {
  const bearer = req.headers.get('authorization')?.match(/^Bearer (blk_\S+)$/i)?.[1];
  if (req.headers.has('authorization') && !bearer) return null;
  if (bearer) {
    const { data } = await db
      .from('api_keys')
      .select('id, tier, revoked_at')
      .eq('key_hash', await sha256(bearer))
      .maybeSingle();
    if (!data || data.revoked_at) return null;
    return { subject: data.id as string, tier: data.tier as string };
  }
  const ip = (req.headers.get('x-forwarded-for') ?? 'unknown').split(',')[0].trim();
  return { subject: `anon:${await sha256(ip)}`, tier: 'anon' };
}

async function throttled(who: { subject: string; tier: string }) {
  const [{ data: tier }, { data: used }] = await Promise.all([
    db.from('api_tiers').select('daily_limit').eq('name', who.tier).single(),
    db.rpc('api_hit', { who: who.subject }),
  ]);
  if (!tier || used === null || used <= tier.daily_limit) return null;
  const now = new Date();
  const midnight = Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate() + 1);
  return String(Math.ceil((midnight - now.getTime()) / 1000));
}

async function route(path: string[], q: URLSearchParams) {
  const [head, ...rest] = path;
  if (head === 'compare') {
    const names = list(q.get('names'));
    if (!names.length || names.some((n) => !n.includes(':')))
      return reply(400, { error: 'names must look like npm:axios,pypi:httpx' });
    const { data, error } = await db.rpc('compare_blocks', { names });
    return error ? reply(500, { error: error.message }) : reply(200, data);
  }
  if (head === 'search') {
    const labels = [...new Set(list(q.get('labels')))];
    if (!labels.length || labels.length > MAX_LABELS)
      return reply(400, { error: `labels must hold 1 to ${MAX_LABELS} names from /v1/labels` });
    const results = await Promise.all(
      labels.map((label) =>
        db.rpc('search_blocks', {
          with_labels: [label],
          in_registry: q.get('registry'),
          max_results: whole(q.get('limit'), 10),
        }),
      ),
    );
    const failed = results.find((r) => r.error);
    return failed?.error
      ? reply(500, { error: failed.error.message })
      : reply(200, Object.fromEntries(labels.map((label, i) => [label, results[i].data ?? []])));
  }
  if (head === 'labels') {
    const { data, error } = await db.rpc('labels_overview');
    return error ? reply(500, { error: error.message }) : reply(200, data);
  }
  if (head === 'blocks' && rest.length >= 2) {
    const [registry, ...name] = rest.map(decodeURIComponent);
    for (const table of Object.values(TABLES)) {
      const { data } = await db
        .from(table)
        .select(COLUMNS[table])
        .eq('registry', registry)
        .eq('name', name.join('/'))
        .maybeSingle();
      if (data) return reply(200, data);
    }
    return reply(404, { error: 'not found' });
  }
  if (head === 'top') {
    const table = TABLES[q.get('type') ?? ''];
    if (!table) return reply(400, { error: 'type must be packages or servers' });
    const size = Math.min(Math.max(whole(q.get('size'), 10), 1), 50);
    const from = (Math.max(whole(q.get('page'), 1), 1) - 1) * size;
    const { data, count, error } = await db
      .from(table)
      .select(COLUMNS[table], { count: 'exact' })
      .order('rank_score', { ascending: false, nullsFirst: false })
      .order('name')
      .range(from, from + size - 1);
    return error
      ? reply(500, { error: error.message })
      : reply(200, { rows: data, total: count ?? 0 });
  }
  if (head === 'counts') {
    const [packages, servers] = await Promise.all(
      Object.values(TABLES).map((t) => db.from(t).select('*', { count: 'exact', head: true })),
    );
    return reply(200, { packages: packages.count ?? 0, servers: servers.count ?? 0 });
  }
  return reply(404, { error: 'not found' });
}

Deno.serve(async (req) => {
  if (req.method === 'OPTIONS') return reply(204, null);
  if (req.method !== 'GET') return reply(405, { error: 'read only' });
  const who = await caller(req);
  if (!who) return reply(401, { error: 'invalid or revoked key' });
  const retry = await throttled(who);
  if (retry) return reply(429, { error: 'daily limit reached' }, { 'Retry-After': retry });
  const url = new URL(req.url);
  const path = url.pathname.split('/').filter(Boolean);
  const v1 = path.indexOf('v1');
  if (v1 < 0) return reply(404, { error: 'not found' });
  return route(path.slice(v1 + 1), url.searchParams);
});
