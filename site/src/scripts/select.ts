/** The filter `<select>` elements of both directories: read once, rebuilt on each render. */
import type { Option } from '../lib/facts';
import { selectChoices } from '../lib/select';

/** The options that the build rendered, before the script adds any. */
export function builtOptions(select: HTMLSelectElement): { any: string; options: Option[] } {
  return {
    any: select.options[0]?.text ?? '',
    options: [...select.options].slice(1).map((o) => ({ value: o.value, label: o.text })),
  };
}

export function fillSelect(select: HTMLSelectElement, any: string, options: Option[], value: string | null): void {
  select.replaceChildren(...selectChoices(any, options, value).map((o) => new Option(o.label, o.value)));
  select.value = value ?? '';
}
