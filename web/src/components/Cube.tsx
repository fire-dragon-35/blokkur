import type { Tier } from '../lib/format';
import styles from './Cube.module.css';

export interface CubeProps {
  tier?: Tier;
  size?: number;
  x?: number;
  y?: number;
}

export function Cube({ tier, size = 12, x, y }: CubeProps) {
  const tone = tier ? styles[`t${tier}`] : styles.logo;
  return (
    <svg
      aria-hidden="true"
      width={size}
      height={size}
      x={x}
      y={y}
      viewBox="0 0 24 24"
      className={[styles.cube, tone].join(' ')}
    >
      <polygon className={styles.top} points="12,2 22,7.5 12,13 2,7.5" />
      <polygon className={styles.left} points="2,7.5 12,13 12,22.5 2,17" />
      <polygon className={styles.right} points="22,7.5 12,13 12,22.5 22,17" />
    </svg>
  );
}
