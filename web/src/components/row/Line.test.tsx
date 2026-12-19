import { render, screen } from '@testing-library/react';
import { expect, test } from 'vitest';
import { DASH } from '../../lib/format';
import { Line } from './Line';
import { RowCell } from './RowCell';

test('a stat is a bold value then its unit, and a missing value is no line', () => {
  expect(Line.stat('star', DASH, 'stars')).toBeNull();
  expect(Line.list('labels', 'tag', [])).toBeNull();
  render(
    <RowCell
      width="narrow"
      lines={[
        Line.stat('star', '14.20k', 'stars'),
        Line.stat('gauge', '8', '/10 maintained'),
        null,
      ]}
    />,
  );
  expect(screen.getByText('14.20k').parentElement).toHaveTextContent('14.20k stars');
  expect(screen.getByText('8').parentElement).toHaveTextContent('8/10 maintained');
  expect(screen.getAllByRole('listitem')).toHaveLength(2);
});

test('a line without an icon starts at the column edge, and a problem is marked', () => {
  render(
    <RowCell
      width="narrow"
      lines={[Line.bare('topics', '#http'), Line.problem('ci', 'beaker', 'no CI')]}
    />,
  );
  expect(screen.getByText('#http').closest('li')).toHaveClass(/bare/);
  expect(screen.getByText('no CI').closest('li')).toHaveClass(/problem/);
});
