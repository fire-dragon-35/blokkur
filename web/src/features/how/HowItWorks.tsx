import { Heading, Page, Section, Stack, Text } from '../../ui';
import { Fragment, type ReactNode as Node } from 'react';
import styles from './HowItWorks.module.css';
import { TierLegend } from '../../components/TierLegend';
import { call, fn, Formula, frac, n, o, pow, Symbol, v } from './Formula';

const mean = fn('mean');
const L = (k: string, x: string) => call(fn('log'), v(x), pow(n('10'), n(k)));
const F = (k: string, x: string) => call(fn('age'), v(x), n(k));
const tenth = (x: Node) => frac(x, n('10'));

const half = frac(n('1'), n('2'));
const bonus = (x: Node) => call(fn('max'), half, x);

const HELPERS: Node[] = [
  <>
    {call(fn('log'), v('x'), v('c'))}
    {o('=')}
    {call(
      fn('min'),
      n('1'),
      frac(
        call(
          fn('log'),
          <>
            {n('1')}
            {o('+')}
            {v('x')}
          </>,
        ),
        call(fn('log'), v('c')),
      ),
    )}
  </>,
  <>
    {call(fn('age'), v('t'), v('T'))}
    {o('=')}
    {call(
      fn('max'),
      n('0'),
      <>
        {n('1')}
        {o('−')}
        {frac(v('t'), v('T'))}
      </>,
    )}
  </>,
  <>
    {call(fn('clamp'), v('x'))}
    {o('=')}
    {call(fn('min'), n('1'), call(fn('max'), n('0'), v('x')))}
  </>,
];

const COMPONENTS: { name: string; formula: Node; where: [Node, string][]; rules: string }[] = [
  {
    name: 'adoption, packages',
    formula: (
      <>
        {fn('adoption', 'package')}
        {o('=')}
        {call(
          mean,
          L('7', 'd'),
          L('5', 'q'),
          L('6', 'r'),
          L('5', 's'),
          call(
            fn('clamp'),
            <>
              {frac(n('1'), n('2'))}
              {o('+')}
              {v('Δ')}
            </>,
          ),
        )}
      </>
    ),
    where: [
      [v('d'), 'downloads past 30 days'],
      [v('q'), 'dependent packages'],
      [v('r'), 'dependent repos'],
      [v('s'), 'stars'],
      [v('Δ'), 'download trend'],
    ],
    rules: '',
  },
  {
    name: 'adoption, servers',
    formula: (
      <>
        {fn('adoption', 'server')}
        {o('=')}
        {call(
          mean,
          L('6', 'd'),
          L('4', 's'),
          call(
            fn('clamp'),
            <>
              {frac(n('1'), n('2'))}
              {o('+')}
              {v('Δ')}
            </>,
          ),
        )}
      </>
    ),
    where: [
      [v('d'), 'downloads past 30 days'],
      [v('s'), 'stars'],
      [v('Δ'), 'download trend'],
    ],
    rules: 'Servers have no dependents.',
  },
  {
    name: 'maintenance',
    formula: (
      <>
        {fn('maintenance')}
        {o('=')}
        {call(mean, F('365', 'a'), F('730', 'b'), L('3', 'c'), L('2', 'k'), tenth(v('σ', 'm')))}
      </>
    ),
    where: [
      [v('a'), 'days since push'],
      [v('b'), 'days since release'],
      [v('c'), 'commits last year'],
      [v('k'), 'contributors'],
      [v('σ', 'm'), 'Scorecard Maintained'],
    ],
    rules: '0 if archived.',
  },
  {
    name: 'security',
    formula: (
      <>
        {fn('security')}
        {o('=')}
        {call(
          mean,
          tenth(v('σ')),
          call(
            fn('clamp'),
            <>
              {n('1')}
              {o('−')}
              {v('v', 'c')}
              {o('−')}
              {n('0.6')}
              {v('v', 'h')}
              {o('−')}
              {n('0.3')}
              {v('v', 'm')}
              {o('−')}
              {n('0.1')}
              {v('v', 'l')}
            </>,
          ),
        )}
      </>
    ),
    where: [
      [v('σ'), 'Scorecard'],
      [
        <>
          {v('v', 'c')}
          {o(',')}
          {v('v', 'h')}
          {o(',')}
          {v('v', 'm')}
          {o(',')}
          {v('v', 'l')}
        </>,
        'critical, high, moderate and low vulnerabilities',
      ],
    ],
    rules: '',
  },
  {
    name: 'quality',
    formula: (
      <>
        {fn('quality')}
        {o('=')}
        {call(mean, bonus(v('λ')), bonus(v('γ')), tenth(v('σ', 't')))}
      </>
    ),
    where: [
      [v('λ'), 'CI pass rate'],
      [v('γ'), 'coverage'],
      [v('σ', 't'), 'Scorecard CI-Tests'],
    ],
    rules: '',
  },
];

const part = (weight: string, name: string): Node => (
  <>
    {n(weight)}
    {o('·')}
    {fn(name)}
  </>
);

const SCORE: Node = (
  <>
    {fn('score')}
    {o('=')}
    {n('100')}
    {o('·')}
    {call(
      fn('percentile'),
      <>
        {v('p')}
        {o('·')}
        <mrow>
          <mo>(</mo>
          {part('0.35', 'adoption')}
          {o('+')}
          {part('0.25', 'maintenance')}
          {o('+')}
          {part('0.25', 'security')}
          {o('+')}
          {part('0.15', 'quality')}
          <mo>)</mo>
        </mrow>
      </>,
    )}
  </>
);

export function HowItWorks() {
  return (
    <Page>
      <Page.Header>
        <Heading level={1}>How it works</Heading>
        <Text tone="secondary">
          blokkur collects public signals for every package and MCP server and turns them into one
          score.
        </Text>
      </Page.Header>
      <Page.Content>
        <>
          <Section title="Score">
            <Formula label="score">{SCORE}</Formula>
            <Text tone="secondary">
              p = 0.3 if deprecated or the server&apos;s package points at another repo, else 1.
              percentile(x) is the share of rows in the same list (npm, PyPI or MCP) with a lower x.
              No adoption data means no score.
            </Text>
          </Section>
          <Section title="Tiers">
            <TierLegend vertical />
          </Section>
          <Section title="Helper functions">
            {HELPERS.map((helper, i) => (
              <Formula key={i} label="helper">
                {helper}
              </Formula>
            ))}
            <Text tone="secondary">
              c is the cap where log reaches 1; logs are base 10. T is the age in days where age
              reaches 0. Unknown inputs count as 1/2 in the mean.
            </Text>
          </Section>
          <Section title="Components">
            <Stack gap="item">
              {COMPONENTS.map(({ name, formula, where, rules }) => (
                <Stack key={name} gap="line">
                  <Formula label={name}>{formula}</Formula>
                  <dl className={styles.where}>
                    {where.map(([symbol, meaning], i) => (
                      <Fragment key={i}>
                        <dt>
                          <Symbol>{symbol}</Symbol>
                        </dt>
                        <dd>{meaning}</dd>
                      </Fragment>
                    ))}
                  </dl>
                  {rules && <Text tone="secondary">{rules}</Text>}
                </Stack>
              ))}
            </Stack>
          </Section>
        </>
      </Page.Content>
    </Page>
  );
}
