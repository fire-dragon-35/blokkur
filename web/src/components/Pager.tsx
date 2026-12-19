import { Button, Stack, Text } from '../ui';
import { PAGE_SIZE } from '../data/blocks-contract';
import { count } from '../lib/format';
import { pageHref, type Route } from '../lib/route';

export function Pager({ route, total }: { route: Route; total: number }) {
  const pages = Math.max(1, Math.ceil(total / PAGE_SIZE));
  const go = (number: number) => () => {
    location.hash = pageHref(route, number);
  };
  return (
    <Stack direction="row" gap="group" align="center" justify="center" as="nav" aria-label="Pages">
      <Button variant="secondary" disabled={route.number <= 1} onClick={go(route.number - 1)}>
        ‹ Prev
      </Button>
      <Text tone="secondary">
        Page {count(route.number)} of {count(pages)}
      </Text>
      <Button variant="secondary" disabled={route.number >= pages} onClick={go(route.number + 1)}>
        Next ›
      </Button>
    </Stack>
  );
}
