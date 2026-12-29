/**
 * The site's only data source: the committed public JSON export
 * (docs/public-data.md). It is read once at build time, validated against the
 * repository's schemas, and never fetched from the network.
 *
 * `null`, an empty list or a missing entry means unknown, never "no": the
 * types below keep that distinction, and the pages must too.
 */
import { createHash } from 'node:crypto';
import { existsSync, readFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import Ajv2020 from 'ajv/dist/2020.js';

export type Host = 'github' | 'codeberg' | 'other';
export type Curation = 'selection' | 'dormant' | 'to_refine';

export interface Category {
  main: string;
  sub: string | null;
}

export interface Project {
  id: string;
  full_name: string;
  url: string | null;
  host: Host | null;
  description: string | null;
  primary_category: Category | null;
  categories: Category[];
  ocpp_versions: string[] | null;
  ocpi_versions: string[] | null;
  language: string | null;
  license: string | null;
  stars: number | null;
  forks: number | null;
  archived: boolean | null;
  dormant: boolean | null;
  deprecated: true | null;
  curation: Curation;
  pushed_at: string | null;
  updated_at: string | null;
  topics: string[];
  discovered_via: string[];
}

export interface CsmsCertificate {
  number: string;
  ocpp_version: string;
  type: string;
  software_version: string | null;
  date: string | null;
  url: string | null;
}

export interface CsmsDocumentedFeature {
  feature: string;
  source_urls: string[];
}

export interface CsmsProduct {
  id: string;
  name: string;
  company: string | null;
  oca_company_url: string | null;
  website: string | null;
  repo: string | null;
  repo_url: string | null;
  source_available: true | null;
  source_model: Exclude<SourceModel, 'closed_source'> | null;
  /** `sold`: a paid offer exists. `free_self_hosted` is about that edition: other offers are unknown. */
  pricing_model: 'free_self_hosted' | 'sold' | null;
  deployment_models: Exclude<Deployment, 'local'>[] | null;
  ocpp_versions: string[] | null;
  certificates: CsmsCertificate[];
  features_certified: string[];
  features_documented: CsmsDocumentedFeature[];
  ocpi: true | null;
  iso15118: true | null;
  eichrecht: true | null;
  api: true | null;
  api_docs: string | null;
  pricing: string | null;
  pricing_url: string | null;
  changelog: string | null;
  hq_country: string | null;
  hq_city: string | null;
  company_founded: string | null;
  first_release: string | null;
  latest_version: string | null;
  latest_version_date: string | null;
  license: string | null;
  deployment: string | null;
  status: string | null;
  notes: string | null;
  sources: string[];
}

export type Pricing = 'free' | 'freemium' | 'paid';
export type SourceModel = 'open_source' | 'source_available' | 'closed_source';
export type Deployment = 'hosted' | 'self_hosted' | 'local';
export type ResourceKind = 'tool' | 'certification' | 'dataset' | 'api' | 'roaming_hub';

/** What resources.csv records about a resource or a project, checked by hand. */
export interface CuratedFacts {
  docs_url: string | null;
  source_model: SourceModel | null;
  code_license: string | null;
  data_license: string | null;
  pricing: Pricing | null;
  pricing_url: string | null;
  deployment: Deployment[] | null;
  sources: string[];
  checked_at: string;
}

export interface Resource extends CuratedFacts {
  id: string;
  name: string;
  kind: ResourceKind;
  status: 'active' | 'discontinued';
  url: string;
  repo: string | null;
  description: string;
  /** The pages the description links, without their position in it. */
  links: { text: string; url: string }[];
  categories: { main: string; sub: string }[];
}

export interface ProjectFacts extends CuratedFacts {
  /** The `id` of a project, which may have left the listing since. */
  project_id: string;
}

export interface ManifestEntry {
  file: string;
  sha256: string;
  records: number;
  inputs: Record<string, string>;
}

export type PayloadKey = 'projects' | 'csms' | 'resources' | 'project_facts';

export interface Manifest {
  schema_version: string;
  payloads: Partial<Record<PayloadKey, ManifestEntry>>;
}

export interface SiteData {
  dataDir: string;
  projects: Project[];
  csms: CsmsProduct[];
  resources: Resource[];
  /** By `project_id`. Most projects have none: nobody has checked them. */
  facts: Map<string, ProjectFacts>;
  manifest: Manifest;
}

export interface LoadOptions {
  /** Directory holding the payloads and manifest.json. */
  dataDir: string;
  /** Directory holding the schema of each payload. */
  schemaDir: string;
}

/** The only schema major version this site renders. */
export const SCHEMA_MAJOR = 1;

/** A data problem that must stop the build, with a message saying what to do. */
export class DataError extends Error {
  override name = 'DataError';
}

/**
 * The data directory: `AEC_DATA_DIR` when set, else `../data`. Both resolve
 * against `cwd`, which is `site/` for the npm scripts and the mise tasks.
 */
export function resolveDataDir(
  env: Record<string, string | undefined> = process.env,
  cwd: string = process.cwd(),
): string {
  return resolve(cwd, env.AEC_DATA_DIR || '../data');
}

/**
 * The schemas always come from the repository's `data/schema/`, whatever the
 * data directory: the fixture is checked against the same contract as the
 * published export.
 */
export function resolveSchemaDir(cwd: string = process.cwd()): string {
  return resolve(cwd, '../data/schema');
}

function readJson(path: string, label: string): any {
  let text: string;
  try {
    text = readFileSync(path, 'utf-8');
  } catch (error) {
    throw new DataError(`Cannot read ${label} at ${path}: ${(error as Error).message}`);
  }
  try {
    return JSON.parse(text);
  } catch (error) {
    throw new DataError(`${label} at ${path} is not valid JSON: ${(error as Error).message}`);
  }
}

function checkMajor(json: any, label: string, path: string): void {
  const version = json?.schema_version;
  if (typeof version !== 'string') {
    throw new DataError(`${label} at ${path} has no schema_version; expected major ${SCHEMA_MAJOR}.`);
  }
  if (Number(version.split('.')[0]) !== SCHEMA_MAJOR) {
    throw new DataError(
      `${label} at ${path} has schema_version ${version}; this site renders major ` +
        `${SCHEMA_MAJOR} only. Update the site for the new contract (docs/public-data.md).`,
    );
  }
}

function validator(schemaDir: string, file: string) {
  const ajv = new Ajv2020({ allErrors: true, strict: true });
  // The only format the schemas use; Ajv ships none, and its strict mode refuses an unknown one.
  ajv.addFormat('date', (value: string) => {
    const day = new Date(`${value}T00:00:00Z`);
    return !Number.isNaN(day.getTime()) && day.toISOString().startsWith(value);
  });
  return ajv.compile(readJson(join(schemaDir, file), file));
}

function validate(json: unknown, label: string, path: string, schemaDir: string, schemaFile: string) {
  const check = validator(schemaDir, schemaFile);
  if (check(json)) return;
  const problems = (check.errors ?? [])
    .slice(0, 10)
    .map((e) => `  ${e.instancePath || '/'} ${e.message ?? ''}`.trimEnd())
    .join('\n');
  throw new DataError(`${label} at ${path} does not match ${schemaFile}:\n${problems}`);
}

const isObject = (value: unknown): value is Record<string, unknown> =>
  typeof value === 'object' && value !== null && !Array.isArray(value);

/**
 * Check the manifest's structure and that each entry describes the payload
 * actually loaded. There is no manifest schema in `data/schema/`, so the
 * structure is checked here, against what the exporter writes
 * (`pipeline.write_manifest`): `sha256` is the SHA-256 of the payload file's
 * raw bytes, and `records` the length of its record list.
 */
function checkManifest(
  manifest: any,
  manifestPath: string,
  payloads: Record<PayloadKey, { file: string; path: string; records: number }>,
): void {
  const fail = (message: string): never => {
    throw new DataError(`manifest.json at ${manifestPath}: ${message}`);
  };
  if (!isObject(manifest.payloads)) fail('payloads must be an object keyed by payload name.');
  for (const [key, payload] of Object.entries(payloads)) {
    const entry = manifest.payloads[key];
    const field = `payloads.${key}`;
    if (entry === undefined) {
      fail(`no ${field} entry; re-render the export so the manifest describes ${payload.file}.`);
    }
    if (!isObject(entry)) fail(`${field} must be an object.`);
    if (entry.file !== payload.file) fail(`${field}.file must be "${payload.file}".`);
    if (typeof entry.sha256 !== 'string' || !/^[0-9a-f]{64}$/.test(entry.sha256)) {
      fail(`${field}.sha256 must be a lowercase hex SHA-256.`);
    }
    if (!Number.isInteger(entry.records) || entry.records < 0) {
      fail(`${field}.records must be a non-negative integer.`);
    }
    if (!isObject(entry.inputs) || !Object.values(entry.inputs).every((v) => typeof v === 'string')) {
      fail(`${field}.inputs must map each input path to its checksum.`);
    }
    const actual = createHash('sha256').update(readFileSync(payload.path)).digest('hex');
    if (actual !== entry.sha256) {
      throw new DataError(
        `${payload.file} at ${payload.path} has SHA-256 ${actual}, which does not match ` +
          `${entry.sha256} in manifest.json; the payload and the manifest are out of step.`,
      );
    }
    if (payload.records !== entry.records) {
      throw new DataError(
        `${payload.file} at ${payload.path} holds ${payload.records} records, but ` +
          `manifest.json says ${entry.records}.`,
      );
    }
  }
}

function payloadPath(dataDir: string, file: string, label: string, hint = ''): string {
  const path = join(dataDir, file);
  if (!existsSync(path)) {
    throw new DataError(`${label} not found in ${dataDir}.${hint}`);
  }
  return path;
}

const RESOURCES_HINT = ' It is written by `python pipeline.py resources --export-dir data`.';

/** Each payload: its file, the key of its record list, and what to do when it is missing. */
const PAYLOADS: Record<PayloadKey, { file: string; list: string; hint: string }> = {
  projects: {
    file: 'projects.json',
    list: 'projects',
    hint:
      ' It is written by `python pipeline.py render --export-dir data`. ' +
      'Build against the fixture with AEC_DATA_DIR=fixtures/data, or point ' +
      'AEC_DATA_DIR at a directory that holds a render of the export.',
  },
  csms: { file: 'csms.json', list: 'products', hint: '' },
  resources: { file: 'resources.json', list: 'resources', hint: RESOURCES_HINT },
  project_facts: { file: 'project-facts.json', list: 'project_facts', hint: RESOURCES_HINT },
};

/**
 * The curated facts by project id. The exporter already refuses a fact about a
 * project that `projects.json` does not list; the same rule holds here, so that a
 * record the site would drop without a word stops the build instead.
 */
function factsByProject(facts: ProjectFacts[], projects: Project[], path: string): Map<string, ProjectFacts> {
  const listed = new Set(projects.map((p) => p.id));
  const byId = new Map<string, ProjectFacts>();
  for (const fact of facts) {
    const id = fact.project_id;
    if (byId.has(id)) throw new DataError(`project-facts.json at ${path} holds two records for ${id}.`);
    if (!listed.has(id)) {
      throw new DataError(
        `project-facts.json at ${path} has a record for ${id}, which projects.json does not list. ` +
          'Rename or remove its row in resources.csv, then run `python pipeline.py resources --export-dir data`.',
      );
    }
    byId.set(id, fact);
  }
  return byId;
}

/** Read and validate the export in `dataDir`; throws a DataError on any problem. */
export function loadData({ dataDir, schemaDir }: LoadOptions): SiteData {
  const keys = Object.keys(PAYLOADS) as PayloadKey[];
  const byKey = <T>(make: (key: PayloadKey) => T) =>
    Object.fromEntries(keys.map((key) => [key, make(key)])) as Record<PayloadKey, T>;

  const paths = byKey((key) => payloadPath(dataDir, PAYLOADS[key].file, PAYLOADS[key].file, PAYLOADS[key].hint));
  const manifestPath = payloadPath(dataDir, 'manifest.json', 'manifest.json');
  const manifest = readJson(manifestPath, 'manifest.json');
  checkMajor(manifest, 'manifest.json', manifestPath);
  const records = byKey((key): any[] => {
    const { file, list } = PAYLOADS[key];
    const json = readJson(paths[key], file);
    checkMajor(json, file, paths[key]);
    validate(json, file, paths[key], schemaDir, file.replace(/\.json$/, '.schema.json'));
    return json[list];
  });
  checkManifest(
    manifest,
    manifestPath,
    byKey((key) => ({ file: PAYLOADS[key].file, path: paths[key], records: records[key].length })),
  );

  return {
    dataDir,
    projects: records.projects as Project[],
    csms: records.csms as CsmsProduct[],
    resources: records.resources as Resource[],
    facts: factsByProject(records.project_facts, records.projects, paths.project_facts),
    manifest: manifest as Manifest,
  };
}

let cached: SiteData | undefined;

/** The build's data, from `AEC_DATA_DIR` (default `../data`), loaded once. */
export function getData(): SiteData {
  cached ??= loadData({ dataDir: resolveDataDir(), schemaDir: resolveSchemaDir() });
  return cached;
}

/** The short form of each payload's SHA-256, or null when the manifest has no entry. */
export function dataVersion(manifest: Manifest): Record<PayloadKey, string | null> {
  const short = (key: PayloadKey) => manifest.payloads[key]?.sha256.slice(0, 7) ?? null;
  return {
    projects: short('projects'),
    csms: short('csms'),
    resources: short('resources'),
    project_facts: short('project_facts'),
  };
}
