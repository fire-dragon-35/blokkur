import { Stack } from '@frame/core';
import { Text } from '@frame/ui';
import { Cube } from './Cube';

export function Brand() {
  return (
    <Stack as="span" direction="row" gap={2} align="center">
      <Cube size={20} />
      <Text size="md" weight="medium">
        blokkur
      </Text>
    </Stack>
  );
}
