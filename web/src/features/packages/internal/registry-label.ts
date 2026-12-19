const REGISTRY: Record<string, string> = { pypi: 'PyPI', npm: 'npm' };

export function registryLabel(registry: string): string {
  return REGISTRY[registry] ?? registry;
}
