import { useState } from 'react';
import styles from './Code.module.css';

export interface CodeProps {
  children: string;
  label: string;
  action?: string;
}

export function Code({ children, label, action = 'copy' }: CodeProps) {
  const [copied, setCopied] = useState(false);
  const copy = async () => {
    await navigator.clipboard.writeText(children);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  };
  return (
    <div className={styles.code}>
      {/* eslint-disable-next-line jsx-a11y/no-noninteractive-tabindex */}
      <pre className={styles.pre} tabIndex={0} aria-label={label}>
        <code>{children}</code>
      </pre>
      <button type="button" className={styles.copy} onClick={copy} aria-label={`Copy ${label}`}>
        {copied ? 'copied' : action}
      </button>
    </div>
  );
}
