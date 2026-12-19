import { Badge } from '../../ui';
import type { ReactNode } from 'react';
import { change, DASH } from '../../lib/format';
import type { IconName } from '../Icon';
import styles from './Row.module.css';

export class Line {
  private constructor(
    readonly key: string,
    readonly content: ReactNode,
    readonly icon?: IconName,
    readonly problem = false,
    readonly headline = false,
  ) {}

  static text(key: string, icon: IconName, content: ReactNode): Line {
    return new Line(key, content, icon);
  }

  static bare(key: string, content: ReactNode): Line {
    return new Line(key, content);
  }

  static problem(key: string, icon: IconName, content: ReactNode): Line {
    return new Line(key, content, icon, true);
  }

  static part(value: string): Line | null {
    if (value === DASH) return null;
    return new Line(
      'part',
      <span>
        <Num>{value}</Num>/100
      </span>,
      'score',
      false,
      true,
    );
  }

  static counted(icon: IconName, value: string, unit: string): Line {
    return (
      Line.stat(icon, value, unit) ??
      Line.missing(unit, icon, `no ${unit.replace(/^\//, '')} data, counted as neutral`)
    );
  }

  static missing(key: string, icon: IconName, text: string): Line {
    return new Line(key, <span className={styles.missing}>{text}</span>, icon);
  }

  static stat(icon: IconName, value: string, unit: string, problem = false): Line | null {
    if (value === DASH) return null;
    return new Line(
      unit,
      <span>
        <Num>{value}</Num>
        {unit.startsWith('/') ? unit : ` ${unit}`}
      </span>,
      icon,
      problem,
    );
  }

  static change(icon: IconName, ratio: number | null, unit: string): Line | null {
    if (ratio === null) return null;
    return new Line(
      unit,
      <span>
        <Num tone={ratio > 0 ? 'up' : ratio < 0 ? 'down' : undefined}>{change(ratio)}</Num> {unit}
      </span>,
      icon,
    );
  }

  static list(key: string, icon: IconName, items: string[]): Line | null {
    if (items.length === 0) return null;
    return new Line(
      key,
      <span className={styles.pills}>
        {items.map((item) => (
          <Badge key={item}>{item}</Badge>
        ))}
      </span>,
      icon,
    );
  }
}

export function Num({ children, tone }: { children: ReactNode; tone?: 'up' | 'down' }) {
  return <span className={[styles.num, tone ? styles[tone] : ''].join(' ')}>{children}</span>;
}
