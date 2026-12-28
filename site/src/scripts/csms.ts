/**
 * Client side of the CSMS directory. The table is fully rendered at build
 * time; this script reads the URL, applies src/lib/csms.ts to each row's data
 * attributes, toggles their `hidden` attribute and writes the state back with
 * `history.replaceState`, and re-reads it on `popstate`. The product details
 * below the table stay listed.
 */
import { DEFAULT_CSMS_STATE, matchesCsms, parseCsmsState, serialiseCsmsState, type CsmsFilterRow, type CsmsFilterState } from '../lib/csms';
import { builtOptions, fillSelect } from './select';

function byId<T extends HTMLElement>(id: string): T {
  const element = document.getElementById(id);
  if (!element) throw new Error(`CSMS directory: #${id} is missing`);
  return element as T;
}

export function initCsmsDirectory(): void {
  const form = byId<HTMLFormElement>('csms-filters');
  const q = byId<HTMLInputElement>('c-q');
  const certified = byId<HTMLInputElement>('c-certified');
  const source = byId<HTMLInputElement>('c-source');
  const ocpi = byId<HTMLInputElement>('c-ocpi');
  const ocpp = byId<HTMLSelectElement>('c-ocpp');
  const deployment = byId<HTMLSelectElement>('c-deployment');
  const ocppOpts = builtOptions(ocpp);
  const deploymentOpts = builtOptions(deployment);
  const count = byId<HTMLElement>('csms-count');
  const empty = byId<HTMLElement>('csms-empty');
  const rows = [...document.querySelectorAll<HTMLTableRowElement>('#csms-table tbody tr')].map((tr) => ({
    tr,
    data: {
      text: tr.dataset.text ?? '',
      certified: tr.dataset.certified === '1',
      source: tr.dataset.source === '1',
      ocpi: tr.dataset.ocpi === '1',
      ocpp: (tr.dataset.ocpp ?? '').split(' '),
      deployment: (tr.dataset.deployment ?? '').split(' '),
    } satisfies CsmsFilterRow,
  }));
  const total = rows.length;

  function render(state: CsmsFilterState): void {
    fillSelect(ocpp, ocppOpts.any, ocppOpts.options, state.ocpp);
    fillSelect(deployment, deploymentOpts.any, deploymentOpts.options, state.deployment);
    let shown = 0;
    for (const { tr, data } of rows) {
      const match = matchesCsms(data, state);
      tr.hidden = !match;
      if (match) shown++;
    }
    count.textContent = `${shown} of ${total} products`;
    empty.hidden = shown > 0;
  }

  function readForm(): CsmsFilterState {
    return {
      q: q.value,
      certified: certified.checked,
      source: source.checked,
      ocpi: ocpi.checked,
      ocpp: ocpp.value || null,
      deployment: deployment.value || null,
    };
  }

  function apply(state: CsmsFilterState): void {
    render(state);
    const query = serialiseCsmsState(state);
    history.replaceState(history.state, '', `${location.pathname}${query ? `?${query}` : ''}${location.hash}`);
  }

  /** Set the controls from `state`; `render` sets the two lists. */
  function fill(state: CsmsFilterState): void {
    q.value = state.q;
    certified.checked = state.certified;
    source.checked = state.source;
    ocpi.checked = state.ocpi;
  }

  /** Show what the URL says, without touching history. */
  function restore(): void {
    const state = parseCsmsState(location.search);
    fill(state);
    render(state);
  }

  // A product's details link is a page anchor, so it adds a history entry
  // that keeps the query of its time; the filters rewrite the current entry
  // only. Back then returns to an older query: show what that URL says.
  window.addEventListener('popstate', restore);
  form.addEventListener('input', () => apply(readForm()));
  form.addEventListener('change', () => apply(readForm()));
  form.addEventListener('submit', (event) => event.preventDefault());
  byId<HTMLButtonElement>('csms-reset').addEventListener('click', () => {
    fill(DEFAULT_CSMS_STATE);
    apply(DEFAULT_CSMS_STATE);
  });

  form.hidden = false;
  restore();
}
