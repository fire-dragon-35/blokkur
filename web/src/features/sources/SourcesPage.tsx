import { Heading, Page, Section, Stack, Text } from '../../ui';
import { ExternalLink } from '../../components/ExternalLink';

const SOURCES: [string, string, string][] = [
  ['PyPI', 'https://pypi.org', 'package versions and descriptions'],
  ['npm', 'https://www.npmjs.com', 'package versions and descriptions'],
  ['pypistats', 'https://pypistats.org', 'PyPI downloads'],
  ['deps.dev', 'https://deps.dev', 'versions, advisories and OpenSSF Scorecard'],
  ['osv.dev', 'https://osv.dev', 'vulnerability severity'],
  ['ecosyste.ms', 'https://ecosyste.ms', 'dependent packages and repos'],
  ['GitHub', 'https://github.com', 'stars, pushes, releases, commits, CI, contributors'],
  ['GitLab', 'https://gitlab.com', 'the same repo signals for GitLab repos'],
  [
    'MCP Registry',
    'https://registry.modelcontextprotocol.io',
    'the MCP server list and the npm and PyPI packages of each server',
  ],
];

export function SourcesPage() {
  return (
    <Page>
      <Page.Header>
        <Heading level={1}>Sources and licences</Heading>
        <Text tone="secondary">
          Every number on blokkur comes from one of these public sources.
        </Text>
      </Page.Header>
      <Page.Content>
        <>
          <Section title="Sources">
            <Stack gap="hair">
              {SOURCES.map(([name, href, gives]) => (
                <Text key={name}>
                  <ExternalLink href={href}>{name}</ExternalLink>{' '}
                  <Text as="span" tone="secondary">
                    {gives}
                  </Text>
                </Text>
              ))}
            </Stack>
          </Section>
          <Section title="Licences">
            <Text>
              Dependent packages and repos come from{' '}
              <ExternalLink href="https://ecosyste.ms">ecosyste.ms</ExternalLink>, licensed under{' '}
              <ExternalLink href="https://creativecommons.org/licenses/by-sa/4.0/">
                CC BY-SA 4.0
              </ExternalLink>
              .
            </Text>
            <Text tone="secondary">The other sources are used under their own terms of use.</Text>
          </Section>
        </>
      </Page.Content>
    </Page>
  );
}
