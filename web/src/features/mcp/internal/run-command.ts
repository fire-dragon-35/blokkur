const RUNNERS: Record<string, string> = { npm: 'npx -y', pypi: 'uvx' };

export function runCommand(pkg: string): string {
  const [registry, ...rest] = pkg.split(':');
  const runner = RUNNERS[registry ?? ''];
  return runner ? `${runner} ${rest.join(':')}` : pkg;
}
