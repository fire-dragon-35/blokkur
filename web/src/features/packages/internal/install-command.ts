export function installCommand(registry: string, name: string): string {
  return registry === 'npm' ? `npm install ${name}` : `pip install ${name}`;
}
