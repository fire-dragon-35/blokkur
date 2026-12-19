import type { ElementType, HTMLAttributes } from 'react';
import styles from './Container.module.css';
import { cx } from './cx';

export interface ContainerProps extends HTMLAttributes<HTMLElement> {
  as?: ElementType;
}

export function Container({ as: Tag = 'div', className, ...rest }: ContainerProps) {
  return <Tag className={cx(styles.container, className)} {...rest} />;
}
