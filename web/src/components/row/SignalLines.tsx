import { issuesOf, severitiesOf, type Signals } from '../../data/blocks-contract';
import { ago, count, decimal, percent, score } from '../../lib/format';
import type { IconName } from '../Icon';
import { TierScore } from '../TierName';
import { isStale } from './internal/is-stale';
import { Line, Num } from './Line';
import { RowColumn } from './RowColumn';

const HOSTS: Record<string, string> = { github: 'GitHub', gitlab: 'GitLab' };

export class SignalLines {
  constructor(private readonly row: Signals) {}

  score(): (Line | null)[] {
    return [
      Line.bare('score', <TierScore score={this.row.rank_score} tier={this.row.tier} />),
      this.used(),
    ];
  }

  private used(): Line | null {
    const r = this.row;
    const parts = [
      ['adoption', r.adoption_score],
      ['maintenance', r.maintenance_score],
      ['quality', r.quality_score],
      ['security', r.security_score],
    ] as const;
    const known = parts.filter(([, value]) => value !== null).map(([name]) => name);
    if (known.length === parts.length) return null;
    return Line.missing(
      'used',
      'score',
      known.length ? `from ${known.join(', ')} only` : 'no part has data',
    );
  }

  adoption(downloads: Line | null): (Line | null)[] {
    const r = this.row;
    return [
      SignalLines.part(r.adoption_score),
      downloads,
      Line.change('trend', r.download_trend, 'downloads past 90 days'),
      Line.counted('package', count(r.dependents), 'dependent packages'),
      Line.counted('repo', count(r.dependent_repos), 'dependent repos'),
      Line.counted('star', count(r.stars), 'stars'),
    ];
  }

  maintenance(): (Line | null)[] {
    const r = this.row;
    return [
      SignalLines.part(r.maintenance_score),
      this.push(),
      this.release(),
      Line.counted('commit', count(r.commits_last_year), 'commits per year'),
      Line.counted('people', count(r.contributors), 'contributors'),
      this.scorecard('wrench', r.scorecard_maintained, 'Scorecard activity (90 days)'),
      Line.stat('fork', count(r.forks), 'forks'),
      Line.stat('issue', count(r.open_issues), 'open issues'),
    ];
  }

  quality(): (Line | null)[] {
    const r = this.row;
    return [
      SignalLines.part(r.quality_score),
      this.ci(),
      Line.stat('coverage', percent(r.coverage), 'coverage'),
      SignalLines.outOf('check', r.scorecard_ci_tests, 10, 'Scorecard CI tests'),
    ];
  }

  security(): (Line | null)[] {
    const r = this.row;
    return [
      SignalLines.part(r.security_score),
      this.vulnerabilities(),
      r.deprecated
        ? Line.problem(
            'deprecated',
            'alert',
            r.deprecated_reason ? `deprecated: ${r.deprecated_reason}` : 'deprecated',
          )
        : null,
      this.scorecard('badge', r.scorecard, 'Scorecard overall', 2),
    ];
  }

  details(): (Line | null)[] {
    const r = this.row;
    return [
      Line.list('labels', 'tag', r.labels),
      Line.list('works-with', 'plug', r.integrates_with),
      r.license ? Line.text('license', 'licence', `${r.license} license`) : null,
      ...issuesOf(r.errors).map(([source, reason]) =>
        Line.problem(`missing-${source}`, 'alert', `no data from ${source}: ${reason}`),
      ),
      r.topics.length ? Line.bare('topics', r.topics.map((t) => `#${t}`).join(' ')) : null,
    ];
  }

  private vulnerabilities(): Line | null {
    const n = this.row.known_vulnerabilities;
    if (n === null) return Line.missing('vulnerabilities', 'shield', 'no vulnerability data');
    const content = (
      <>
        <Num>{count(n)}</Num> {n === 1 ? 'vulnerability' : 'vulnerabilities'}
        {severitiesOf(this.row.vulnerabilities_by_severity).map(([level, k], i) => (
          <span key={level}>
            {i ? ', ' : ': '}
            <Num>{k}</Num> {level}
          </span>
        ))}
      </>
    );
    return n
      ? Line.problem('vulnerabilities', 'alert', content)
      : Line.text('vulnerabilities', 'shield', content);
  }

  private push(): Line | null {
    const r = this.row;
    if (!r.last_push) return Line.missing('push', 'clock', 'no push date, counted as neutral');
    const flag = r.archived ? ', archived' : isStale(r.last_push) ? ', stale' : '';
    const content = (
      <>
        pushed to {HOSTS[r.repo_host ?? ''] ?? 'the repo'} <Num>{ago(r.last_push)}</Num> ago{flag}
      </>
    );
    return flag ? Line.problem('push', 'clock', content) : Line.text('push', 'clock', content);
  }

  private release(): Line | null {
    const r = this.row;
    if (!r.published) return null;
    const version = r.version ? `v${r.version.replace(/^v/, '')}` : 'latest version';
    return Line.text(
      'release',
      'upload',
      <>
        {version} released <Num>{ago(r.published)}</Num> ago
      </>,
    );
  }

  private ci(): Line | null {
    const r = this.row;
    if (r.has_ci === false) return Line.problem('ci', 'beaker', 'no CI');
    if (r.ci_passing_ratio !== null)
      return Line.stat('beaker', percent(r.ci_passing_ratio), 'CI passing');
    return Line.missing(
      'ci',
      'beaker',
      r.has_ci ? 'has CI, no pass rate, counted as neutral' : 'no CI data, counted as neutral',
    );
  }

  private scorecard(icon: IconName, n: number | null, what: string, digits = 0): Line | null {
    if (n !== null) return SignalLines.outOf(icon, n, 10, what, digits);
    return Line.missing(what, icon, `no ${what} data, counted as neutral`);
  }

  private static part(value: number | null): Line | null {
    return value === null ? Line.missing('part', 'score', 'no repo data') : Line.part(score(value));
  }

  private static outOf(
    icon: IconName,
    n: number | null,
    max: number,
    what: string,
    digits = 0,
  ): Line | null {
    return n === null ? null : Line.stat(icon, digits ? decimal(n) : String(n), `/${max} ${what}`);
  }
}

export function signalColumns<T extends Signals>(
  downloads: (row: T) => Line | null,
): RowColumn<T>[] {
  return [
    new RowColumn<T>('score', 'Score', (r) => new SignalLines(r).score()),
    new RowColumn<T>('adoption', 'Adoption', (r) => new SignalLines(r).adoption(downloads(r))),
    new RowColumn<T>('maintenance', 'Maintenance', (r) => new SignalLines(r).maintenance()),
    new RowColumn<T>('quality', 'Quality', (r) => new SignalLines(r).quality()),
    new RowColumn<T>('security', 'Security', (r) => new SignalLines(r).security()),
  ];
}
