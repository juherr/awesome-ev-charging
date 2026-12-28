/** The options of a filter control, as a pure function shared by both directories. */
import type { Option } from './facts';

/**
 * What a `<select>` offers for a state: "any", the options of the build, and the
 * applied value when it is neither. That last one comes from the URL; offering it
 * shows what is applied, and rebuilding the list each time forgets it afterwards.
 */
export function selectChoices(any: string, options: readonly Option[], value: string | null): Option[] {
  const choices = [{ value: '', label: any }, ...options];
  if (value && !options.some((o) => o.value === value)) choices.push({ value, label: value });
  return choices;
}
