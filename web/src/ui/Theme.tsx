import { useLayoutEffect, type ReactNode } from 'react';

export type ThemeMode = 'dark' | 'light';

export function Theme({ mode, children }: { mode: ThemeMode; children: ReactNode }) {
  useLayoutEffect(() => {
    document.documentElement.dataset.themeMode = mode;
  }, [mode]);
  return <>{children}</>;
}
