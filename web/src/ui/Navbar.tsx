import { useEffect, useRef, type ReactNode } from 'react';
import { Container } from './Container';
import styles from './Navbar.module.css';

interface NavLink {
  label: string;
  href: string;
  current?: boolean;
}

export interface NavbarProps {
  brand: ReactNode;
  brandLabel: string;
  brandHref: string;
  links: NavLink[];
}

export function Navbar({ brand, brandLabel, brandHref, links }: NavbarProps) {
  const menu = useRef<HTMLDetailsElement>(null);
  useEffect(() => {
    const close = () => {
      if (menu.current) menu.current.open = false;
    };
    const onPointer = (e: PointerEvent) => {
      if (menu.current?.open && !menu.current.contains(e.target as Node)) close();
    };
    const onClick = (e: MouseEvent) => {
      const t = e.target as HTMLElement;
      if (menu.current?.open && menu.current.contains(t) && t.closest('a, button')) close();
    };
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') close();
    };
    document.addEventListener('pointerdown', onPointer);
    document.addEventListener('click', onClick);
    document.addEventListener('keydown', onKey);
    addEventListener('hashchange', close);
    return () => {
      document.removeEventListener('pointerdown', onPointer);
      document.removeEventListener('click', onClick);
      document.removeEventListener('keydown', onKey);
      removeEventListener('hashchange', close);
    };
  }, []);
  const items = links.map((l) => (
    <a
      key={l.href}
      href={l.href}
      className={styles.link}
      aria-current={l.current ? 'page' : undefined}
    >
      {l.label}
    </a>
  ));
  return (
    <header className={styles.bar}>
      <Container>
        <div className={styles.row}>
          <a href={brandHref} className={styles.brand} aria-label={brandLabel}>
            {brand}
          </a>
          <nav className={styles.nav} aria-label="Main">
            {items}
          </nav>
          <details ref={menu} className={styles.menu}>
            <summary className={styles.burger} aria-label="Menu">
              <span />
              <span />
              <span />
            </summary>
            <div className={styles.sheet}>
              <nav aria-label="Main (Menu)" className={styles.sheetNav}>
                {items}
              </nav>
            </div>
          </details>
        </div>
      </Container>
    </header>
  );
}
