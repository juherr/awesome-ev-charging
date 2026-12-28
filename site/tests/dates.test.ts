import { execFileSync } from 'node:child_process';
import { mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import { lastChanged } from '../src/lib/dates';

let root: string;
let repo: string;

function git(dir: string, args: string[], date = '2026-01-01T12:00:00Z'): void {
  const identity = ['-c', 'user.name=t', '-c', 'user.email=t@example.com', '-c', 'commit.gpgsign=false'];
  execFileSync('git', ['-C', dir, ...identity, ...args], {
    env: { ...process.env, GIT_AUTHOR_DATE: date, GIT_COMMITTER_DATE: date },
    stdio: 'ignore',
  });
}

function commit(file: string, text: string, date: string): void {
  writeFileSync(join(repo, file), text);
  git(repo, ['add', file]);
  git(repo, ['commit', '-m', file], date);
}

beforeEach(() => {
  root = mkdtempSync(join(tmpdir(), 'aec-dates-'));
  repo = join(root, 'repo');
  execFileSync('git', ['init', '-q', repo]);
  commit('a.json', '1', '2026-03-01T23:30:00-02:00');
  commit('b.json', '1', '2026-04-05T10:00:00Z');
});

afterEach(() => rmSync(root, { recursive: true, force: true }));

describe('lastChanged', () => {
  it('dates each file by its own last commit, in UTC', () => {
    expect(lastChanged(repo, 'a.json')).toBe('2026-03-02');
    expect(lastChanged(repo, 'b.json')).toBe('2026-04-05');
  });

  it('is unknown for a changed, untracked or absent file', () => {
    writeFileSync(join(repo, 'a.json'), '2');
    writeFileSync(join(repo, 'new.json'), '1');
    expect(lastChanged(repo, 'a.json')).toBeNull();
    expect(lastChanged(repo, 'new.json')).toBeNull();
    expect(lastChanged(repo, 'absent.json')).toBeNull();
  });

  it('is unknown in a shallow clone, whose dates would be wrong, and outside git', () => {
    const shallow = join(root, 'shallow');
    execFileSync('git', ['clone', '-q', '--depth', '1', pathToFileURL(repo).href, shallow]);
    expect(lastChanged(shallow, 'a.json')).toBeNull();
    expect(lastChanged(root, 'a.json')).toBeNull();
  });
});
