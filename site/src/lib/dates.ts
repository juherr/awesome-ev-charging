/**
 * When each payload last changed, read from git at build time: the export itself
 * carries no date, which keeps it deterministic (docs/public-data.md).
 */
import { execFileSync } from 'node:child_process';
import { getData, type Manifest, type PayloadKey } from './data';

function git(dir: string, ...args: string[]): string {
  return execFileSync('git', ['-C', dir, ...args], { encoding: 'utf-8', stdio: ['ignore', 'pipe', 'ignore'] }).trim();
}

/**
 * The day (`YYYY-MM-DD`, UTC) of the last commit that changed `file` in `dir`, or
 * null when git cannot tell: no repository, a file with uncommitted changes, or a
 * shallow clone, where the oldest commit seems to have created every file.
 */
export function lastChanged(dir: string, file: string): string | null {
  try {
    if (git(dir, 'rev-parse', '--is-shallow-repository') !== 'false') return null;
    if (git(dir, 'status', '--porcelain', '--', file)) return null;
    const date = git(dir, 'log', '-1', '--format=%cI', '--', file);
    return date ? new Date(date).toISOString().slice(0, 10) : null;
  } catch {
    return null;
  }
}

export function payloadDates(dir: string, manifest: Manifest): Record<PayloadKey, string | null> {
  const day = (key: PayloadKey) => {
    const entry = manifest.payloads[key];
    return entry ? lastChanged(dir, entry.file) : null;
  };
  return { projects: day('projects'), csms: day('csms'), resources: day('resources'), project_facts: day('project_facts') };
}

let cached: Record<PayloadKey, string | null> | undefined;

/** The dates of the build's data, asked of git once. */
export function getPayloadDates(): Record<PayloadKey, string | null> {
  const { dataDir, manifest } = getData();
  cached ??= payloadDates(dataDir, manifest);
  return cached;
}
