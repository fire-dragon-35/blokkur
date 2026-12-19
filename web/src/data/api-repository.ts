import {
  PAGE_SIZE,
  type BlockHit,
  type BlocksRepository,
  type PackageRow,
  type ServerRow,
  type Slice,
} from './blocks-contract';

export function createApiRepository(
  base: string,
  key: string | undefined,
  request: typeof fetch = fetch,
): BlocksRepository {
  const get = async <T>(path: string): Promise<T> => {
    const res = await request(`${base}${path}`, {
      headers: key ? { Authorization: `Bearer ${key}` } : {},
    });
    if (!res.ok) {
      const body = (await res.json().catch(() => ({}))) as { error?: string };
      throw new Error(body.error ?? `api answered ${res.status}`);
    }
    return (await res.json()) as T;
  };
  const top = <T>(type: 'packages' | 'servers', page: number, size: number) =>
    get<Slice<T>>(`/v1/top?type=${type}&page=${page}&size=${size}`);
  return {
    packages: (page, size = PAGE_SIZE) => top<PackageRow>('packages', page, size),
    servers: (page, size = PAGE_SIZE) => top<ServerRow>('servers', page, size),
    search: async (labels, limit) => {
      const found = await get<Record<string, BlockHit[]>>(
        `/v1/search?labels=${encodeURIComponent(labels.join(','))}&limit=${limit}`,
      );
      const rows = new Map(
        Object.values(found)
          .flat()
          .map((hit) => [`${hit.registry}:${hit.name}`, hit]),
      );
      return [...rows.values()].slice(0, limit);
    },
  };
}
