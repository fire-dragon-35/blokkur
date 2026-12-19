import { useEffect, useState } from 'react';

export type Route = {
  page: 'home' | 'packages' | 'servers' | 'how' | 'sources' | 'terms';
  number: number;
};

export const homeHref = '#/';
export const packagesHref = '#/packages';
export const serversHref = '#/mcp';
export const howHref = '#/how';
export const sourcesHref = '#/sources';
export const termsHref = '#/terms';

export function parseRoute(hash: string): Route {
  const [path = '', query = ''] = hash.replace(/^#\/?/, '').split('?');
  const params = new URLSearchParams(query);
  const number = Number(params.get('page'));
  const name = path.replace(/\/$/, '');
  return {
    page:
      name === 'mcp'
        ? 'servers'
        : name === 'how'
          ? 'how'
          : name === 'sources'
            ? 'sources'
            : name === 'terms'
              ? 'terms'
              : name === 'packages' || params.has('page')
                ? 'packages'
                : 'home',
    number: Number.isInteger(number) && number > 1 ? number : 1,
  };
}

export function pageHref(route: Route, number: number): string {
  const base = route.page === 'servers' ? serversHref : packagesHref;
  return number > 1 ? `${base}?page=${number}` : base;
}

function current(): Route {
  const route = parseRoute(location.hash);
  if (route.page === 'packages' && !location.hash.startsWith(packagesHref))
    history.replaceState(null, '', pageHref(route, route.number));
  return route;
}

export function useRoute(): Route {
  const [route, setRoute] = useState(current);
  useEffect(() => {
    const update = () => {
      setRoute(current());
      scrollTo(0, 0);
    };
    addEventListener('hashchange', update);
    return () => removeEventListener('hashchange', update);
  }, []);
  return route;
}
