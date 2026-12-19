import { lazy, Suspense } from 'react';
import { AppShell, Container, Footer, Navbar, Stack, Theme } from './ui';
import { Brand } from './components/Brand';
import { ExternalLink } from './components/ExternalLink';
import type { BlocksRepository } from './data/blocks-contract';
import { Landing } from './features/landing/Landing';
import {
  homeHref,
  howHref,
  packagesHref,
  serversHref,
  sourcesHref,
  termsHref,
  useRoute,
} from './lib/route';

const ServersPage = lazy(() =>
  import('./features/mcp/ServersPage').then((m) => ({ default: m.ServersPage })),
);
const PackagesPage = lazy(() =>
  import('./features/packages/PackagesPage').then((m) => ({ default: m.PackagesPage })),
);
const HowItWorks = lazy(() =>
  import('./features/how/HowItWorks').then((m) => ({ default: m.HowItWorks })),
);
const SourcesPage = lazy(() =>
  import('./features/sources/SourcesPage').then((m) => ({ default: m.SourcesPage })),
);
const TermsPage = lazy(() =>
  import('./features/terms/TermsPage').then((m) => ({ default: m.TermsPage })),
);

export function App({ blocks }: { blocks: BlocksRepository }) {
  const route = useRoute();
  const onServers = route.page === 'servers';
  return (
    <Theme mode="dark">
      <AppShell
        navigation={
          <Navbar
            brand={<Brand />}
            brandLabel="blokkur, home"
            brandHref={homeHref}
            links={[
              { label: 'Packages', href: packagesHref, current: route.page === 'packages' },
              { label: 'MCP servers', href: serversHref, current: onServers },
              { label: 'How it works', href: howHref, current: route.page === 'how' },
            ]}
          />
        }
        footer={
          <Footer brand={<Brand />}>
            <Stack as="span" gap="line" align="center">
              <Stack as="span" direction="row" gap="item" wrap justify="center">
                <a href={packagesHref}>Packages</a>
                <a href={serversHref}>MCP servers</a>
                <a href={howHref}>How it works</a>
                <a href={sourcesHref}>Sources</a>
                <a href={termsHref}>Terms</a>
                <ExternalLink href="https://github.com/fire-dragon-35/blokkur">GitHub</ExternalLink>
              </Stack>
              <span>© 2026 blokkur</span>
            </Stack>
          </Footer>
        }
      >
        <Container>
          <Suspense fallback={null}>
            {route.page === 'home' ? (
              <Landing blocks={blocks} />
            ) : route.page === 'how' ? (
              <HowItWorks />
            ) : route.page === 'sources' ? (
              <SourcesPage />
            ) : route.page === 'terms' ? (
              <TermsPage />
            ) : onServers ? (
              <ServersPage blocks={blocks} route={route} />
            ) : (
              <PackagesPage blocks={blocks} route={route} />
            )}
          </Suspense>
        </Container>
      </AppShell>
    </Theme>
  );
}
