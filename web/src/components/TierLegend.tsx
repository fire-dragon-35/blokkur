import { Stack, Text } from '../ui';
import type { Tier } from '../lib/format';
import { Cube } from './Cube';

const TIERS: [Tier, string][] = [
  [5, 'score 95–100'],
  [4, 'score 80–95'],
  [3, 'score 50–80'],
  [2, 'score 20–50'],
  [1, 'score 0–20'],
];

export function TierLegend({ what, vertical }: { what?: string; vertical?: boolean }) {
  return (
    <Stack
      direction={vertical ? 'column' : 'row'}
      gap={vertical ? 'line' : 'group'}
      wrap={!vertical}
      align={vertical ? 'start' : 'center'}
    >
      {what && (
        <Text size="xs" tone="secondary">
          Cube and name colour show the tier, from {what}:
        </Text>
      )}
      {TIERS.map(([tier, range]) => (
        <Stack key={tier} as="span" direction="row" gap="hair" align="center">
          <Cube tier={tier} size={vertical ? 14 : 10} />
          <Text size={vertical ? 'md' : 'xs'} tone={vertical ? undefined : 'secondary'}>
            Tier {tier}{' '}
            <Text as="span" size={vertical ? 'md' : 'xs'} tone="secondary">
              {range}
            </Text>
          </Text>
        </Stack>
      ))}
    </Stack>
  );
}
