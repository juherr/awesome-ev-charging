import { describe, expect, it } from 'vitest';
import type { Resource } from '../src/lib/data';
import { factOptions, isCommercial, licenseLabel } from '../src/lib/facts';
import { listedResources, matchesResource, parseResourceState, serialiseResourceState } from '../src/lib/resources';

function resource(id: string, over: Partial<Resource> = {}): Resource {
  return {
    id,
    name: id,
    kind: 'tool',
    status: 'active',
    url: `https://${id}.example`,
    repo: null,
    description: 'A resource',
    links: [],
    categories: [{ main: 'OCPP', sub: 'Simulator' }],
    docs_url: null,
    source_model: null,
    code_license: null,
    data_license: null,
    pricing: null,
    pricing_url: null,
    deployment: null,
    sources: ['https://evidence.example'],
    checked_at: '2026-12-28',
    ...over,
  };
}

const lab = resource('lab', { name: 'Zeta Lab', pricing: 'freemium', deployment: ['hosted'] });
const dataset = resource('dataset', { name: 'alpha data', kind: 'dataset', pricing: 'free' });
const programme = resource('programme', { name: 'Programme', kind: 'certification' });
const gone = resource('gone', { status: 'discontinued' });
const all = [lab, dataset, programme, gone];

describe('isCommercial', () => {
  it('marks a paid or freemium offer, and nothing that is free or unknown', () => {
    expect((['paid', 'freemium', 'free', null] as const).map((pricing) => isCommercial({ pricing }))).toEqual([
      true,
      true,
      false,
      false,
    ]);
    expect(isCommercial(undefined)).toBe(false);
  });
});

describe('factOptions', () => {
  it('offers the values present, in vocabulary order, Unknown last', () => {
    expect(factOptions('pricing', all).map((o) => o.label)).toEqual(['Free', 'Freemium', 'Unknown']);
    expect(factOptions('deployment', [lab]).map((o) => o.value)).toEqual(['hosted']);
  });
});

describe('licenseLabel', () => {
  it('spells an SPDX identifier as is', () => {
    expect(licenseLabel('CC0-1.0')).toBe('CC0-1.0');
    expect(licenseLabel('proprietary')).toBe('Proprietary');
  });
});

describe('listedResources', () => {
  it('sorts by name and leaves out discontinued resources', () => {
    expect(listedResources(all).map((r) => r.id)).toEqual(['dataset', 'programme', 'lab']);
  });
});

describe('resource filters', () => {
  const ids = (query: string) => all.filter((r) => matchesResource(r, parseResourceState(query))).map((r) => r.id);

  it('shows everything by default', () => {
    expect(ids('')).toEqual(['lab', 'dataset', 'programme', 'gone']);
  });

  it('combines the kind with the facts, and keeps unknown apart from free', () => {
    expect(ids('?pricing=free')).toEqual(['dataset']);
    expect(ids('?pricing=unknown&kind=certification')).toEqual(['programme']);
    expect(ids('?deployment=hosted&kind=dataset')).toEqual([]);
  });

  it('round-trips through the URL', () => {
    const query = 'kind=tool&pricing=freemium&source=unknown&deployment=hosted';
    expect(serialiseResourceState(parseResourceState(`?${query}`))).toBe(query);
    expect(serialiseResourceState(parseResourceState('?pricing=%20'))).toBe('');
  });
});
