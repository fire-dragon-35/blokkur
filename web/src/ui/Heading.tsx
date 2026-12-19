import type { ElementType, HTMLAttributes } from 'react';
import { cx } from './cx';
import styles from './Heading.module.css';

export interface HeadingProps extends HTMLAttributes<HTMLHeadingElement> {
  level: 'display' | 1 | 2 | 3;
  as?: ElementType;
}

const TAG = { display: 'h1', 1: 'h1', 2: 'h2', 3: 'h3' } as const;

export function Heading({ level, as, className, ...rest }: HeadingProps) {
  const Tag = as ?? TAG[level];
  return <Tag className={cx(styles.heading, styles[`l${level}`], className)} {...rest} />;
}
