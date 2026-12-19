import { useState } from 'react';
import { Icon } from './Icon';
import styles from './Install.module.css';

export function Install({ command }: { command: string }) {
  const [copied, setCopied] = useState(false);
  const copy = async () => {
    await navigator.clipboard.writeText(command);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  };
  return (
    <button
      type="button"
      className={styles.install}
      onClick={copy}

      aria-label={`Copy ${command}`}
    >
      <span className={styles.command}>{command}</span>
      <span className={styles.state} aria-live="polite">
        {copied ? 'copied' : <Icon name="copy" />}
      </span>
    </button>
  );
}
