import { assertEquals } from 'jsr:@std/assert@1';

const api = Deno.env.get('API_URL') ?? 'http://127.0.0.1:54430/api/v1';
const rest = `${Deno.env.get('SUPABASE_URL')}/rest/v1`;
const service = Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')!;
const admin = {
  apikey: service,
  Authorization: `Bearer ${service}`,
  'Content-Type': 'application/json',
};

const get = (path: string, headers: Record<string, string> = {}) =>
  fetch(`${api}${path}`, { headers: { 'x-forwarded-for': crypto.randomUUID(), ...headers } });

async function key(tier: string, revoked = false) {
  const secret = `blk_${crypto.randomUUID().replaceAll('-', '')}`;
  const hash = [
    ...new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(secret))),
  ]
    .map((b) => b.toString(16).padStart(2, '0'))
    .join('');
  await fetch(`${rest}/api_keys`, {
    method: 'POST',
    headers: admin,
    body: JSON.stringify({
      owner_email: 'test@example.com',
      name: 'test',
      key_hash: hash,
      tier,
      revoked_at: revoked ? new Date().toISOString() : null,
    }),
  });
  return { Authorization: `Bearer ${secret}` };
}

Deno.test('anonymous reads work and expose cors', async () => {
  const res = await get('/counts');
  assertEquals(res.status, 200);
  assertEquals(typeof (await res.json()).packages, 'number');
  assertEquals(res.headers.get('access-control-allow-origin'), 'http://localhost:5173');
});

Deno.test('routes answer', async () => {
  const top = await (await get('/top?type=packages&page=1&size=1')).json();
  assertEquals(top.rows.length, 1);
  const one = await get(`/blocks/${top.rows[0].registry}/${encodeURIComponent(top.rows[0].name)}`);
  assertEquals((await one.json()).name, top.rows[0].name);
  assertEquals((await get('/blocks/pypi/does-not-exist')).status, 404);
  assertEquals((await get('/top?type=nope')).status, 400);
  assertEquals(Array.isArray(await (await get('/labels')).json()), true);
  assertEquals(
    Array.isArray(await (await get('/search?labels=web/http-client&limit=3')).json()),
    true,
  );
});

Deno.test('a revoked or unknown key gets 401, a live key 200', async () => {
  assertEquals((await get('/counts', await key('pro', true))).status, 401);
  assertEquals((await get('/counts', { Authorization: 'Bearer blk_unknown' })).status, 401);
  assertEquals((await get('/counts', await key('pro'))).status, 200);
});

Deno.test('the request past the tier limit gets 429 with Retry-After', async () => {
  const ip = { 'x-forwarded-for': crypto.randomUUID() };
  const limit = async (n: number) =>
    fetch(`${rest}/api_tiers?name=eq.anon`, {
      method: 'PATCH',
      headers: admin,
      body: JSON.stringify({ daily_limit: n }),
    });
  await limit(2);
  try {
    const codes = [];
    for (let i = 0; i < 3; i++) codes.push((await fetch(`${api}/counts`, { headers: ip })).status);
    assertEquals(codes, [200, 200, 429]);
    const over = await fetch(`${api}/counts`, { headers: ip });
    assertEquals(Number(over.headers.get('retry-after')) > 0, true);
    await over.body?.cancel();
  } finally {
    await limit(100);
  }
});
