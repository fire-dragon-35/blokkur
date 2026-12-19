import type { HTMLAttributes } from 'react';
import { cx } from './cx';
import styles from './Page.module.css';
import type { Space } from './spacing';

function PageRoot({ className, ...rest }: HTMLAttributes<HTMLDivElement>) {
  return <div className={cx(styles.page, className)} {...rest} />;
}

function PageHeader({ className, ...rest }: HTMLAttributes<HTMLElement>) {
  return <header className={cx(styles.header, className)} {...rest} />;
}

function PageContent({
  gap = 'section',
  className,
  ...rest
}: HTMLAttributes<HTMLDivElement> & { gap?: Extract<Space, 'section' | 'landing'> }) {
  return <div className={cx(styles.content, styles[gap], className)} {...rest} />;
}

export const Page = Object.assign(PageRoot, { Header: PageHeader, Content: PageContent });
