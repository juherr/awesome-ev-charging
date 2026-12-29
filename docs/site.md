# The static site

`site/` holds a fully static [Astro](https://astro.build/) site published at
<https://juherr.dev/awesome-ev-charging/>. It is an additional
**reading view** over data this repository already publishes: `README.md` and
the canonical CSVs stay authoritative, and the site never adds a fact they do
not hold. No server, no database, no network access and no GitHub API call at
build time.

Pages:

| Path | Source |
| --- | --- |
| `/` | counts derived from the export |
| `/projects/` | `projects.json`, filtered and sorted in the browser |
| `/projects/<owner>/<name>/` | one page per project, `id` lowercased, with its record of `project-facts.json` |
| `/resources/` | `resources.json`: what the README lists outside the project listing, discontinued ones left out |
| `/csms/` | `csms.json` |
| `/data/` | the manifest and git: the JSON files, their schemas, versions and dates |
| `/specifications/` | `README.md` section `## Specifications` |
| `/regulations/` | `README.md` section `## Regulation & Standards Bodies` |

The projects directory renders the whole list server-side, so browsing works without
JavaScript. Filtering needs it, and so does a filtered address such as
`/resources/?pricing=paid`: without it, each directory shows its default list and a
notice says so. A small script filters, sorts and keeps the URL query parameters
(`q`, `protocol`, `category`, `version`, `language`, `host`, `pricing`, `source`,
`deployment`, `state`, `sort`) in sync. That logic lives in the pure module
`site/src/lib/filter.ts`. The resources page works the same way with `kind`, `pricing`,
`source` and `deployment` (`site/src/lib/resources.ts`), and the CSMS directory with `q`,
`ocpp`, `deployment`, `certified`, `source` and `ocpi` (`site/src/lib/csms.ts`). There, a
product deployed both ways answers to each model, OCPI is a checkbox because it is only ever
attested or unknown, and the badge follows the CSMS `pricing` vocabulary (`isSold`).

The curated facts, their filters and the rule of the 💲 **Paid offer** badge are in
`site/src/lib/facts.ts`, shared by both pages. The badge is derived from `pricing`, never
stored. A project without a record is `unknown` in the three filters, which is not `free`.
A project page shows the licence detected by the host and the curated one side by side,
each under its own name: neither replaces the other when they disagree.

## Data flow

```text
classifications.csv, resources.csv, csms*.csv          canonical, curated
        │  pipeline.py render, pipeline.py resources, csms.py render  --export-dir data
        ▼
data/projects.json, resources.json, project-facts.json, csms.json, manifest.json
        │  astro build (validated against data/schema/)
        ▼
site/dist/                              static HTML, deployed to Pages
```

The build reads the export from a data directory, `AEC_DATA_DIR`, by default
`../data` relative to `site/`. At build start it validates every file against
`data/schema/*.schema.json` and requires `schema_version` major 1; a missing
or invalid file stops the build with the loader's message. So does a record of
`project-facts.json` that is repeated or whose project is not in `projects.json`: the row
of `resources.csv` follows a renamed or removed project.

The footer and `/data/` say when each payload last changed: the date of the last commit
that touched the file, asked of git at build time (`site/src/lib/dates.ts`), because the
export carries no date. It needs the full history, which `pages.yml` fetches. In a shallow
clone, as in `site.yml`, or when the file has uncommitted changes, the date is unknown.

The editorial pages render `README.md` at build time. Its relative links to
vendored files (`ocpp/…`, `img/…`, `csms.md`, …) are rewritten to the file on
GitHub, so the PDFs and schemas are never copied into `dist/`.

The build therefore reads `../README.md` and `../data/schema/`: run it from
`site/` with the whole repository checked out.

## Local commands

The mise tasks in the root `mise.toml` wrap everything. Node is pinned there
(exact 22.x LTS), and `site/` is a separate npm package with its own
`package-lock.json`.

```bash
mise run site-install   # npm ci in site/
mise run site-dev       # dev server; set AEC_DATA_DIR to pick the data
mise run site-build     # static build into site/dist/ from AEC_DATA_DIR
mise run site-check     # astro check + vitest + fixture build + link check
mise run site-e2e       # browser tests, against the fixture build
mise run site-fixture   # regenerate site/fixtures/data/ (from the repo root)
```

To work on the site without the live data, build against the fixture:

```bash
AEC_DATA_DIR=fixtures/data mise run site-dev
AEC_DATA_DIR=fixtures/data mise run site-build
```

The path is relative to `site/`, where both tasks run.

## Browser tests

`site/e2e/` holds the [Playwright](https://playwright.dev/) tests of what the unit tests
cannot see: the filters of the three directories combined in the page, a filtered address
opened and reloaded, Back, and the phone filter panel. `site/playwright.config.ts` builds
the site from the fixture, overwriting `dist/`, and serves it itself.

Install the browser once, in `site/`, with `npx playwright install chromium`. When a
test fails, `npx playwright show-trace` opens the trace kept in `site/test-results/`.

`site/fixtures/data/csms.json` is a copy of the live export, so the CSMS tests derive their
expected counts from it.

## Base path and internal links

The site is a GitHub Pages project site, so `site/astro.config.mjs` sets
`site: 'https://juherr.dev'`, `base: '/awesome-ev-charging'` and
`trailingSlash: 'always'`. The domain is `juherr.dev`, not
`juherr.github.io`: the owner's user site has that custom domain, so GitHub
serves every project site under it, and `juherr.github.io` answers with a 301
redirect. `site` must name the domain that answers, or the canonical links,
the sitemap and the Open Graph URLs all point at a redirect. If the user
site's domain changes, change `site` with it.

**Every internal link goes through `url()`** (`site/src/lib/url.ts`), which
prefixes `import.meta.env.BASE_URL`; `projectPath(id)` builds a project page
link. A hard-coded `/projects/` would work in `astro dev` and break once
deployed under the base path.

`site/scripts/check-links.mjs` enforces it after the build. It reads every
`href` and `src` in `dist/` and fails on a document-relative link, a link
outside the base path, or a link to a file the build did not produce (a page
link without its trailing slash included). `site-check` runs it.
It also fails on an absolute URL whose scheme is not `http:`, `https:` or
`mailto:`, and on a path that leaves the base path or `dist/` once its `..`
segments (encoded ones included) are resolved.

## The fixture and its drift test

CI cannot build against `data/` while `projects.json` is missing, and should
not depend on the live export anyway. `site/fixtures/` holds a small committed
`repos.enriched.csv` and `resources.csv`, and the `data/` directory that the **real
exporter** renders from them (`pipeline.py render` and `pipeline.py resources`, both with
`--export-dir`), with `csms.json` and its manifest entry copied from `data/`.

`tests/test_site_fixture.py` (run by `mise run test`) re-renders the fixture
and fails when the committed copy differs. After a change to the exporter,
run `mise run site-fixture` and commit the result.

## CI and deployment

- `.github/workflows/site.yml` runs `mise run site-install`,
  `mise run site-check` and `mise run site-e2e` on pull requests and pushes to `main` that touch
  `site/`, `data/`, `README.md`, `pipeline.py`, `resources.py`, `mise.toml` or the workflow.
  It also runs `mise run site-check-data`: a build from `data/` and the link
  check on that build.
- `.github/workflows/pages.yml` builds from `data/` and deploys on pushes to
  `main` that touch `site/`, `data/`, `README.md`, `mise.toml` or the
  workflow, and on demand (`workflow_dispatch`).

**Enabling Pages** (once, by a repository admin): Settings → Pages → Build
and deployment → Source: **GitHub Actions**. The `github-pages` environment
is created on the first deploy.

## Dependency updates

`.github/dependabot.yml` tracks the npm dependencies in `site/`: once a week,
one pull request groups the minor and patch updates, and each major update
gets its own. `site.yml` checks them like any other change to `site/`. Major
updates of `@types/node` are ignored, because the types follow the Node major
pinned in `mise.toml`: raise both together.

### Open `svgo` alerts

Assessed on 2026-12-28 with Astro 7.5.3 and `svgo` 4.1.0. `npm audit` flags
`svgo` and Astro because of two transitive packages:

- `css-what`: parsing or serializing crafted or deeply nested CSS selectors
  ([GHSA-4x64-245j-54h4](https://github.com/advisories/GHSA-4x64-245j-54h4),
  [GHSA-2xp8-p559-r942](https://github.com/advisories/GHSA-2xp8-p559-r942),
  [GHSA-9j36-46c5-8qff](https://github.com/advisories/GHSA-9j36-46c5-8qff)).
- `domutils`: walking very large or deeply nested documents, for example
  [GHSA-42h4-gpjh-8xhf](https://github.com/advisories/GHSA-42h4-gpjh-8xhf) and
  [GHSA-67qx-9g9r-35qr](https://github.com/advisories/GHSA-67qx-9g9r-35qr).

In the current configuration, we found no path to that code. In the lockfile,
both packages are only reachable through `svgo`, which Astro imports when an
optimizer built by `svgoOptimizer()` runs; `site/astro.config.mjs` configures
none. The build of the fixture leaves none of these package names in `dist/`.

This is not a proof that every exposure is absent: the packages are still
installed on developer machines and in CI, and the assessment lapses if the
site enables `svgoOptimizer()` or another dependency starts using them.

Keep following the alerts and the upstream fix
([svg/svgo#2357](https://github.com/svg/svgo/pull/2357)). Do not force the
Astro major downgrade that `npm audit fix --force` proposes without evidence
that it is safer.

## A domain of its own

Giving this repository its own domain (rather than inheriting the user
site's, as above) changes the URL scheme, not the code:

- `site` in `astro.config.mjs` becomes the domain, and `base` becomes `/`
  (or is removed). `url()` follows `BASE_URL`, so no link changes; the link
  checker takes the base as its second argument and must follow it.
- Canonical links, the sitemap and Open Graph URLs derive from `site`, so
  they move with it.
- Set the domain in Settings → Pages. With a GitHub Actions deploy, "no
  `CNAME` file is created, and any existing `CNAME` file is ignored and is not
  required"
  ([Managing a custom domain](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/managing-a-custom-domain-for-your-github-pages-site)),
  so the artifact needs none. Configure the DNS records, then enable "Enforce
  HTTPS".
