/**
 * Client side of the resources page. The page is fully rendered at build time;
 * this script only hides the cards and sections that src/lib/resources.ts filters
 * out, and keeps the URL in step with `history.replaceState`.
 */
import {
  RESOURCE_KEYS,
  matchesResource,
  parseResourceState,
  serialiseResourceState,
  type FilterResource,
  type ResourceState,
} from '../lib/resources';
import { builtOptions, fillSelect } from './select';

function byId<T extends HTMLElement>(id: string): T {
  const element = document.getElementById(id);
  if (!element) throw new Error(`resources page: #${id} is missing`);
  return element as T;
}

export function initResources(): void {
  const resources = JSON.parse(byId('resources-data').textContent ?? '[]') as FilterResource[];
  const form = byId<HTMLFormElement>('filters');
  const selects = RESOURCE_KEYS.map((key) => {
    const select = byId<HTMLSelectElement>(`f-${key}`);
    return { key, select, ...builtOptions(select) };
  });
  const sections = [...document.querySelectorAll<HTMLElement>('section[data-kind]')];
  const count = byId('results-count');
  const empty = byId('results-empty');

  function render(state: ResourceState): void {
    for (const { key, select, any, options } of selects) fillSelect(select, any, options, state[key]);
    const shown = new Set(resources.filter((r) => matchesResource(r, state)).map((r) => r.id));
    for (const section of sections) {
      const cards = [...section.querySelectorAll<HTMLElement>('li[data-id]')];
      for (const card of cards) card.hidden = !shown.has(card.dataset.id as string);
      section.hidden = cards.every((card) => card.hidden);
    }
    count.textContent = `${shown.size} of ${resources.length} resources`;
    empty.hidden = shown.size > 0;

    const query = serialiseResourceState(state);
    const { pathname, search, hash } = window.location;
    const target = `${pathname}${query ? `?${query}` : ''}${hash}`;
    if (target !== `${pathname}${search}${hash}`) history.replaceState(history.state, '', target);
  }

  form.addEventListener('submit', (event) => event.preventDefault());
  form.addEventListener('change', () =>
    render(
      Object.fromEntries(selects.map(({ key, select }) => [key, select.value || null])) as unknown as ResourceState,
    ),
  );
  byId('filters-reset').addEventListener('click', () => render(parseResourceState('')));

  // Back to an older entry of this page, as in src/scripts/projects.ts.
  window.addEventListener('popstate', () => render(parseResourceState(window.location.search)));

  form.hidden = false;
  render(parseResourceState(window.location.search));
}
