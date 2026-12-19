import { Text } from '../../ui';
import type { ReactNode } from 'react';
import { repoUrl } from '../../lib/repo-url';
import { Install } from '../Install';
import { TierName } from '../TierName';
import styles from './Row.module.css';

export function RowLead({
  name,
  tier,
  repo,
  version,
  description,
  installs,
}: {
  name: string;
  tier: number | null;
  repo: { host: string | null; path: string | null };
  version?: ReactNode;
  description: string | null;
  installs: string[];
}) {
  return (
    <div className={styles.intro}>
      <span className={styles.title}>
        <TierName
          name={name}
          tier={tier}
          href={repo.path ? repoUrl(repo.host, repo.path) : undefined}
        />
        {version && (
          <Text as="span" size="xs" tone="secondary">
            {version}
          </Text>
        )}
      </span>
      {description && (
        <Text tone="secondary" as="p">
          {description}
        </Text>
      )}
      {installs.map((command) => (
        <Install key={command} command={command} />
      ))}
    </div>
  );
}
