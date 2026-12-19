const PATHS = {
  download: 'M12 3v12M7 10l5 5 5-5M4 21h16',
  package: 'M3 7l9-4 9 4v10l-9 4-9-4zM3 7l9 4 9-4M12 11v10',
  repo: 'M5 4h11a3 3 0 0 1 3 3v13H8a3 3 0 0 1-3-3zM5 17a3 3 0 0 1 3-3h11',
  star: 'M12 2l3.1 6.3 6.9 1-5 4.9 1.2 6.8-6.2-3.3-6.2 3.3 1.2-6.8-5-4.9 6.9-1z',
  fork: 'M6 4a2 2 0 1 0 0 4 2 2 0 1 0 0-4zM18 4a2 2 0 1 0 0 4 2 2 0 1 0 0-4zM12 16a2 2 0 1 0 0 4 2 2 0 1 0 0-4zM6 8v1a3 3 0 0 0 3 3h6a3 3 0 0 0 3-3V8M12 12v4',
  issue: 'M12 3a9 9 0 1 0 0 18 9 9 0 1 0 0-18zM12 11a1 1 0 1 0 0 2 1 1 0 1 0 0-2z',
  people:
    'M9 5a3 3 0 1 0 0 6 3 3 0 1 0 0-6zM3 20a6 6 0 0 1 12 0M16 5a3 3 0 0 1 0 6M21 20a6 6 0 0 0-4-5.6',
  clock: 'M12 3a9 9 0 1 0 0 18 9 9 0 1 0 0-18zM12 7v5l3 2',
  commit: 'M12 9a3 3 0 1 0 0 6 3 3 0 1 0 0-6zM3 12h6M15 12h6',
  upload: 'M12 21V9M7 14l5-5 5 5M4 3h16',
  beaker: 'M9 3h6M10 3v6l-6 10a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2l-6-10V3M6.5 15h11',
  coverage: 'M12 3a9 9 0 1 0 9 9h-9z',
  shield: 'M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z',
  alert: 'M12 3l10 18H2zM12 10v5M12 18h.01',
  score: 'M4 20V10M10 20V4M16 20v-7M22 20H2',
  trend: 'M3 17l6-6 4 4 8-8M14 7h7v7',
  licence: 'M20 4c-6 0-12 4-13 13l-3 3M7 17l3-3M20 4c0 6-4 11-10 12M14 10H9',
  plug: 'M9 2v6M15 2v6M6 8h12v4a6 6 0 0 1-12 0zM12 18v4',
  tag: 'M3 3h8l10 10-8 8L3 11zM7.5 6.5a1 1 0 1 0 0 2 1 1 0 1 0 0-2z',
  hash: 'M5 9h14M5 15h14M10 3L8 21M16 3l-2 18',
  server: 'M4 4h16v6H4zM4 14h16v6H4zM8 7h.01M8 17h.01',
  link: 'M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1',
  tool: 'M14.7 6.3a4 4 0 0 0-5.4 5.2L3 17.8V21h3.2l6.3-6.3a4 4 0 0 0 5.2-5.4l-2.6 2.6-2.4-.6-.6-2.4z',
  wrench: 'M4 20l9-9M14 4a4 4 0 0 0 4 5l2-1-3-3 1-2a4 4 0 0 0-4 1z',
  check: 'M4 12l5 5L20 6',
  badge:
    'M12 3l2.5 2 3-.3 1 3 2.5 1.8-1.2 2.9 1.2 2.9-2.5 1.8-1 3-3-.3-2.5 2-2.5-2-3 .3-1-3L3 15.9l1.2-2.9L3 10.1l2.5-1.8 1-3 3 .3z',
  gauge: 'M4 18a8 8 0 1 1 16 0M12 18l4-6',
  key: 'M14 4a6 6 0 1 1-4.5 10L4 19.5V22h3v-2h2v-2h2l1.5-1.5A6 6 0 0 1 14 4zM16 8h.01',
  copy: 'M9 9h11v11H9zM5 15H4V4h11v1',
} as const;

export type IconName = keyof typeof PATHS;

export function Icon({ name }: { name: IconName }) {
  return (
    <svg
      aria-hidden="true"
      width="12"
      height="12"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      <path d={PATHS[name]} />
    </svg>
  );
}
