import { Heading, Page, Section, Text } from '../../ui';
import type { ReactNode } from 'react';
import { ExternalLink } from '../../components/ExternalLink';
import { sourcesHref } from '../../lib/route';

const TERMS: [string, ReactNode][] = [
  [
    'Our data',
    'The rankings, scores, labels and the compilation of all data on blokkur are ours. You may use them through the website, the MCP server and the API, for your own projects and your own agents.',
  ],
  [
    'Not allowed',
    'Copying the data in bulk; making it available as a dataset, mirror, feed or API; using it to build or train a competing directory or ranking; scraping the website or going around API limits; sharing an API key or putting it in a publicly distributed client.',
  ],
  [
    'Credit',
    <>
      If you show blokkur rankings or scores to others, name blokkur and link to{' '}
      <ExternalLink href="https://blokkur.com">blokkur.com</ExternalLink> next to them.
    </>,
  ],
  [
    'Data from others',
    <>
      Data from our <a href={sourcesHref}>sources</a> stays under their own terms. These terms do
      not limit what their licences allow, such as ecosyste.ms data under CC BY-SA 4.0.
    </>,
  ],
  [
    'No warranty',
    'Rankings are signals from public data, not advice. Data can be missing, late or wrong. Check a package before you depend on it. blokkur is provided as is.',
  ],
  [
    'Changes',
    'We may change these terms, the limits and the API, and revoke keys that break these terms.',
  ],
];

export function TermsPage() {
  return (
    <Page>
      <Page.Header>
        <Heading level={1}>Terms of use</Heading>
        <Text tone="secondary">For the website, the MCP server and the API.</Text>
      </Page.Header>
      <Page.Content>
        <>
          {TERMS.map(([title, body]) => (
            <Section key={title} title={title}>
              <Text>{body}</Text>
            </Section>
          ))}
        </>
      </Page.Content>
    </Page>
  );
}
