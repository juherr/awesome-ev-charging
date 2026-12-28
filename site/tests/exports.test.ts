import { existsSync } from 'node:fs';
import { resolve } from 'node:path';
import { describe, expect, it } from 'vitest';
import { getData } from '../src/lib/data';
import { CONTRACT_PATH, EXPORTS, MANIFEST_PATH, SCHEMA_DIR, rawUrl } from '../src/lib/exports';

describe('EXPORTS', () => {
  it('presents every payload of the manifest, under its file name', () => {
    const { payloads } = getData().manifest;
    expect(EXPORTS.map((e) => e.key).sort()).toEqual(Object.keys(payloads).sort());
    for (const e of EXPORTS) expect(e.path).toBe(`data/${payloads[e.key]?.file}`);
  });

  it('links files that exist in the repository', () => {
    const paths = [MANIFEST_PATH, SCHEMA_DIR, CONTRACT_PATH, ...EXPORTS.flatMap((e) => [e.path, e.schema])];
    expect(paths.filter((path) => !existsSync(resolve('..', path)))).toEqual([]);
    expect(rawUrl('data/csms.json')).toBe(
      'https://raw.githubusercontent.com/juherr/awesome-ev-charging/main/data/csms.json',
    );
  });
});
