interface Layer {
  name: string;
  label: string;
}

interface Scenario {
  kind: 'blocks';
  want: string;
  labels: string[];
  yours: string;
}

interface StackScenario {
  kind: 'stack';
  want: string;
  layers: Layer[];
  serverLabels: string[];
  yours: string;
}

export type AnyScenario = Scenario | StackScenario;

const STACK: StackScenario = {
  kind: 'stack',
  want: 'a full-stack web app with login, a database and payments',
  layers: [
    { name: 'framework', label: 'frontend/meta-frameworks' },
    { name: 'auth', label: 'auth/auth-frameworks' },
    { name: 'database', label: 'database/orm' },
    { name: 'payments', label: 'finance/payments' },
  ],
  serverLabels: ['database/agent-database-access'],
  yours: 'your screens and business logic',
};

export const SCENARIOS: AnyScenario[] = [
  {
    kind: 'blocks',
    want: 'a web scraper',
    labels: ['web/scraping', 'web/browser-automation'],
    yours: 'the parsing rules for your target sites',
  },
  STACK,
  {
    kind: 'blocks',
    want: 'an app that talks to several LLM providers',
    labels: ['ai/llm-clients', 'ai/llm-gateways'],
    yours: 'your prompts and your product logic',
  },
  {
    kind: 'blocks',
    want: 'a tool that generates PDF invoices',
    labels: ['documents/pdf-generation', 'finance/payments'],
    yours: 'your invoice layout and pricing rules',
  },
  {
    kind: 'blocks',
    want: 'an agent with long-term memory',
    labels: ['ai/agent-frameworks', 'ai/agent-memory'],
    yours: 'your agent prompts and the tools it calls',
  },
  {
    kind: 'blocks',
    want: 'a data analytics tool',
    labels: [
      'data-engineering/dataframes',
      'database/warehouse-clients',
      'data-engineering/query-engines',
    ],
    yours: 'your metrics and your queries',
  },
  {
    kind: 'blocks',
    want: 'a document search app',
    labels: ['database/vector-databases', 'ai/rag-pipelines'],
    yours: 'your documents and your ranking tweaks',
  },
];
