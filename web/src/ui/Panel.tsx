import type { ElementType, HTMLAttributes } from 'react';
import { cx } from './cx';
import styles from './Panel.module.css';

export interface PanelProps extends HTMLAttributes<HTMLElement> {
  as?: ElementType;
  flush?: boolean;
}

export function Panel({ as: Tag = 'section', flush, className, ...rest }: PanelProps) {
  return <Tag className={cx(styles.panel, flush && styles.flush, className)} {...rest} />;
}
