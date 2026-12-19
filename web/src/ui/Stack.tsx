import type { ElementType, HTMLAttributes } from 'react';
import { cx } from './cx';
import type { Space } from './spacing';
import styles from './Stack.module.css';

export interface StackProps extends Omit<HTMLAttributes<HTMLElement>, 'style'> {
  as?: ElementType;
  direction?: 'row' | 'column';
  gap?: Space;
  align?: 'start' | 'center' | 'end' | 'stretch' | 'baseline';
  justify?: 'start' | 'center' | 'end' | 'between';
  wrap?: boolean;
}

export function Stack({
  as: Tag = 'div',
  direction = 'column',
  gap = 'item',
  align,
  justify,
  wrap,
  className,
  ...rest
}: StackProps) {
  return (
    <Tag
      className={cx(
        styles.stack,
        styles[direction],
        styles[`gap-${gap}`],
        align && styles[`align-${align}`],
        justify && styles[`justify-${justify}`],
        wrap && styles.wrap,
        className,
      )}
      {...rest}
    />
  );
}
