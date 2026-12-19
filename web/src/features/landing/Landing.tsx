import { Code, Grid, Heading, Page, Section, Stack, Text } from '../../ui';
import type { BlocksRepository } from '../../data/blocks-contract';
import { AgentDemo } from './AgentDemo';
import { Cottage } from './Cottage';
import styles from './Landing.module.css';
import { Pricing } from './Pricing';
import { TopLists } from './TopLists';

export function Landing({ blocks }: { blocks: BlocksRepository }) {
  return (
    <Page>
      <Page.Content gap="landing">
        <>
          <Section label="Intro">
            <Grid>
              <Grid.Item mdSpan={6}>
                <Stack justify="center" className={styles.fill}>
                  <Heading level="display">Package and MCP server lists for your agent</Heading>
                  <Text size="lg" tone="secondary">
                    Stop reinventing the wheel. Start building with already tried and proven
                    solutions.
                  </Text>
                  <Code
                    label="agent prompt"
                    action="copy prompt"
                  >{`Read ${location.origin}/get-started.md and set up blokkur`}</Code>
                </Stack>
              </Grid.Item>
              <Grid.Item mdSpan={6}>
                <Stack align="end" justify="center" className={styles.fill}>
                  <Cottage />
                </Stack>
              </Grid.Item>
            </Grid>
          </Section>
          <Section label="Agent demo">
            <AgentDemo blocks={blocks} />
          </Section>
          <Section label="Top lists">
            <TopLists blocks={blocks} />
          </Section>
          <Pricing />
        </>
      </Page.Content>
    </Page>
  );
}
