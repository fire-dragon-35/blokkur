import { Stack } from '@frame/core';
import { Text } from '@frame/ui';
import { score as formatScore } from '../lib/format';
import styles from './ScoreRing.module.css';

const LENGTH = 69.1;

export function ScoreRing({ score }: { score: number }) {
  const arc = (LENGTH * Math.max(0, Math.min(100, score))) / 100;
  return (
    <Stack as="span" direction="row" gap={2} align="center">
      <svg aria-hidden="true" width="22" height="22" viewBox="0 0 28 28">
        <circle className={styles.track} cx="14" cy="14" r="11" />
        <circle
          className={styles.arc}
          cx="14"
          cy="14"
          r="11"
          strokeDasharray={`${arc} ${LENGTH}`}
          transform="rotate(-90 14 14)"
        />
      </svg>
      <Text size="xl" weight="medium" aria-label={`Rank score ${formatScore(score)} of 100`}>
        {formatScore(score)}
      </Text>
    </Stack>
  );
}
