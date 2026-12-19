import type { ReactNode } from 'react';
import { Container } from './Container';
import styles from './Footer.module.css';

export function Footer({ brand, children }: { brand: ReactNode; children: ReactNode }) {
  return (
    <footer className={styles.footer}>
      <Container>
        <div className={styles.inner}>
          <div className={styles.brand}>{brand}</div>
          <div className={styles.legal}>{children}</div>
        </div>
      </Container>
    </footer>
  );
}
