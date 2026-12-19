import { Section, Table, Text, type Column } from '../../ui';
import { termsHref } from '../../lib/route';

const PRO_PRICE = '$19/month';

interface Plan {
  name: string;
  price: string;
  limit: string;
}

const PLANS: Plan[] = [
  { name: 'Free', price: '$0', limit: '100' },
  { name: 'Pro', price: PRO_PRICE, limit: '50,000' },
];

const COLUMNS: Column<Plan>[] = [
  { key: 'name', header: 'Plan', cell: (r) => r.name },
  { key: 'price', header: 'Price', cell: (r) => r.price },
  { key: 'limit', header: 'Requests per day', cell: (r) => r.limit },
];

export function Pricing() {
  return (
    <Section title="Pricing">
      <Table caption="Plans" columns={COLUMNS} rows={PLANS} rowKey={(r) => r.name} />
      <Text tone="secondary">
        MCP and API share the limits. <a href={termsHref}>Terms</a>.
      </Text>
    </Section>
  );
}
