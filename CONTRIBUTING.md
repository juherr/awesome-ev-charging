# Contributing

Thanks for helping improve **Awesome EV Charging**! Contributions of new
tools, fixes to descriptions, and better categorization are all welcome.

> **Important:** the project listing under `## Tools and Resources` in
> `README.md` is **generated**. It lives between the
> `<!-- BEGIN GENERATED PROJECTS -->` / `<!-- END GENERATED PROJECTS -->`
> markers and is overwritten on every render. **Never edit it by hand** — change
> the pipeline inputs instead (see below).

There are two ways to contribute, depending on how hands-on you want to be.
Before either, check that the resource fits the scope below.

## Scope

Awesome EV Charging is a catalogue for **developers and technical
practitioners** of EV charging. It lists:

- open-source EV charging projects;
- developer tools and libraries;
- protocol implementations (OCPP, OCPI, ISO 15118, OICP, …);
- specifications, standards and technical documentation;
- other public technical resources useful to developers.

**Not everything has to be open source.** Commercial products, proprietary
services and paid APIs are eligible under the same criteria as open-source
projects (see the [editorial policy](#editorial-policy)): a conformance test tool
with public documentation, for example. Reference
catalogues stay in scope too: the CSMS catalogue in [`csms.md`](csms.md) lists
commercial platforms on purpose (see
[Adding or correcting a CSMS entry](#adding-or-correcting-a-csms-entry)). The
criterion is usefulness to developers, not whether something is free or paid.

**Out of scope**, unless they are open source or offer a meaningful technical
resource:

- consumer-facing charging apps;
- eMSP subscriptions and charge cards;
- charging or payment services;
- marketing-only product websites.

The "Add a link" template accepts a non-GitHub project URL so that public
technical resources hosted elsewhere — a specification, documentation site, or
a repository on another forge — can be suggested. It does **not** mean that any
commercial product website will be listed.

| Eligible | Not eligible |
| --- | --- |
| An OCPP or OCPI library, on any forge | A charge-point finder app for drivers |
| A charging station or CSMS simulator | A charging subscription or charge card offer |
| A protocol specification, schema or test suite | A payment or roaming service's landing page |
| Public API documentation for a charging platform | A product page with no technical content |
| A commercial CSMS documented in the CSMS catalogue | A vendor's marketing brochure |

## Editorial policy

These rules apply in the same way to open-source projects, to commercial
products and to the maintainer's own projects.

### What a listing needs

- **A concrete technical use** for people who build, operate, integrate or test
  charging systems.
- **Public documentation** that lets a reader judge the resource before signing
  up or paying: a README, a reference, an API description.
- **Verifiable facts.** Protocol versions, features and coverage come from a
  primary source: the project's documentation, code or specification. A claim
  nobody can check is left out.
- **Clear terms.** A paid plan, a required account, a quota, a regional limit or
  a restriction on reuse is part of the description when it affects the listed
  use.
- **Something new.** When a similar resource is already listed, say what differs.
  One product gets one entry, not one per page or feature.

Nothing here is a reason to hesitate: if you do not know a licence or a price,
say so in the issue and a maintainer will look.

### How descriptions are written

- Factual and neutral, one or two sentences. No "leading", "powerful" or
  "production-ready".
- **No implied certification.** Only an official programme certifies or approves,
  such as those of the Open Charge Alliance for OCPP or the EVRoaming Foundation
  for OCPI. An independent tool "tests" or "checks", whatever test cases it follows.
  A generated description never mentions a certification, because the classifier
  only reads the README and cannot verify one. A verified CSMS
  certification is recorded in the [CSMS catalogue](csms.md), from the Open
  Charge Alliance registry.
- Say when a tool depends on a proprietary service or needs an account.

### Say what you mean by "open" and "free"

These terms are independent of each other. An open-source project can have a paid
hosted edition, and a free API can serve proprietary data.

| Term | Meaning here |
| --- | --- |
| Open source | The code is under an [OSI-approved licence](https://opensource.org/licenses) |
| Source-available | The code is publicly accessible, whatever its licence, as in the CSMS catalogue. Open source is a subset |
| Closed source | The code is not published |
| Open data | The data is under a licence that allows reuse and redistribution, such as CC0 or CC BY |
| Proprietary data | The terms restrict reuse or redistribution, even when access is free |
| Free access | The listed use costs nothing. A time-limited trial does not count |
| Commercial offering | Access to the listed use, or to a real part of it, is sold: paid, freemium or on quote |

The licence of the code and the licence of the data are two facts: state both for
a dataset with a repository. For an API or a dataset, also state the source of the
data, its coverage and how often it is updated. Distinguish the price a driver
pays to charge from the network fee a site operator pays. When a fact is unknown,
leave it out or say that it is unknown; never turn it into a "no".

### Declare your interest

Proposing your own product is welcome. Say so in the issue or the pull request: "I
maintain this", "I work for the vendor", "submitted for a client". It does not
count against the entry. Automated and AI-assisted contributions are welcome too,
under the same rules, and should say so.

Listing is free and cannot be bought. It is not an endorsement.

### Keeping entries current

An entry can be corrected, moved or removed when its documentation disappears, the
service closes, its terms change, or its description no longer holds. The absence
of recent commits alone does not make a finished or hosted resource obsolete. Open
an issue if you spot one.

## 1. The easy way — open an issue

If you just want to suggest a tool or report a wrong description/category, open an
issue with the **"Add a link"** template:

👉 <https://github.com/juherr/awesome-ev-charging/issues/new/choose>

The template asks for three things, and has a few optional questions (your link to
the project, access, licences) that speed up the review:

- **Link** — the GitHub (or project) URL.
- **Description** — a short, factual one-liner.
- **Category** — where it belongs, as `Main > Sub` (e.g. `OCPP > Libraries`).

A maintainer will run it through the pipeline for you. This is the recommended
path if you don't want to set up the tooling.

## 2. The hands-on way — edit the data and re-render

If you're comfortable running the pipeline, you can prepare the change yourself
and open a pull request.

### Resources without a GitHub repository

A hosted tool, a documentation site, a dataset or an API has no row in the
generated project listing. Where it goes depends on what it is:

- A test tool, an official certification programme, a dataset, a data API or a roaming hub is a
  row of [`resources.csv`](resources.csv), described below. That includes a GitHub
  repository whose purpose is the dataset.
- A specification, a regulation or a standard is written by hand in the matching
  README section, outside the `GENERATED` markers.
- A CSMS goes to the [CSMS catalogue](#adding-or-correcting-a-csms-entry) instead.

`resources.csv` is edited by hand, and no script writes it. Keep the rows sorted by
`id`, then run `mise run resources` (or
`python pipeline.py resources --export-dir data`): it checks the file and refreshes the
README blocks, `data/resources.json` and `data/project-facts.json`, offline and without a token.

| Column | Meaning |
| --- | --- |
| `id` | A lowercase slug that never changes, even when the name does |
| `name`, `url` | The title and the link of the README entry |
| `docs_url` | The public technical documentation |
| `repo` | `owner/repo`, only when `url` links that GitHub repository: the entry *is* the repository, usually a dataset, and the generated listing skips it |
| `kind` | The README section: `tool` (Inspection and developer tests), `certification` (an official programme, or the official page that explains one), `dataset` (under an open licence), `api` or `roaming_hub` (a platform that connects CPOs and eMSPs). `project` is the exception described below |
| `categories` | `Main > Sub` labels of `CATEGORY_TREE`, separated by `\|` |
| `description` | The README text, written as the [editorial policy](#how-descriptions-are-written) asks. Inline Markdown links are allowed |
| `source_model` | `open_source`, `source_available` (public code without an OSI-approved licence) or `closed_source` |
| `code_license`, `data_license` | An SPDX identifier from the lists in `resources.py`, or `proprietary` when the terms were read and restrict use, modification or redistribution. Add a missing identifier there, after checking it on [spdx.org](https://spdx.org/licenses/) |
| `pricing`, `pricing_url` | `free`, `freemium` (a lasting free plan, and a paid one) or `paid` (quote-only and trial-only included), for the listed use, and the page that says so |
| `deployment` | `hosted`, `self_hosted`, `local`; several are separated by `\|` |
| `status` | `active` or `discontinued`. A discontinued row leaves the README and stays in the file |
| `sources`, `checked_at` | The pages the facts come from, and the day they were last checked |

`source_model`, `pricing` and the two licences are separate facts: never deduce one
from another. **An empty cell means unknown**, so leave it empty rather than guess. The
only exception is the `code_license` of a custom licence, described below.

A hosted service and the code behind it are two entries. The Open Charge Map API is a
row here, and its server, `openchargemap/ocm-system`, stays a project of the generated
listing. Such a row leaves `repo` empty and cites the repository in `sources`.

A row has one price for all its `deployment` values. When the hosted edition has another
price than the one you host yourself, do not mix them: give the hosted service its own
row, if it is in scope by itself, and keep only the other `deployment` values on the
first row. A time-limited trial is not a free edition.

A `project` row describes what the repository publishes, and nothing sold beside it: not
an enterprise edition, a commercial licence, the API that the repository documents, or
the full dataset of which it holds a sample. Those facts go in no column of the row.

A `project` row is not an entry. It adds verified facts to a repository that the
generated listing already has: fill `repo`, the facts, `sources` and `checked_at`, and
leave `name`, `url`, `categories`, `description` and `status` empty. Use it when GitHub
does not detect the licence, or to record a price or a deployment. Read the licence
file: a public repository is not evidence of an open-source licence. When the code is
under a choice of licences, record one of them.

A custom licence has no SPDX identifier. Read what it allows:

| The terms | `source_model` | `code_license` |
| --- | --- | --- |
| Allow use, modification and redistribution, with conditions of their own (`codetics-software/ev-server-lite`: a mandatory attribution) | `source_available` | Empty |
| Forbid or restrict one of the three (`robeertm/ev-charge-tracker`: no modification, no redistribution) | `source_available` | `proprietary` |

So `source_available` with an empty `code_license` means custom terms, to be read in
`sources`. It does not say that they are restrictive.

**The 💲 marker** is derived from `pricing` (`freemium` or `paid`), so never type it in a
description. It is about the listed resource, not its vendor: free software with a paid
hosted edition is not marked. `mise run resources` updates the marker of the
README blocks. A price added to a `project` row reaches the generated listing at its next
render, usually the monthly refresh.

The repository of a `project` row must be in `data/projects.json`, or the export and the
tests fail. Add the row after the refresh that lists the repository. When a refresh renames
or drops it, correct or remove the row in the same pull request.

**Interim categories.** `CATEGORY_TREE` has no testing label for OCPI yet, so ChargerDojo
and the EVRoaming Test Tool are filed under `OCPI > Misc`. Their purpose shows in `kind`
and in the README section, not in `categories`.

If an entry written by hand links a GitHub repository, or a file or release inside
one, also add that repository to `HAND_LISTED_REPOS` in `pipeline.py`. `ingest` reads every GitHub
link of the README and would otherwise list it a second time;
`tests/test_editorial_policy.py` checks it, and the weekly discovery report says
when the repository is renamed or deleted. Run `npx markdownlint-cli2` before you
push; the pull request checks run `awesome-lint`.

### Where the data lives

Descriptions and categories are stored in **`classifications.csv`** — the durable,
**committed** source of truth. Its columns are:

| Column        | Meaning                                                                   |
| ------------- | ------------------------------------------------------------------------- |
| `full_name`   | `owner/repo`                                                              |
| `pushed_at`   | last push timestamp (informational — leave it alone)                      |
| `categories`  | one or more `Main > Sub` entries, pipe-separated (e.g. `Other > Battery`) |
| `description` | the factual one-sentence description shown in the list                    |
| `signals`     | fingerprint of what the classifier read (cache key — leave it alone)      |

- Valid **main** categories come from `CATEGORY_TREE` in `pipeline.py`: `OCPP`,
  `OCPI`, `iso15118`, `OICP`, `EMIP`, `OIOI`, `Eichrecht`, `OpenADR`, `OSCP`, `Other`. Every main
  carries a **sub**category, also listed in `CATEGORY_TREE` — `Other` included,
  which has a closed list (`Home automation`, `EVSE firmware`, `Simulators`, …).
  Propose a new subcategory only when none fits.
- A repo can belong to several categories: separate them with `|`, e.g.
  `Other > Maps & route planning|Other > Developer tools & libraries`.

Use protocol-specific `Message inspection`, `Testing & conformance` and
`Security testing` slots where available. A simulator emulates an endpoint;
a test suite checks behavior; neither is an official certification system.
Document the EVCC/SECC or VEN/VTN role and supported protocol edition from the
project's own documentation. Put EXI codecs and SLAC implementations in their
ISO 15118 subcategories, and retain general EMS, grid simulation and data-model
tools under `Other`. Do not infer bidirectional power transfer from “V2G”.

Regulations, standards and organizations are hand-authored outside the README's
generated markers. Prefer official legal texts and publisher catalogues; state
jurisdiction, publication status and scope, and distinguish binding provisions,
voluntary standards, certification schemes and technical recommendations.
Cross-reference existing specifications instead of repeating their links.
See [the content audit](docs/content-taxonomy-audit.md) for the taxonomy rationale
and verification record.

**Do not commit** the generated artifacts `repos.csv`, `repos.enriched.csv`,
`cache_github/`, or `list.txt` — they're git-ignored. The files meant to be
committed are `classifications.csv`, `resources.csv`, `README.md`, `legacy-projects.md`,
`csms.csv`, `csms-features.csv` and `csms-certificates.csv` (plus `csms.md` and
`csms-features.md`).

### Setup

The project is managed with [mise](https://mise.jdx.dev/) (pins Python 3.11.18 and
auto-creates a `.venv`):

```bash
mise trust        # once, after cloning
mise run install  # alias: mise run i
mise run install-dev  # adds pytest, if you want to run the tests
```

A GitHub token is optional; the mise tasks wire one in via `gh auth token` when
the `gh` CLI is authenticated. Without a token, GitHub's unauthenticated rate
limits apply.

The static site under `site/` is a reading view of the same data, built from
`data/*.json` and `README.md`: fix a fact in the CSVs or the README, never in
the site. To work on the site itself (`mise run site-install`, then
`mise run site-check`), see [docs/site.md](docs/site.md).

### ⚠️ The one thing to remember

`render` reads **`repos.enriched.csv`**, *not* `classifications.csv`. So after
editing the committed CSV you must **re-run `enrich` (without `--refresh`)** to
copy your edits into the enriched CSV, then `render`.

`--refresh` re-runs the classifier for **every** repo and would overwrite your
hand-edited cells — never use it when you want to keep manual edits.

### Common workflows

#### Fix a description

1. `mise run ingest`. Always run it: every later `enrich` reads the
   `repos.csv` it writes, and a fresh checkout has none.
2. `python pipeline.py enrich --token "$(gh auth token)" --only <owner>/<repo>`,
   so the row's `signals` fingerprint matches the repo as it is today. Skip
   this step only if none of the signature's inputs (listed below) changed
   since the row was written. `--only` keeps the other repos away from the
   classifier: see "Add a project".
3. Edit the `description` cell for that repo's row in `classifications.csv`.
4. `python pipeline.py enrich --token "$(gh auth token)" --max-llm-calls 0` —
   it runs from the cache alone, and carries your edit into
   `repos.enriched.csv`.
5. `python pipeline.py render --readme README.md --export-dir data`
6. Commit `classifications.csv`, `README.md` and `legacy-projects.md`: a
   project in the Dormant or To refine group is rendered there, not in the
   README.

To make a correction permanent, put it in `REPO_OVERRIDES` in `pipeline.py`
instead, e.g. `"owner/repo": {"description": "…"}` with the key in lower case and a
comment giving the reason and the source. It is applied at render time and survives
every re-classification. Use it for a factual error, a marketing claim or an
implied certification: an edit of `classifications.csv` only lasts until the
project changes its README, as explained below.

The `signals` fingerprint hashes the whole classifier prompt: the repo's GitHub
description, its topics and the first 4,000 characters of its README
(`README_PROMPT_CHARS`), plus the taxonomy (`CATEGORY_TREE`) and the classifier
instructions (`CLASSIFIER_INSTRUCTIONS`) in `pipeline.py`. Editing against a
stale fingerprint does not stick: the next `enrich` re-classifies the repo and
overwrites your edit. Likewise, an edit only lasts until one of those inputs
changes again. A change to the repo's own inputs is usually when the
description needs revisiting anyway. A change to the taxonomy or the
instructions re-classifies **every** repo and overwrites every hand edit at
once. README edits past the 4,000-character cutoff change nothing, because the
model never sees them.

#### Change or move a category (section)

- *Option A — edit the data:* change the `categories` cell in
  `classifications.csv`, then
  `python pipeline.py enrich --token "$(gh auth token)" --max-llm-calls 0`
  → `render`. The same fingerprint rule as for a description applies.
- *Option B — code override (most robust):* add an entry to `CATEGORY_OVERRIDES`
  in `pipeline.py`, e.g. `"owner/repo": "Other > Battery"`, then just
  `python pipeline.py render --readme README.md --export-dir data`. This is applied
  at render time, needs no `enrich`, and survives `--refresh`.
- To merge near-duplicate subcategory names, add them to `SUBCATEGORY_ALIASES`
  in `pipeline.py` and re-render.

#### Add a project

1. Make it discoverable by `ingest`, via any one of:
   - it already matches one of the `TOPICS` GitHub topics, or
   - it's in one of the curated GitHub Stars lists in `STARRED_LISTS`
     (e.g. `juherr/ev`, `mateogreil/ev-mobility`), or
   - add its `owner/repo` to `ADDITIONAL_REPOS` in `pipeline.py`, or
   - add a GitHub link to it anywhere in `README.md`.
2. `mise run ingest`
3. `python pipeline.py enrich --token "$(gh auth token)" --only <owner>/<repo>`
   — classifies the new repo and appends it to `classifications.csv`. A plain
   `mise run enrich` would also pay for every new candidate and every repo
   whose description, topics or README changed since the last monthly
   refresh; `--only` defers them to that refresh (`deferred: N` in the
   summary). See
   [Enrich and classification](docs/pipeline-architecture.md#enrich-and-classification).
4. `python pipeline.py render --readme README.md --export-dir data`
5. Commit `classifications.csv`, `README.md` and `legacy-projects.md`: a new
   repo outside the Selection is rendered there, not in the README.

Whether a repo lands in the **Selection** block or the collapsed **To refine**
block is decided by a promotion score (the maintainers' star lists), not by manual
ordering. Contributing to this list does not promote your own projects.

#### Remove a project

1. Add its `full_name` to `EXCLUDED_REPOS` in `pipeline.py`.
2. `python pipeline.py render --readme README.md --export-dir data` — re-rendering
   is enough to drop it from the README (it's excluded at both ingest and
   render).
3. Optionally delete its row from `classifications.csv` to keep the cache clean.

## How classification works

New repos — and repos whose classifier inputs have changed: the GitHub
description, the topics or the first 4,000 characters of the README, or, for
every repo at once, the taxonomy or the classifier instructions — are
classified automatically by a pluggable LLM-CLI backend, selected with
`enrich --classifier` (`claude` — the default, using the skill agent
[`.claude/agents/repo-classifier.md`](.claude/agents/repo-classifier.md); `codex`;
or `copilot`). It reads the repo's own description and README and produces the
one-line description plus the `Main > Sub` categories. Editing `classifications.csv`
by hand is exactly how you correct or pin that result.

## Adding or correcting a CSMS entry

[`csms.md`](csms.md) is a separate deliverable with its own script, `csms.py`.
It lists Charging Station Management Systems as products rather than
repositories. Its tables live between `GENERATED` markers — **never edit them by
hand**.

**`csms.csv` is the canonical curated dataset.** The Markdown is only a view of
it: everything in `csms.md` and `csms-features.md` is reconstructed on every
render from the three CSVs plus the rules in `csms.py`.

```text
OCA registry ──► csms-certificates.csv ─┐
                                        ├─► csms.py render ─► csms.md
csms.csv          (curated products) ───┤                  └─► csms-features.md
csms-features.csv (curated features) ───┘
```

| File | Nature | Rule |
| --- | --- | --- |
| `csms-certificates.csv` | Generated mirror of the [OCA certified products registry](https://openchargealliance.org/certified-companies/), one row per certificate | Never edit it. Refresh with `python csms.py fetch`; corrections belong upstream with the OCA |
| `csms.csv` | Curated, one row per product (or per company) | The canonical dataset. No script ever writes it. This is where you contribute |
| `csms-features.csv` | Curated, one row per (product, feature, source) | No script ever writes it |

[`docs/csms-methodology.md`](docs/csms-methodology.md) explains the reasoning
behind all of this — inclusion rules, source precedence, feature derivation,
deduplication. Read it if a call is not obvious.

### Adding or updating a product

To add a product that is **not** OCA-certified (source-available or commercial),
add a row to `csms.csv`. To attach facts to an **already certified** product, add
a row and fill `oca_company` / `oca_product` with the exact strings from
`csms-certificates.csv` — the render merges the two. A mismatch prints a warning
rather than failing, since the OCA does rename and withdraw entries.

Every row needs a unique `slug`: it is the key `csms-features.csv` joins on, and
a missing or duplicated one fails the render.

For facts that belong to the **company** rather than to one product — website,
founding year, HQ — fill `oca_company` and leave `oca_product` empty. The row
then applies to every product listed under that company, certified or not, so
one row covers a vendor with several listings. It only fills gaps: whatever a
product row states about one product always wins.

`csms.csv` keeps more columns than the table renders — HQ country and city,
founding year, first release, latest version, pricing, ISO 15118, Eichrecht,
licence, deployment model, notes. Fill them when you can cite them; they are part
of the dataset even when no column shows them. `changelog` holds the product's
release-notes URL; nothing derives it, so curate it yourself when you want one
recorded — a source-available entry does not get its GitHub releases page
automatically.

Then:

```bash
mise run csms   # fetch + render, or run the two csms.py stages separately
mise run test   # the same validations CI runs
```

### Which sources are acceptable

**Every curated value needs a URL** — in the product row's `sources` column, or
in the feature row's `source_url`. If you cannot cite it, leave the cell empty:
an empty cell reads as *unknown*, and that is the honest answer. **A missing
value means unknown, never `No`.**

In order of preference: official API or technical documentation, official product
documentation and feature matrices, official product pages, vendor-maintained
repositories. Third-party marketing directories are a last resort and usually a
reason to leave the cell empty instead.

The one exception to the URL rule is `contributor:<name>`, for a fact a
maintainer knows from their own research but cannot cite publicly; say so in
`notes` too, and replace it with a URL when one turns up.

**Do not record private evaluation data here.** No sales contacts or personal
email addresses, no prices obtained under a quote or an NDA, no subjective
verdicts on a vendor's reputation or product quality. This file is a public,
factual catalogue; keep commercial assessments in your own notes.

### Recording API availability

Two columns, two different facts:

- **`api` is `Y` when a reliable source documents that the product exposes an
  API** — including a product page that says so while the reference itself sits
  behind a customer login. Cite that source in `sources`.
- **`api_docs` holds the documentation URL only when it is reachable without an
  account.** When set, the rendered `Y` links to it; otherwise the `Y` is plain.

An empty `API` cell means *unverified*, not *no API*.

### Adding vendor-documented features

Add one row per `(slug, feature, source_url)` to `csms-features.csv`, with the
sentence you relied on paraphrased in `note`. Two rows for one feature are fine
when two sources document it.

- `feature` must come from the **controlled vocabulary** (`FEATURE_VOCAB` in
  `csms.py`). A name outside it fails the render. Adding a capability is a
  deliberate edit to that table — otherwise the dataset collects twelve spellings
  of "load balancing".
- `source_url` is mandatory. An unsourced feature is not a feature.
- Marketing adjectives are not features: the source has to describe the
  capability.

**Never claim a certified feature by hand.** The `Certified (OCA)` column of
[`csms-features.md`](csms-features.md) is derived from the certificate type in
the registry; `csms-features.csv` only ever produces `Vendor-documented`
entries. A feature may legitimately appear in both columns — the vendor
documents what the OCA also certified — but vendor documentation never becomes
certification. Likewise, a commercial product built on an open-source project
does not make that project certified: see the `steve` and `powerfill` rows for
the worked example.

Absence is not evidence: leaving a feature out says we found no source, not that
the product lacks it.

### Other rules specific to these files

- **`source_available` is `Y` when the source code is publicly accessible.** It
  is not a licence statement — source-available is not the same as open source
  under an OSI-approved licence. Track the licence separately in the `license`
  column, read from the licence file of the repository: an SPDX identifier from the
  lists in `resources.py`. Leave it empty when there is no licence file, or when
  the repository contradicts itself, and say so in `notes`. There is no `N`.
  - A filled-in copyright line, or another change to the appendix of the Apache
    licence, changes no term: record the licence. A change to the numbered sections
    does, so leave the cell empty.
  - The text of the GPL, LGPL or AGPL does not say whether later versions apply. Use
    `-or-later` only when a notice of the project grants it, and cite that notice in
    `sources`. Otherwise use `-only`.
- **Spotted the same product twice?** The registry certifies a product *and
  software version*, so one platform can appear under several designations.
  A trailing dotted version is stripped automatically; anything else needs an
  entry in `PRODUCT_ALIASES` in `csms.py`. Only merge when the certificates
  clearly describe one platform — a vendor may genuinely ship two CSMS.
- **`pricing` uses one of four values**, with the page in `pricing_url`:
  `Price list` (figures published), `On request` (the page offers the product on
  quote, or sells it without a figure), `Published` (page exists, but it was not
  read or does not say how the product is sold), `Free (self-hosted)`
  (source-available software). The first two mark the product 💲, so use them only
  when the page itself shows that the product is sold. A product with both a free
  self-hosted edition and a paid offer takes the value of the paid offer.
- The hand-authored prose in `docs/csms-methodology.md` quotes a few figures from
  the registry (certificate counts, the share of Korean certificates). Nothing
  regenerates those — re-check them after a `csms.py fetch` that moves the
  numbers.

## Owned and vendored Markdown

The repository holds two kinds of Markdown, and they follow different rules.

- **Owned Markdown** is everything we write: the README, this guide, `docs/`,
  the CSMS pages, the agent and skill files, and our own READMEs inside the
  specification directories (`emi3/`, `nemo/`, `oscp/`, the JSON-schema notes
  under `ocpp/`). It follows the rules in `.markdownlint-cli2.jsonc`, and a
  finding fails CI: run `npx markdownlint-cli2` before you push.
- **Vendored upstream Markdown** is a file copied from a rights holder, such as
  the Open Charge Alliance's `ReadMe.md` under `ocpp/OCPP-2.0/`,
  `ocpp/OCPP-2.0.1/` and `ocpp/OCPP-2.1/`. Its bytes stay verbatim: never
  reformat it, not even to satisfy a linter. Each such file is exempted by its
  exact path in `.markdownlint-cli2.jsonc`, never by a directory glob. The
  exemption covers style only: the file stays in the provenance and licence
  inventory of [`docs/third-party-assets.md`](docs/third-party-assets.md), like
  every other vendored file.

Internal links in every tracked Markdown file, vendored ones included —
relative links, and links into this repository on github.com — are checked by
`tests/test_markdown_links.py`: each must resolve to a tracked file or
directory, with the exact case. A link that only an edit of vendored bytes
could fix is listed as an exact `(file, target)` pair in
`VENDORED_LINK_EXCEPTIONS` there, never by skipping the file.

## Golden rules

- ✅ Never edit between the `GENERATED` markers in `README.md`, `csms.md` or
  `csms-features.md`.
- ✅ Of the data files, only commit `classifications.csv`, `csms.csv` and
  `csms-features.csv` (plus the generated `README.md`, `legacy-projects.md`,
  `csms-certificates.csv`, `csms.md` and `csms-features.md`). A CSMS change also
  commits `data/csms.json` and `data/manifest.json`; a new render of the project
  listing, `data/projects.json` and `data/manifest.json`. The tests fail when
  `data/projects.json` disagrees with `README.md` or `legacy-projects.md`, so
  render them together:
  `python pipeline.py render --readme README.md --export-dir data`.
- ✅ Don't pass `--refresh` if you want to keep manual edits.
- ✅ No source, no value — leave curated CSMS cells empty rather than guessing.
- ✅ An empty cell means *unknown*, never *no*.

Everything in the README outside the `GENERATED` markers is hand-authored and may
be edited directly: `## Specifications`, `## Testing & Conformance`,
`## Open Data & Data APIs` and the other prose sections. So may the prose around
the tables in `csms.md` and `csms-features.md`, and all of
`docs/csms-methodology.md`.
