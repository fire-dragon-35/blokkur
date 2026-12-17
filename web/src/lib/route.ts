import { useEffect, useState } from 'react';

export type Route =
  | { page: 'packages' }
  | { page: 'servers' }
  | { page: 'package'; registry: string; name: string }
  | { page: 'server'; name: string }
  | { page: 'missing' };

export const packagesHref = '#/';
export const serversHref = '#/mcp';
export const packageHref = (registry: string, name: string) =>
  `#/packages/${registry}/${encodeURIComponent(name)}`;
export const serverHref = (name: string) => `#/mcp/${encodeURIComponent(name)}`;

export function parseRoute(hash: string): Route {
  const parts = hash.replace(/^#\/?/, '').split('/').filter(Boolean);
  const [first, second, third] = parts;
  if (!first) return { page: 'packages' };
  if (first === 'mcp' && parts.length === 1) return { page: 'servers' };
  if (first === 'mcp' && second && parts.length === 2)
    return { page: 'server', name: decodeURIComponent(second) };
  if (first === 'packages' && second && third && parts.length === 3)
    return { page: 'package', registry: second, name: decodeURIComponent(third) };
  return { page: 'missing' };
}

export function useRoute(): Route {
  const [route, setRoute] = useState(() => parseRoute(location.hash));
  useEffect(() => {
    const update = () => {
      setRoute(parseRoute(location.hash));
      scrollTo(0, 0);
    };
    addEventListener('hashchange', update);
    return () => removeEventListener('hashchange', update);
  }, []);
  return route;
}
