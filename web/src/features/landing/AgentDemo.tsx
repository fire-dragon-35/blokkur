import { Grid, Panel, Stack, Text } from '../../ui';
import { useEffect, useRef, useState } from 'react';
import { Num } from '../../components/row/Line';
import { Icon } from '../../components/Icon';
import { TierName, TierScore } from '../../components/TierName';
import type { BlockHit, BlocksRepository } from '../../data/blocks-contract';
import { change, count } from '../../lib/format';
import { registryLabel } from '../packages/internal/registry-label';
import { SCENARIOS, type AnyScenario } from './agent-scenarios';
import { curate, stemOf } from './curate';
import framed from '../../components/Framed.module.css';
import styles from './AgentDemo.module.css';

const CYCLE_MS = 8000;
const TYPE_MS = 900;
const FETCH_LIMIT = 40;
const PACKAGES = 3;
const SERVERS = 2;
const ROWS = PACKAGES + SERVERS;

interface Row {
  hit: BlockHit;
  layer?: string;
}

interface Shown {
  scenario: AnyScenario;
  rows: Row[];
}

const isMcp = (h: BlockHit) => h.registry === 'mcp';

async function load(blocks: BlocksRepository, scenario: AnyScenario): Promise<Shown | null> {
  if (scenario.kind === 'blocks') {
    const hits = curate(await blocks.search(scenario.labels, FETCH_LIMIT));
    const packages = hits.filter((h) => !isMcp(h)).slice(0, PACKAGES);
    const servers = hits.filter(isMcp).slice(0, SERVERS);
    if (packages.length < PACKAGES || servers.length < SERVERS) return null;
    return { scenario, rows: [...packages, ...servers].map((hit) => ({ hit })) };
  }
  const found = await Promise.all(
    scenario.layers.map((l) => blocks.search([l.label], FETCH_LIMIT)),
  );
  const taken = new Set<string>();
  const layers: Row[] = [];
  for (const [i, layer] of scenario.layers.entries()) {
    const hit = curate(
      (found[i] ?? []).filter((h) => h.registry === 'npm'),
      taken,
    )[0];
    if (!hit) return null;
    taken.add(stemOf(hit));
    layers.push({ hit, layer: layer.name });
  }
  const servers = curate((await blocks.search(scenario.serverLabels, FETCH_LIMIT)).filter(isMcp))
    .slice(0, ROWS - layers.length)
    .map((hit) => ({ hit }));
  return layers.length + servers.length < ROWS ? null : { scenario, rows: [...layers, ...servers] };
}

const reduced = () => matchMedia('(prefers-reduced-motion: reduce)').matches;

function Hit({ hit, layer }: { hit: BlockHit; layer?: string }) {
  const vulnerabilities = hit.known_vulnerabilities;
  return (
    <li className={styles.hit}>
      <div>
        <Stack direction="row" gap="line" align="baseline">
          <TierName name={hit.title ?? hit.name} tier={hit.tier} />
          <Text size="sm" tone="secondary">
            {registryLabel(hit.registry)}
          </Text>
          {layer && (
            <Text size="sm" tone="secondary">
              {layer}
            </Text>
          )}
        </Stack>
        <Text size="sm" tone="secondary">
          {hit.downloads_last_month !== null && (
            <>
              <span className={styles.icon}>
                <Icon name="download" />
              </span>
              <Num>{count(hit.downloads_last_month)}</Num> past 30 days ·{' '}
            </>
          )}
          {hit.download_trend !== null && (
            <>
              <Num
                tone={hit.download_trend > 0 ? 'up' : hit.download_trend < 0 ? 'down' : undefined}
              >
                {change(hit.download_trend)}
              </Num>{' '}
              past 90 days ·{' '}
            </>
          )}
          {hit.contributors !== null && (
            <>
              <Num>{count(hit.contributors)}</Num> contributors ·{' '}
            </>
          )}
          <Num>{count(vulnerabilities)}</Num>{' '}
          {vulnerabilities === 1 ? 'vulnerability' : 'vulnerabilities'}
        </Text>
      </div>
      <TierScore score={hit.rank_score} tier={hit.tier} />
    </li>
  );
}

function Scene({ shown, typed, ghost }: { shown: Shown; typed: number; ghost?: boolean }) {
  const { scenario, rows } = shown;
  const question = questionOf(scenario);
  const done = typed >= question.length;
  const labels =
    scenario.kind === 'stack'
      ? [...scenario.layers.map((l) => l.label), ...scenario.serverLabels]
      : scenario.labels;
  return (
    <Grid className={ghost ? styles.ghost : styles.scene} aria-hidden={ghost || undefined}>
      <Grid.Item mdSpan={5}>
        <Stack gap="line" className={styles.terminal}>
          <Text as="p" className={styles.line}>
            <Text as="span" tone="secondary">
              agent ›
            </Text>
            <span aria-label={question}>{question.slice(0, typed)}</span>
          </Text>
          {done && (
            <Text as="p" className={styles.reply}>
              <Text as="span" tone="secondary">
                blokkur ›
              </Text>
              <span>search_blocks(labels: [{labels.join(', ')}])</span>
            </Text>
          )}
          {done && (
            <Text as="p" className={styles.yours}>
              <Text as="span" tone="secondary">
                blokkur ›
              </Text>
              <span>Use these. Build the rest yourself: {scenario.yours}.</span>
            </Text>
          )}
        </Stack>
      </Grid.Item>
      <Grid.Item mdSpan={7}>
        <Stack as="ol" gap="line" className={styles.hits}>
          {done &&
            rows.map((row) => (
              <Hit key={`${row.hit.registry}:${row.hit.name}`} hit={row.hit} layer={row.layer} />
            ))}
        </Stack>
      </Grid.Item>
    </Grid>
  );
}

function Placeholder() {
  return (
    <Grid className={styles.ghost} aria-hidden>
      <Grid.Item mdSpan={5}>
        <Text as="p">&nbsp;</Text>
      </Grid.Item>
      <Grid.Item mdSpan={7}>
        <Stack as="ol" gap="line" className={styles.hits}>
          {Array.from({ length: ROWS }, (_, i) => (
            <li key={i} className={styles.hit}>
              <div>
                <Text as="p">&nbsp;</Text>
                <Text size="sm">&nbsp;</Text>
              </div>
            </li>
          ))}
        </Stack>
      </Grid.Item>
    </Grid>
  );
}

const questionOf = (s: AnyScenario) => `I want to build ${s.want}. What should I use?`;

export function AgentDemo({ blocks }: { blocks: BlocksRepository }) {
  const root = useRef<HTMLElement>(null);
  const [scenarios, setScenarios] = useState<Shown[]>([]);
  const [index, setIndex] = useState(0);

  useEffect(() => {
    const node = root.current;
    if (!node) return;
    const watcher = new IntersectionObserver(
      ([entry]) => {
        if (!entry?.isIntersecting) return;
        watcher.disconnect();
        const found: (Shown | null | undefined)[] = SCENARIOS.map(() => undefined);
        SCENARIOS.forEach(
          (s, i) =>
            void load(blocks, s)
              .catch(() => null)
              .then((shown) => {
                found[i] = shown;
                const ready = found.slice(0, found.findIndex((f) => f === undefined) >>> 0);
                setScenarios(ready.filter((f): f is Shown => !!f));
              }),
        );
      },
      { rootMargin: '600px' },
    );
    watcher.observe(node);
    return () => watcher.disconnect();
  }, [blocks]);

  useEffect(() => {
    if (scenarios.length < 2 || reduced()) return;
    const timer = setInterval(() => setIndex((i) => (i + 1) % scenarios.length), CYCLE_MS);
    return () => clearInterval(timer);
  }, [scenarios, index]);

  const current = scenarios[index];
  const question = current ? questionOf(current.scenario) : '';
  const [progress, setProgress] = useState({ question: '', typed: 0 });
  const typed = progress.question === question ? progress.typed : 0;

  useEffect(() => {
    if (!question) return;
    if (reduced()) return setProgress({ question, typed: question.length });
    let start = -1;
    let frame = 0;
    const tick = (now: number) => {
      if (start < 0) start = now;
      const typed = Math.min(
        question.length,
        Math.floor(((now - start) / TYPE_MS) * question.length),
      );
      setProgress({ question, typed });
      if (typed < question.length) frame = requestAnimationFrame(tick);
    };
    frame = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frame);
  }, [question]);
  return (
    <section ref={root} aria-label="An agent asks blokkur">
      <Panel className={framed.framed}>
        <Stack>
          <div className={styles.stage}>
            <Placeholder />
            {scenarios.map((s, i) =>
              i === index ? (
                <Scene key={`live-${index}`} shown={s} typed={typed} />
              ) : (
                <Scene key={s.scenario.want} shown={s} typed={Infinity} ghost />
              ),
            )}
          </div>
          <Stack direction="row" gap="line" role="group" aria-label="Example">
            {scenarios.map((s, i) => (
              <button
                key={s.scenario.want}
                type="button"
                className={styles.dot}
                aria-pressed={i === index}
                aria-label={s.scenario.want}
                onClick={() => setIndex(i)}
              />
            ))}
          </Stack>
        </Stack>
      </Panel>
    </section>
  );
}
