import { Stack, Text } from '../ui';
import { score as formatScore, tier as tierOf } from '../lib/format';
import { Cube } from './Cube';
import styles from './TierName.module.css';
import { ExternalLink } from './ExternalLink';

export interface TierNameProps {
  name: string;
  tier: number | null;
  href?: string;
}

export function TierScore({ score, tier }: { score: number | null; tier: number | null }) {
  if (score === null)
    return (
      <Text size="sm" tone="secondary">
        not enough data
      </Text>
    );
  const arc = 'M2 26 A22 22 0 0 1 46 26';
  return (
    <svg
      className={[styles.score, styles[`t${tierOf(tier)}`]].join(' ')}
      width="48"
      height="28"
      viewBox="0 0 48 28"
      role="img"
      aria-label={`score ${formatScore(score)}`}
    >
      <path d={arc} pathLength={100} className={styles.track} />
      <path d={arc} pathLength={100} strokeDasharray={`${score} 100`} />
      <text x="24" y="27" textAnchor="middle">
        {formatScore(score)}
      </text>
    </svg>
  );
}

export function TierName({ name, tier: value, href }: TierNameProps) {
  const tier = tierOf(value);
  const label = (
    <Text size="md" weight="medium" className={[styles.name, styles[`t${tier}`]].join(' ')}>
      {name}
    </Text>
  );
  return (
    <Stack as="span" direction="row" gap="line" align="center">
      <Cube tier={tier} />
      {href ? (
        <ExternalLink href={href} className={styles.link}>
          {label}
        </ExternalLink>
      ) : (
        label
      )}
    </Stack>
  );
}
