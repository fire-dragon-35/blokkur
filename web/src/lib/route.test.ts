import { describe, expect, it } from 'vitest';
import { packageHref, parseRoute, serverHref } from './route';

describe('routes', () => {
  it('parses every page', () => {
    expect(parseRoute('')).toEqual({ page: 'packages' });
    expect(parseRoute('#/')).toEqual({ page: 'packages' });
    expect(parseRoute('#/mcp')).toEqual({ page: 'servers' });
    expect(parseRoute('#/nope/here')).toEqual({ page: 'missing' });
  });

  it('round-trips names with slashes and scopes', () => {
    expect(parseRoute(serverHref('io.github.upstash/context7'))).toEqual({
      page: 'server',
      name: 'io.github.upstash/context7',
    });
    expect(parseRoute(packageHref('npm', '@supabase/supabase-js'))).toEqual({
      page: 'package',
      registry: 'npm',
      name: '@supabase/supabase-js',
    });
  });
});
