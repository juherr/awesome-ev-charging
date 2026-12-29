/** The public JSON files, as the site presents them. The contract is docs/public-data.md. */
import type { PayloadKey } from './data';
import { REPO_URL } from './site';

export interface PublicExport {
  key: PayloadKey;
  /** Short name, in the footer. */
  short: string;
  title: string;
  /** Paths from the root of the repository. */
  path: string;
  schema: string;
  content: string;
}

export const EXPORTS: readonly PublicExport[] = [
  {
    key: 'projects',
    short: 'projects',
    title: 'Projects',
    path: 'data/projects.json',
    schema: 'data/schema/projects.schema.json',
    content: 'Every repository of the listing, in its three curation states.',
  },
  {
    key: 'csms',
    short: 'csms',
    title: 'CSMS',
    path: 'data/csms.json',
    schema: 'data/schema/csms.schema.json',
    content: 'The CSMS products, with their OCA certificates and documented features.',
  },
  {
    key: 'resources',
    short: 'resources',
    title: 'Resources',
    path: 'data/resources.json',
    schema: 'data/schema/resources.schema.json',
    content: 'Hosted test tools, official programmes, datasets, data APIs and roaming hubs.',
  },
  {
    key: 'project_facts',
    short: 'facts',
    title: 'Project facts',
    path: 'data/project-facts.json',
    schema: 'data/schema/project-facts.schema.json',
    content: 'Licence, price and deployment of some projects, checked by hand.',
  },
];

export const MANIFEST_PATH = 'data/manifest.json';
export const SCHEMA_DIR = 'data/schema';
export const CONTRACT_PATH = 'docs/public-data.md';

/** The page of a repository file on GitHub. */
export function fileUrl(path: string): string {
  return `${REPO_URL}/blob/main/${path}`;
}

export function directoryUrl(path: string): string {
  return `${REPO_URL}/tree/main/${path}`;
}

/** The file itself, for a script. */
export function rawUrl(path: string): string {
  return `${REPO_URL.replace('https://github.com/', 'https://raw.githubusercontent.com/')}/main/${path}`;
}
