import { describe, expect, it } from 'vitest';
import { selectChoices } from '../src/lib/select';

const options = [
  { value: 'free', label: 'Free' },
  { value: 'paid', label: 'Paid' },
];
const values = (value: string | null) => selectChoices('Any pricing', options, value).map((o) => o.value);

describe('selectChoices', () => {
  it('offers any, then the options of the build', () => {
    expect(selectChoices('Any pricing', options, null)).toEqual([{ value: '', label: 'Any pricing' }, ...options]);
    expect(values('paid')).toEqual(['', 'free', 'paid']);
  });

  it('offers an unknown value while it is applied, and forgets it afterwards', () => {
    expect(values('foo')).toEqual(['', 'free', 'paid', 'foo']);
    expect(values('bar')).toEqual(['', 'free', 'paid', 'bar']);
    expect(values(null)).toEqual(['', 'free', 'paid']);
    expect(options).toHaveLength(2);
  });
});
