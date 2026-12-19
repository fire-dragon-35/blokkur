import type { ReactNode } from 'react';
import styles from './Formula.module.css';

type Node = ReactNode;

export const v = (name: string, sub?: string): Node =>
  sub ? (
    <msub>
      <mi>{name}</mi>
      <mn>{sub}</mn>
    </msub>
  ) : (
    <mi>{name}</mi>
  );
export const n = (value: string): Node => <mn>{value}</mn>;
export const o = (op: string): Node => <mo>{op}</mo>;
export const pow = (base: Node, exp: Node): Node => (
  <msup>
    {base}
    {exp}
  </msup>
);
export const frac = (top: Node, bottom: Node): Node => (
  <mfrac>
    <mrow>{top}</mrow>
    <mrow>{bottom}</mrow>
  </mfrac>
);
export const call = (name: Node, ...args: Node[]): Node => (
  <mrow>
    {name}
    <mo>(</mo>
    {args.map((arg, i) => (
      <mrow key={i}>
        {i > 0 && <mo separator="true">,</mo>}
        {arg}
      </mrow>
    ))}
    <mo>)</mo>
  </mrow>
);
export const fn = (name: string, sub?: string): Node =>
  sub ? (
    <msub>
      <mi mathvariant="normal">{name}</mi>
      <mn>{sub}</mn>
    </msub>
  ) : (
    <mi mathvariant="normal">{name}</mi>
  );

export function Formula({ label, children }: { label: string; children: Node }) {
  return (
    <div className={styles.block}>
      <math aria-label={label} className={styles.math}>
        <mrow>{children}</mrow>
      </math>
    </div>
  );
}

export function Symbol({ children }: { children: Node }) {
  return <math className={styles.symbol}>{children}</math>;
}
