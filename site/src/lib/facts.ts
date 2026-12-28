/**
 * The curated facts of resources.csv (price, source model, deployment): their
 * labels, the commercial marker, and the filters that the projects directory
 * and the resources page share.
 *
 * A null is `unknown`, an option of its own: never "free", and never "no".
 */
import type { CuratedFacts, Deployment, Pricing, SourceModel } from './data';

/** The option value standing for a null. */
export const UNKNOWN = 'unknown';

export interface Option {
  value: string;
  label: string;
}

export const PRICING_LABELS: Record<Pricing, string> = { free: 'Free', freemium: 'Freemium', paid: 'Paid' };

export const SOURCE_LABELS: Record<SourceModel, string> = {
  open_source: 'Open source',
  source_available: 'Source available',
  closed_source: 'Closed source',
};

export const DEPLOYMENT_LABELS: Record<Deployment, string> = {
  hosted: 'Hosted service',
  self_hosted: 'Self-hosted',
  local: 'Runs locally',
};

/** The facts that can be filtered on. */
export type FilterFacts = Pick<CuratedFacts, 'pricing' | 'source_model' | 'deployment'>;

/** What is known of a project without curated facts. */
export const NO_FACTS: FilterFacts = Object.freeze({ pricing: null, source_model: null, deployment: null });

/** The chosen option of each filter, named after its URL parameter; null for any. */
export interface FactsState {
  pricing: string | null;
  source: string | null;
  deployment: string | null;
}

export type FactKey = keyof FactsState;

interface Fact {
  /** The label of the control, and what its first option says. */
  title: string;
  any: string;
  labels: Record<string, string>;
  values: (facts: FilterFacts) => readonly string[] | null;
}

export const FACTS: Record<FactKey, Fact> = {
  pricing: {
    title: 'Pricing',
    any: 'Any pricing',
    labels: PRICING_LABELS,
    values: (f) => f.pricing && [f.pricing],
  },
  source: {
    title: 'Source model',
    any: 'Any source model',
    labels: SOURCE_LABELS,
    values: (f) => f.source_model && [f.source_model],
  },
  deployment: {
    title: 'Deployment',
    any: 'Any deployment',
    labels: DEPLOYMENT_LABELS,
    values: (f) => f.deployment,
  },
};

export const FACT_KEYS = Object.keys(FACTS) as FactKey[];

/** Whether the 💲 marker applies: the rule of `resources.is_commercial` in Python. */
export function isCommercial(facts: Pick<CuratedFacts, 'pricing'> | undefined): boolean {
  return facts?.pricing === 'freemium' || facts?.pricing === 'paid';
}

export function matchesFacts(facts: FilterFacts, state: FactsState): boolean {
  return FACT_KEYS.every((key) => {
    const wanted = state[key];
    return wanted === null || (FACTS[key].values(facts) ?? [UNKNOWN]).includes(wanted);
  });
}

/** The values present in `items`, in vocabulary order, Unknown last. */
export function factOptions(key: FactKey, items: readonly FilterFacts[]): Option[] {
  const { labels, values } = FACTS[key];
  const present = new Set(items.flatMap((item) => values(item) ?? [UNKNOWN]));
  return [...Object.entries(labels), [UNKNOWN, 'Unknown']]
    .filter(([value]) => present.has(value))
    .map(([value, label]) => ({ value, label }));
}

/** The chip of an active filter: `Pricing: Unknown`. */
export function factLabel(key: FactKey, value: string): string {
  return `${FACTS[key].title}: ${value === UNKNOWN ? 'Unknown' : (FACTS[key].labels[value] ?? value)}`;
}

/** `proprietary` is a word of this catalogue; anything else is an SPDX identifier. */
export function licenseLabel(license: string): string {
  return license === 'proprietary' ? 'Proprietary' : license;
}
