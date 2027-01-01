# External-list discovery

`discovery.py` reads other community lists (forks of this list, other awesome
lists), compares every resource they link with the catalogue, and writes a
Markdown review report. `AGENTS.md` keeps the summary and the command; this
page holds the rules.

## What it does and does not do

It does:

- fetch each configured source and extract the GitHub repositories and the
  other http(s) URLs it links;
- resolve each repository through the GitHub API, so a renamed or transferred
  repository is compared under its current name;
- give each candidate one status against the catalogue, and keep which sources
  link it;
- look up every repository the README lists by hand, linked by a source or not,
  and report those renamed or deleted;
- with `--check-pages`, open every page the curated CSVs cite, and report those
  that are gone or moved (see [Cited pages](#cited-pages));
- write one report, the same bytes for the same inputs;
- with `--issue-body` and `--workflow-url`, also write the body of the rolling
  issue (see [Workflow and artifact](#workflow-and-artifact)).

It never writes curated data: not `classifications.csv`, `README.md`,
`legacy-projects.md`, the CSMS files nor `data/`. Its only outputs are the
report, the issue body when asked for, and the disposable `cache_github/`.
The weekly workflow opens or edits one issue with that body, and nothing
else: no commit, no pull request, no comment. Nothing it finds reaches the
catalogue without a review, through the usual workflows below.

Like `csms.py`, it is a separate script that imports `pipeline` for the HTTP
cache, the README fetch and the README scan. Do not fold it into
`pipeline.py`.

## Running it

```bash
mise run discover   # writes discovery-report.md (git-ignored)
python discovery.py --sources discovery-sources.toml --report <path> [--token T]
#   [--check-pages]: also check the pages of the curated CSVs (a few minutes)
#   [--issue-body <path> --workflow-url <url>]: also write the issue body
```

Run it from the repository root: it reads the catalogue files from the current
directory. Without `--token`, GitHub's unauthenticated rate limit applies, and
every source repository costs two API requests (its README and its lookup) and
every linked or hand-listed repository one (cached for the usual TTL in `cache_github/`).

| Exit code | Meaning |
| --- | --- |
| 0 | Report written, at least one source read |
| 1 | Every source failed; the report is still written and lists the failures |
| 2 | Configuration error: invalid `--sources` file, or a catalogue file missing (not run from the repository root) |

## Sources

`discovery-sources.toml` holds one `[[sources]]` table per list. Adding a
source is an edit of that file, with no code change:

```toml
[[sources]]
name = "andreibesleaga/awesome-ev-charging"   # unique, shown in the report
repo = "andreibesleaga/awesome-ev-charging"   # a GitHub repository: its README

[[sources]]
name = "some-list"
url = "https://example.org/list.md"           # or a raw Markdown file
```

Each table takes a non-empty, unique `name` and exactly one of `repo`
(`owner/name`) or `url` (`http(s)://`); any other key is an error. A `name`
may hold only letters, digits, `_`, `.`, `/`, `-` and spaces, since it is
printed in a table and in code spans of the report. A `repo` source is read
through the GitHub API with the token; a `url` source is fetched without any
authentication header, whatever its host, bypassing the HTTP cache and with a
30-second timeout (`URL_TIMEOUT`).

A source that cannot be read is listed under "Failed sources" and the run goes
on with the others:

- `not found` — the repository or its README is gone, or the URL answers 404
  or 200 with an empty body;
- `fetch failed` — rate limit, server error, timeout or network failure.

A failed source never reads as a list that links nothing.

## Extraction

- **GitHub repositories**: the same rules as the README scan of `ingest`
  (`pipeline.repo_names_from_text`): a `/tree/...` or `/blob/...` link folds
  to its repository, non-repository paths are skipped, `.git` is stripped.
  Images, gists (`gist.github.com`) and uploads (`github.com/user-attachments`)
  are skipped too: they are not repositories.
- **Other URLs**: every http(s) link that is not on GitHub (`github.com`, its
  asset and `githubusercontent.com` hosts), skipping images and badge hosts
  (`BADGE_HOSTS`). A URL is normalized before comparison: scheme and host in
  lower case, fragment dropped, tracking parameters dropped (`utm_*`,
  `fbclid`, `gclid`, `mc_cid`, `mc_eid`, `ref`, `ref_src`), the remaining
  parameters sorted, one trailing `/` and the punctuation Markdown leaves
  after a link (`).,;`) stripped. `www.` is kept.

Candidates are deduplicated across sources, case-insensitively, and each
keeps the sorted list of the sources that link it, plus the source line that
links it (the list's own words about it).

## Statuses

The catalogue is, for repositories: the keys of `classifications.csv`, the
repositories linked in `README.md`, `legacy-projects.md` and `csms.md`,
`ADDITIONAL_REPOS`, `CODEBERG_REPOS` and `HAND_LISTED_REPOS`. For other URLs: every URL in those
three Markdown files, plus the Codeberg page of each `CODEBERG_REPOS` entry.

Each linked repository is looked up (`GET /repos/{owner}/{name}`), which
follows renames and transfers. Names that resolve to the same repository merge
into one candidate, keeping all the linked names (aliases) and all the
sources. The first matching rule gives the status:

1. **excluded** — an alias or the current name is in `EXCLUDED_REPOS`
   (reason `EXCLUDED_REPOS`), is a configured source repository under its
   configured or current name (`discovery source`: a list never recommends
   itself; a failed lookup of the source keeps only the configured name), or
   has a deprecated classification (`deprecated`).
2. **unavailable** — the lookup answered 404 (`not found`, or `not found
   (tracked)` when an alias is in the catalogue), or failed otherwise (rate
   limit, server error, network) for a name the catalogue does not hold
   (`lookup failed`).
3. **existing** — the catalogue holds the repository under the same name: the
   current name is tracked and every alias equals it, or the lookup failed
   transiently but an alias is tracked.
4. **changed** — the catalogue holds it under another name. Either the current
   name is tracked and the source links an old name (stale in the `source`),
   or an alias is tracked under a name the repository no longer has (stale in
   the `catalogue`). The catalogue can also be stale when the source links
   only the current name: a repository that would be `new` has its related
   tracked names (same short name, another owner) looked up too, and one that
   resolves to it makes it `changed`, stale in the `catalogue`. This only
   catches a rename or transfer that keeps the short name, except for the
   [hand-listed repositories](#hand-listed-repositories), all looked up anyway;
   a related name
   whose lookup fails leaves the repository `new`, with that name listed as
   related.
5. **new** — anything else.

Other URLs are `existing` when their normalized form is in the catalogue,
`new` otherwise.

## Hand-listed repositories

`HAND_LISTED_REPOS` in `pipeline.py` names the repositories a hand-authored
section of `README.md` lists, and includes every `repo` of `resources.csv`
(correct those in that file). `ingest` skips them, so nothing else would notice
that one moved. Each run looks them all up, even when no source links them, and
reports a name that:

- resolves to another one (`now <owner/name>`): GitHub redirects the old link
  only until another repository takes the old name. `ingest` skips the new name
  too, so the repository is not listed twice in the meantime;
- is gone or private (`not found`);
- could not be checked in this run (`lookup failed`).

`now <owner/name>` is where the name redirected when the run looked it up, not
proof of identity: the repository may have moved again since, and its name may
belong to another project. Before editing the README and `HAND_LISTED_REPOS`,
above all from an older report:

1. Open the current README link and note where it redirects now. If that is not
   the reported name, use the current one or re-run the report.
2. Check that the destination is still the listed project: its owner, its
   description and content, and its history.
3. If in doubt, leave the entry as it is and look for an announcement of the
   move by the project.

A change of case alone is not reported. A hand-listed repository that a source
links also gets a status by the rules above, like any other tracked one.

## Cited pages

With `--check-pages`, `pages.py` opens each address of `resources.csv` (`url`,
`docs_url`, `pricing_url`, `sources`), `csms.csv` (`website`, `api_docs`,
`pricing_url`, `changelog`, `sources`) and `csms-features.csv` (`source_url`).
The weekly workflow passes the flag; `mise run discover` does not. Nothing edits
the CSV files: each finding is a page to read.

| Outcome | When | Where it goes |
| --- | --- | --- |
| Gone | 404 or 410, or a host name that does not exist, twice in a row | The report |
| Moved | A permanent redirect (301, 308) to another address, or any redirect of an inner page to a home page | The report |
| Uncertain | A refusal (403, 429), a timeout, a TLS or a server error, too many redirects, a redirect to an address that is not http(s) | The job log only |

Many of these sites refuse automated reading, so an uncertain page says nothing.
It also changes from one week to the next, which would edit the rolling issue for
no reason. A change of scheme, `www.` or trailing slash is not a move. A site that
answers 200 with a "not found" text is not detected.

The section also lists the active rows of `resources.csv` whose `checked_at` is
more than a year old, missing, not a `YYYY-MM-DD` date, or in the future.
`csms.csv` has no such date.

The check never costs the report: after ten minutes it opens no other page and the
section says that it is incomplete, and if it fails the section says so. The job log
gives its duration.

## Report

The report has no timestamp and sorts everything (statuses in a fixed order,
then names case-insensitively), so two runs on the same inputs give the same
bytes and a re-run adds nothing to review. Sections:

- **Summary**: counts per status for repositories and other URLs, then per
  source.
- **Coverage across lists**, when at least two sources were read: per source, how
  many candidates it links and how many no other list does, then the candidates to
  review that several lists link, the most linked first. Being in several lists is a
  hint to review it first, not a reason to add it.
- **Failed sources**: name and reason.
- **Hand-listed repositories to check**: name and problem (see above).
- **Cited pages to check**, with `--check-pages` only: each page that is gone or
  moved, with the cells that hold it, then the rows of `resources.csv` to
  read again.
- **New**: per repository, its canonical link, sources, description, archived
  flag, last push, licence (SPDX id), related tracked projects (tracked
  repositories with the same name under another owner, a possible duplicate)
  and the line of each source that links it. A value GitHub does not give is
  left blank: blank means unknown, never "no". New other URLs follow, with
  their sources.
- **Changed**: `old -> new`, with the stale side.
- **Unavailable** and **Excluded**: name, reason and sources.
- **Existing**: counts only.

## Workflow and artifact

`.github/workflows/discovery.yml` runs every Monday at 06:00 UTC and on
`workflow_dispatch`. It appends the report to the job summary, uploads it as
the `discovery-report` artifact, and keeps one rolling issue up to date. These
steps also run when every source failed, so the failures can be read while the
job ends red. It opens no pull request.

The rolling issue is the open issue labelled `discovery-report` (the oldest
one if there are several). The workflow creates the label when it is missing,
and the issue when none is open, titled « Discovery report: candidates from
external lists ». Its body, written by `discovery.py --issue-body <path>
--workflow-url <url>`, is a hidden `<!-- discovery-report -->` marker, a link
to the workflow (each run's `discovery-report` artifact holds the full
report), then the report. Nothing in it is specific to a run, so an unchanged
report gives an unchanged body. When the report is longer than GitHub's
65,536 characters, the body keeps the summary, then the `Failed sources`,
`Hand-listed repositories to check`, `Cited pages to check`, `Coverage across
lists` (its first 50 shared candidates), `New`, `Changed` and `Unavailable`
sections, whole while they fit, cut on a line boundary otherwise, and ends with
a line pointing at the workflow's artifacts for the full report.

The issue is created once, then its body is edited only when it differs from
the new one; the workflow never comments, closes or reopens it. Closing it is
how a reviewer marks the report as handled: the next run opens a new one.
Mentions and issue references in external metadata (a repository description,
say) are neutralised with a zero-width space: after `@`, `#` and the `GH` of
`GH-1`, and before the number of an issue, pull request or discussion URL. So
the bot pings no one and links no other issue. The job's token holds
`contents: read` and `issues: write`, nothing more.

## Acting on the report

| Status | What to do |
| --- | --- |
| `new` repository | Review it; to list it, follow the `add-project` skill (`.claude/skills/` or `.agents/skills/`) |
| `new` URL | Decide whether it belongs in the hand-authored prose of `README.md`, and add it there by hand |
| `changed`, stale in the `catalogue` | Update the old name where the catalogue holds it (`ADDITIONAL_REPOS`, a README link, ...) and re-run the pipeline |
| `changed`, stale in the `source` | Nothing to do here: the catalogue is current |
| `unavailable`, `not found (tracked)` | Check the catalogue entry: the repository is gone or private; drop or replace it |
| `unavailable`, `not found` or `lookup failed` | Nothing to add; re-run later for `lookup failed` |
| `excluded` | Nothing to do: the earlier decision stands |
| `existing` | Nothing to do |
| Hand-listed, `now <owner/name>` | [Check the destination again](#hand-listed-repositories), then update the README link and `HAND_LISTED_REPOS` to its current name |
| Hand-listed, `not found` | Replace or remove the README entry, and update `HAND_LISTED_REPOS` |
| Hand-listed, `lookup failed` | Nothing to do now; check again at the next run |
| Cited page, `Gone` | Look for the new address or another source. Without one, in `resources.csv` and `csms.csv`, empty the cells it supports, or set `status` to `discontinued` if the resource or the product is gone; in `csms-features.csv`, delete the row, which cannot stay without a source |
| Cited page, `Moved` | Read the new page. If it still supports the cells, replace the address, and update `checked_at` in `resources.csv` |
| Row not checked for a year | Read its sources again, then update `checked_at` |
| Failed source | Check the entry of `discovery-sources.toml`; remove a source that is gone for good |

## Deviations from issue #120

- The rolling issue came later, with #126 (see
  [Workflow and artifact](#workflow-and-artifact)).
- No suggested category for a new candidate: the classifier runs when the
  candidate is added through `add-project`. Tracked in #140.
- The comparison across several lists came with the second source, in #139.
