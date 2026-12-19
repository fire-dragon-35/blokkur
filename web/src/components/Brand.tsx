import { Stack, Text } from '../ui';
import styles from './Brand.module.css';
import { Cube } from './Cube';

export function Brand() {
  return (
    <Stack as="span" direction="row" gap="line" align="center">
      <Cube size={20} />
      <Text size="md" weight="medium" className={styles.name}>
        blokkur
      </Text>
    </Stack>
  );
}
