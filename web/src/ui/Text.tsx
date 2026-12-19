import type { ElementType, HTMLAttributes } from 'react';
import { cx } from './cx';
import styles from './Text.module.css';

export interface TextProps extends HTMLAttributes<HTMLElement> {
  as?: ElementType;
  size?: 'xs' | 'sm' | 'md' | 'lg' | 'xl';
  tone?: 'default' | 'secondary' | 'muted';
  weight?: 'regular' | 'medium' | 'semibold' | 'bold';
  nowrap?: boolean;
  align?: 'start' | 'center';
}

export function Text({
  as: Tag = 'span',
  size = 'sm',
  tone = 'default',
  weight = 'regular',
  nowrap,
  align = 'start',
  className,
  ...rest
}: TextProps) {
  return (
    <Tag
      className={cx(
        styles.text,
        styles[size],
        styles[tone],
        styles[weight],
        nowrap && styles.nowrap,
        align === 'center' && styles.center,
        className,
      )}
      {...rest}
    />
  );
}
