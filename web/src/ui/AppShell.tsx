import type { ReactNode } from 'react';
import styles from './AppShell.module.css';

export interface AppShellProps {
  navigation: ReactNode;
  footer: ReactNode;
  children: ReactNode;
}

export function AppShell({ navigation, footer, children }: AppShellProps) {
  return (
    <div className={styles.shell}>
      <div className={styles.navigation}>{navigation}</div>
      <main className={styles.main}>{children}</main>
      {footer}
    </div>
  );
}
