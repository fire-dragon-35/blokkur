export function repoUrl(host: string | null, repo: string): string {
  return `https://${host === 'gitlab' ? 'gitlab.com' : 'github.com'}/${repo}`;
}
