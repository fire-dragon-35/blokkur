import { expect, it } from 'vitest';
import { pageHref, parseRoute } from './route';

it('has a landing page, two lists, and anything else is the landing page', () => {
  expect(parseRoute('')).toEqual({ page: 'home', number: 1 });
  expect(parseRoute('#/')).toEqual({ page: 'home', number: 1 });
  expect(parseRoute('#/packages')).toEqual({ page: 'packages', number: 1 });
  expect(parseRoute('#/mcp')).toEqual({ page: 'servers', number: 1 });
  expect(parseRoute('#/mcp/')).toEqual({ page: 'servers', number: 1 });
  expect(parseRoute('#/how')).toEqual({ page: 'how', number: 1 });
  expect(parseRoute('#/integrate')).toEqual({ page: 'home', number: 1 });
  expect(parseRoute('#/nothing')).toEqual({ page: 'home', number: 1 });
});

it('keeps the page number in the hash', () => {
  expect(parseRoute('#/packages?page=3')).toEqual({ page: 'packages', number: 3 });
  expect(parseRoute('#/mcp?page=2')).toEqual({ page: 'servers', number: 2 });
  expect(parseRoute('#/packages?page=zero')).toEqual({ page: 'packages', number: 1 });
  expect(pageHref({ page: 'servers', number: 1 }, 4)).toBe('#/mcp?page=4');
  expect(pageHref({ page: 'packages', number: 4 }, 1)).toBe('#/packages');
});

it('sends an old #/?page=3 link to the package list', () => {
  expect(parseRoute('#/?page=3')).toEqual({ page: 'packages', number: 3 });
});
