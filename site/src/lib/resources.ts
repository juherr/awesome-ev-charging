/**
 * The resources page: what it lists, and its filters and URL parameters as pure
 * functions, applied again in the browser by src/scripts/resources.ts.
 */
import type { Resource, ResourceKind } from './data';
import { FACT_KEYS, matchesFacts, type FactsState, type FilterFacts } from './facts';

/** The sections of the page: the order of the README, then the hubs, which are no developer tool. */
export const KINDS: readonly { kind: ResourceKind; id: string; title: string }[] = [
  { kind: 'tool', id: 'hosted-test-tools', title: 'Hosted test tools' },
  { kind: 'certification', id: 'official-programmes', title: 'Official programmes' },
  { kind: 'dataset', id: 'open-datasets', title: 'Datasets' },
  { kind: 'api', id: 'data-apis', title: 'Data APIs' },
  { kind: 'roaming_hub', id: 'roaming-hubs', title: 'Roaming hubs' },
];

export type FilterResource = Pick<Resource, 'id' | 'kind'> & FilterFacts;

export interface ResourceState extends FactsState {
  kind: string | null;
}

export const RESOURCE_KEYS = ['kind', ...FACT_KEYS] as const;

/** What the page lists, by name so that no order is a ranking. Like the README, it leaves out discontinued ones. */
export function listedResources(resources: readonly Resource[]): Resource[] {
  return resources
    .filter((r) => r.status === 'active')
    .sort((a, b) => a.name.toLowerCase().localeCompare(b.name.toLowerCase(), 'en') || a.id.localeCompare(b.id, 'en'));
}

export function parseResourceState(query: string): ResourceState {
  const params = new URLSearchParams(query);
  const text = (key: string) => params.get(key)?.trim() || null;
  return { kind: text('kind'), pricing: text('pricing'), source: text('source'), deployment: text('deployment') };
}

export function serialiseResourceState(state: ResourceState): string {
  const params = new URLSearchParams();
  for (const key of RESOURCE_KEYS) {
    const value = state[key];
    if (value) params.set(key, value);
  }
  return params.toString();
}

export function matchesResource(r: FilterResource, state: ResourceState): boolean {
  return (state.kind === null || r.kind === state.kind) && matchesFacts(r, state);
}
