---
name: refresh-metadata
description: >-
  Refresh the awesome-ev-charging project listing's metadata (stars, forks,
  pushed_at, dormant/archived signals) and re-render it into README.md — the
  periodic maintenance pass, with no new repo to add and no issue to close. Use
  this whenever the user wants to "refresh the metadata", "update the stars",
  "re-run the pipeline", "mets à jour la liste / les métadonnées", "rafraîchis
  le README", or otherwise bring the generated listing up to date with GitHub.
  Handles the cache-vs-TTL decision (whether to clear cache_github/ before
  re-fetching) that a plain re-run gets wrong. For ADDING or REMOVING a specific
  repo, use add-project instead. Never hand-edit README.md between the generated
  markers.
---

# Refresh the awesome-ev-charging listing metadata

The published project listing (`## Tools and Resources` in `README.md`, between
`<!-- BEGIN GENERATED PROJECTS -->` / `<!-- END GENERATED PROJECTS -->`) is
**generated** from `repos.enriched.csv` by `pipeline.py`. Over time the upstream
GitHub numbers drift — repos gain stars, get archived, or cross the
`DORMANT_DAYS` threshold — so the listing needs a periodic refresh. This skill
is that maintenance pass: re-fetch GitHub, re-classify only what changed, and
re-render, in the correct order with one clean commit.

This is **not** `add-project`. There is no repo to make discoverable, no
category to pin, no issue to close. If the goal is to add or remove one specific
repo, use `add-project` instead — it handles the discovery + reconciliation
steps this skill deliberately skips.

Read `AGENTS.md` and `docs/pipeline-architecture.md` for the authoritative "why" behind the
pipeline; this skill is the executable "how" for the refresh case.

## Preconditions

- `mise trust` has been run (mise pins Python 3.11 and auto-activates `.venv`).
- `gh auth token` works — the mise tasks wire it in for the GitHub API and the
  GraphQL-only Stars lists (`STARRED_LISTS`), which are **skipped when
  unauthenticated**. Check with `gh auth token >/dev/null && echo OK`.

## The cache decision (do this first — it's the whole point)

Nearly every GitHub read goes through a filesystem cache in `cache_github/` with
a **24h TTL** (`CACHE_TTL` in `pipeline.py`). This is the step a naive re-run
gets wrong: if the cache is fresh, `ingest` reads it and the metadata **does not
change** — you'd just re-derive identical docs. Two reads bypass the cache and
hit the API on every run (`get_starred_repos_for_user`, and the search
pagination), so a fresh cache makes the run cheap and the rendered signals
stable — it does not guarantee a byte-identical ingest.

So decide based on **why** you're refreshing:

- **You want fresh GitHub numbers** (stars, `pushed_at`, newly-archived repos) —
  the cache must be older than the data you want, or cleared. Check its age:

  ```bash
  find cache_github -type f -printf '%T@\n' 2>/dev/null | sort -rn | head -1 \
    | awk -v now="$(date +%s)" '{ printf "newest cache file: %.1fh old (TTL 24h)\n", (now-$1)/3600 }'
  ```

  If the newest file is **< 24h old** and you need genuinely fresh numbers,
  clear the cache before ingesting:

  ```bash
  rm -rf cache_github/
  ```

  If it's already **> 24h old**, the TTL has expired — `ingest` will re-fetch on
  its own, no need to clear.

- **You only need to re-derive the docs** from CSVs you (or a prior run) already
  produced — e.g. after tweaking render logic — then **do not touch the cache**
  and you can skip straight to render (Step 3). Hand-editing
  `classifications.csv` is *not* one of those cases: `render` reads
  `repos.enriched.csv`, not the classification cache, so keep the cache and
  re-run `python pipeline.py enrich --token "$(gh auth token)" --max-llm-calls 0`
  to carry the edit through from the cache alone, then render.

**Don't clear a fresh cache reflexively.** Clearing forces ~900 API calls and a
longer run; only do it when you actually want newer-than-cache data. When in
doubt, tell the user the cache age and let them choose.

## Workflow

### 1. Ingest → `repos.csv`

Re-collects candidates from all four discovery sources and rebuilds every record
(so `stars`, `pushed_at`, `dormant`, etc. reflect current GitHub — or the cache,
per the decision above).

```bash
mise run ingest
```

### 2. Enrich → `repos.enriched.csv`

**Estimate the paid calls first** when the run may be large: the first
refresh after a long pause, or one after a taxonomy edit. A cache-only run
against throwaway copies counts them without paying for any:

```bash
est=$(mktemp -d)
cp classifications.csv "$est/"
python pipeline.py enrich --token "$(gh auth token)" --max-llm-calls 0 \
  --cache "$est/classifications.csv" --out "$est/repos.enriched.csv"
```

Its `deferred: N` summary count is the number of rows the real run would
send to the classifier: an upper bound, since a row with no README,
description or topics is counted but answered without a call. Add the
`--restamp` and `--reask-category` arguments you plan to use, so the estimate
matches the real run. The copies keep the real `classifications.csv` untouched:
even a cache-only run rewrites the `pushed_at` of the rows it reuses. Tell the
user the count before a large run, then:

```bash
mise run enrich
```

- Enrichment is **incremental**: it reuses a cached classification while
  the repo's classifier signature (the `signals` column) is unchanged. The
  signature hashes the whole prompt: the repo's GitHub description, its topics
  and the first 4,000 characters of its README (`README_PROMPT_CHARS`), plus
  the taxonomy (`CATEGORY_TREE`) and the classifier instructions
  (`CLASSIFIER_INSTRUCTIONS`). README edits past that cutoff invalidate
  nothing; editing the taxonomy or the instructions invalidates every row.
  While it is unchanged, only repos whose prompt-visible README, description or topics
  changed since the last run pay the LLM cost; a code-only push costs nothing.
  A metadata refresh therefore re-classifies **few** repos, not all — unless
  the taxonomy or the instructions changed, which re-classifies the whole
  listing and overwrites every hand-pinned cell.
- **After an edit to `CATEGORY_TREE` or `CLASSIFIER_INSTRUCTIONS`**, run
  `python pipeline.py enrich --token "$(gh auth token)" --restamp` instead,
  adding one `--reask-category 'Main > Sub'` per catch-all bucket the edit
  split (e.g. `'OCPP > Misc'`). Every other stale answer is kept and stamped
  as current; only those buckets, minus repos pinned in `CATEGORY_OVERRIDES`,
  are asked again. To let Copilot do it in CI instead, run the
  `refresh-metadata` workflow by hand with `restamp` ticked and the buckets in
  `reask_categories`, `;`-separated. The workflow checks out `main` whatever
  branch it is fired from, so merge the prompt edit and the plain run's cache
  into `main` first, or it restamps against the old prompt.
  Run a plain `enrich` **before** the prompt edit and commit its cache: the
  signature cannot tell a prompt edit from a repo edit, so `--restamp` would
  also adopt answers made stale by a changed README, description or topics.
  Its summary must read `failed: 0` and `README unreadable: 0`: a repo that
  failed either way keeps its stale entry, which `--restamp` would adopt too.
  Re-run `enrich` until both counts are zero. Then edit the prompt and
  restamp at once, from the same `repos.csv` (no `ingest` in between) and
  without clearing `cache_github/`: `enrich` takes the description and topics
  from that CSV and the README from a cache entry kept for one day
  (`CACHE_TTL`), so both runs read the same inputs and only the prompt is
  stale. A README whose cache entry expires in between is fetched again. The
  workflow re-runs `ingest` and fetches every README afresh, so in CI a repo
  edited since the committed plain run has its stale answer adopted: restamp
  locally when that matters.
  When the edit affects a few repos rather than a bucket, such as a rule on
  description wording, first run `enrich` with `--only owner/repo` for each of
  them, without `--restamp`: they are asked the new prompt and stamped. Then
  run `enrich --restamp`, which reuses those answers and adopts the others.
  Add `--max-llm-calls 0` to it to leave new candidates to the next refresh.
  The restamp's own summary must read `failed: 0` too: a re-asked repo whose
  call failed keeps its old bucket, and `enrich` still exits 0 when another
  call succeeded. Re-run the same restamp command, same `--reask-category`
  arguments, until it does, and only then render.
- **Never pass `--refresh`** — it re-classifies everything and would blow away
  any hand-pinned `classifications.csv` cells. There is no repo-scoped form of
  it: the only reason to accept a full re-classification is to clear an empty
  classification a transient failure left behind.
- This iterates all repos fetching READMEs and can take a few minutes. Run it in
  the background and wait for it to finish rather than polling tightly.

### 3. Render → inject into README + standalone

```bash
python pipeline.py render --readme README.md --export-dir data
```

This replaces the text between the `GENERATED` markers in `README.md` and also
rewrites the standalone `legacy-projects.md`. It aborts if the
markers are missing or out of order.

### 4. Review the diff — expect broad drift

A refresh is *expected* to touch many rows: any repo whose classifier signature
changed gets re-classified, and star/dormant changes reshuffle which block
(`Selection` / collapsed `Dormant` / collapsed `To refine`) a repo lands in. So
a large diff is normal, not a bug. Sanity-check that nothing regressed to an
empty category unexpectedly and that the block moves look plausible:

```bash
git --no-pager diff --stat
git --no-pager diff classifications.csv | grep -E '^\+' | grep -iE ',$|,\s*$' # rows that lost their category
```

If a repo unexpectedly went dormant or lost its classification, investigate
before committing rather than baking a regression into the listing.

### 5. Commit — one `chore(data)` commit

Unlike `add-project`, there's no source change to split out — a pure refresh
touches only generated, committed artifacts. **The regenerable artifacts
`repos.csv`, `repos.enriched.csv`, `cache_github/`, `list.txt` are git-ignored —
never commit them.** Commit only the durable, published files:

```bash
git add classifications.csv README.md legacy-projects.md \
  data/projects.json data/manifest.json
git commit -m "chore(data): refresh project listing

Re-ran ingest + enrich + render. Refreshes N repos whose upstream metadata
(stars, pushed_at, dormant/archived) changed since the last run."
```

Fill in `N` from the diff. If the refresh also pulled in `pipeline.py` changes
(e.g. you cleared cache *and* bumped a curation constant), that's really an
`add-project`-shaped change — commit the code separately.

Conventions to honor:

- **Conventional Commits**, in **English**.
- **No AI attribution** — no `Co-Authored-By:` trailer naming an assistant, and
  no mention of one in the body, whichever assistant you are. Standing
  preference for this user.

### 6. Push only if authorized

Pushing to the default branch republishes the awesome list. Ask the user before
pushing if they haven't clearly authorized it — outward-facing actions need
confirmation.

## Golden rules

- ✅ Decide the cache question *first* — a fresh cache means "no real refresh".
- ✅ Never edit `README.md` between the `GENERATED` markers by hand.
- ✅ Never pass `--refresh` to `enrich` during a routine refresh — it destroys
  hand-pinned classifications.
- ✅ Only commit `classifications.csv`, `README.md`,
  `legacy-projects.md`, `data/projects.json`, `data/manifest.json` (+
  `pipeline.py` if you changed a constant).
- ✅ No AI/assistant references in commit messages.
