import { Stack } from '@frame/core';
import { Text } from '@frame/ui';
import { tier as tierOf } from '../lib/format';
import { Cube } from './Cube';
import styles from './TierName.module.css';

export interface TierNameProps {
  name: string;
  score: number;
  href?: string;
}

export function TierName({ name, score, href }: TierNameProps) {
  const tier = tierOf(score);
  const label = (
    <Text size="md" weight="medium" className={[styles.name, styles[`t${tier}`]].join(' ')}>
      {name}
    </Text>
  );
  return (
    <Stack as="span" direction="row" gap={2} align="center">
      <Cube tier={tier} />
      {href ? (
        <a href={href} className={styles.link}>
          {label}
        </a>
      ) : (
        label
      )}
    </Stack>
  );
}
