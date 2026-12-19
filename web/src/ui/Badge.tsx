import type { HTMLAttributes } from 'react';
import styles from './Badge.module.css';
import { cx } from './cx';

export function Badge({ className, ...rest }: HTMLAttributes<HTMLSpanElement>) {
  return <span className={cx(styles.badge, className)} {...rest} />;
}
