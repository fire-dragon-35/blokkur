import type { HTMLAttributes } from 'react';
import { cx } from './cx';
import styles from './Grid.module.css';
import type { Space } from './spacing';

type Span = 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12;

export interface GridProps extends Omit<HTMLAttributes<HTMLDivElement>, 'style'> {
  gap?: Space;
}

interface GridItemProps extends Omit<HTMLAttributes<HTMLDivElement>, 'style'> {
  span?: Span;
  mdSpan?: Span;
}

function GridRoot({ gap = 'item', className, ...rest }: GridProps) {
  return <div className={cx(styles.grid, styles[`gap-${gap}`], className)} {...rest} />;
}

function GridItem({ span = 12, mdSpan, className, ...rest }: GridItemProps) {
  return (
    <div
      className={cx(
        styles.item,
        styles[`span-${span}`],
        mdSpan && styles[`md-${mdSpan}`],
        className,
      )}
      {...rest}
    />
  );
}

export const Grid = Object.assign(GridRoot, { Item: GridItem });
