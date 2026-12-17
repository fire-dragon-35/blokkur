import { Stack } from '@frame/core';
import { Text } from '@frame/ui';
import type { Tier } from '../lib/format';
import { Cube } from './Cube';

const TIERS: [Tier, string][] = [
  [6, '90+'],
  [5, '85+'],
  [4, '80+'],
  [3, '70+'],
  [2, '60+'],
  [1, 'below 60'],
];

export function TierLegend({ what }: { what: string }) {
  return (
    <Stack direction="row" gap={3} wrap align="center">
      <Text size="xs" tone="secondary">
        Cube and name colour show the tier, from {what}:
      </Text>
      {TIERS.map(([tier, range]) => (
        <Stack key={tier} as="span" direction="row" gap={1} align="center">
          <Cube tier={tier} size={10} />
          <Text size="xs" tone="secondary">
            Tier {tier} ({range})
          </Text>
        </Stack>
      ))}
    </Stack>
  );
}
