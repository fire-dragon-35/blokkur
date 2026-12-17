import { AppShell, Container } from '@frame/core';
import { Footer, Navbar } from '@frame/site';
import { ThemeProvider } from '@frame/themes';
import { Brand } from './components/Brand';
import type { Blocks } from './data/client';
import { NotFound, PackageDetailPage, ServerDetailPage } from './features/detail/DetailPages';
import { ServersPage } from './features/mcp/ServersPage';
import { PackagesPage } from './features/packages/PackagesPage';
import { packagesHref, serversHref, useRoute, type Route } from './lib/route';
import { blokkurTheme } from './theme';

function Screen({ route, blocks }: { route: Route; blocks: Blocks }) {
  switch (route.page) {
    case 'packages':
      return <PackagesPage blocks={blocks} />;
    case 'servers':
      return <ServersPage blocks={blocks} />;
    case 'package':
      return <PackageDetailPage blocks={blocks} registry={route.registry} name={route.name} />;
    case 'server':
      return <ServerDetailPage blocks={blocks} name={route.name} />;
    default:
      return <NotFound what="page" />;
  }
}

export function App({ blocks }: { blocks: Blocks }) {
  const route = useRoute();
  const onServers = route.page === 'servers' || route.page === 'server';
  return (
    <ThemeProvider theme={blokkurTheme} mode="dark">
      <AppShell
        navigation={
          <Navbar
            brand={<Brand />}
            brandLabel="blokkur, home"
            brandHref={packagesHref}
            size="wide"
            links={[
              { label: 'Packages', href: packagesHref, current: !onServers },
              { label: 'MCP servers', href: serversHref, current: onServers },
            ]}
          />
        }
        footer={
          <Footer
            brand={<Brand />}
            tagline="Reusable building blocks, ranked by real-world signals."
            size="wide"
            columns={[
              {
                title: 'Data',
                links: [
                  { label: 'Glama', href: 'https://glama.ai' },
                  { label: 'MCP Registry', href: 'https://registry.modelcontextprotocol.io' },
                  { label: 'deps.dev', href: 'https://deps.dev' },
                  { label: 'pypistats', href: 'https://pypistats.org' },
                ],
              },
            ]}
            legal="MCP server data from Glama, under its API Data License."
          />
        }
      >
        <Container size="wide">
          <Screen route={route} blocks={blocks} />
        </Container>
      </AppShell>
    </ThemeProvider>
  );
}
