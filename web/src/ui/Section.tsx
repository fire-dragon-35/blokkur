import type { ReactNode } from 'react';
import { Heading } from './Heading';
import { Stack } from './Stack';

export interface SectionProps {
  title?: string;
  label?: string;
  children: ReactNode;
}

export function Section({ title, label, children }: SectionProps) {
  return (
    <Stack as="section" gap="group" aria-label={title ? undefined : label}>
      {title && <Heading level={2}>{title}</Heading>}
      <Stack gap="line">{children}</Stack>
    </Stack>
  );
}
