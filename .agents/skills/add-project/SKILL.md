---
name: add-project
description: >-
  Add a project/tool/repository to the awesome-ev-charging generated listing.
  Use this whenever the user wants to add, list, or feature a GitHub repo in the
  awesome list — including handling an "Add a link" GitHub issue (e.g. "traite
  l'ajout de l'issue #27", "add ocpp-debugkit to the list", "ajoute ce repo à la
  liste"). Covers the full pipeline: make the repo discoverable, ingest → enrich
  → render, pin the requested category if the classifier diverges, commit the
  right files, and close the issue. Do NOT hand-edit README.md between the
  generated markers — always go through this workflow. For a plain periodic
  refresh of the whole listing's metadata (no repo to add/remove), use
  refresh-metadata instead.
---

# Add a project to the awesome-ev-charging list

The published project listing (`## Tools and Resources` in `README.md`, between
`<!-- BEGIN GENERATED PROJECTS -->` / `<!-- END GENERATED PROJECTS -->`) is
**generated** by `pipeline.py`. You never edit it by hand — you change the
pipeline inputs and re-render. This skill walks the full, correct sequence so a
new entry lands in the right section with a clean commit history.

Read `CONTRIBUTING.md`, `AGENTS.md` and `docs/pipeline-architecture.md` for the authoritative
"why" behind each step; this skill is the executable "how".

**Scope check.** This skill is for adding (or removing) a *specific* repo. If the
task is just a periodic metadata refresh of the whole listing — re-run the
pipeline to pick up new stars / dormant status, with no repo to add — use the
`refresh-metadata` skill instead: it handles the cache-vs-TTL decision and lands
a single `chore(data)` commit rather than the source+data split below.

## Inputs to gather first

From the request (often a GitHub issue opened with the "Add a link" template),
extract three things:

- **URL / `owner/repo`** — the GitHub repo to add.
- **Requested category** — as `Main > Sub` (e.g. `OCPP > Misc`). Valid main
  categories and their subcategories live in `CATEGORY_TREE` in `pipeline.py`;
  every main carries a subcategory. Use a listed one, and a new label only when
  none fits — for `Other`, check its closed list and `SUBCATEGORY_ALIASES` first.
- **Description** — a one-line factual summary (the enrich classifier will
  produce its own; the issue's is a sanity check).

If the request is a bare URL, still resolve `owner/repo` and confirm the repo
exists before touching anything:

```bash
gh api repos/<owner>/<repo> --jq '{full_name, description, stars: .stargazers_count, pushed_at, archived, fork: .fork}'
```

If it's archived or a fork, mention that to the user — it may still be added but
will land in the `Dormant` / `To refine` blocks.

## Preconditions

- `mise trust` has been run (mise pins Python 3.11 and auto-activates `.venv`).
- `gh auth token` works — the mise tasks wire it in for GitHub API + the
  GraphQL-only Stars lists. Check with `gh auth token >/dev/null && echo OK`.

## Workflow

### 1. Make the repo discoverable by `ingest`

`ingest` only builds records for repos it can discover. The repo qualifies if
**any** of these is true — check in this order and do the least invasive thing:

- it already matches a `TOPICS` GitHub topic (e.g. tagged `ocpp`), or
- it's in a curated Stars list in `STARRED_LISTS` (`juherr/ev`,
  `mateogreil/ev-mobility`), or
- it's linked somewhere in `README.md`, or
- **default action** — add its `owner/repo` to `ADDITIONAL_REPOS` in
  `pipeline.py`.

When unsure, just add it to `ADDITIONAL_REPOS` — it's idempotent and explicit.

A repo hosted on **Codeberg** goes in `CODEBERG_REPOS` instead: ingest reads
it from Codeberg's API, drops any GitHub mirror of the same name, and promotes
it into the selection, since no GitHub Stars list can hold it. Its README is
read from Codeberg too, so `enrich` classifies it like any other.

A repo can be discovered by several sources at once (the CSV `source` column
shows the `+`-joined provenance); that's fine.

To **remove** instead, add its `full_name` to `EXCLUDED_REPOS` and skip to render.

### 2. Ingest → `repos.csv`

```bash
mise run ingest
```

Confirm the repo is present:

```bash
grep "<owner>/<repo>" repos.csv
```

### 3. Enrich → classifies the new repo, and only it

```bash
python pipeline.py enrich --token "$(gh auth token)" --only <owner>/<repo>
```

Do not run a plain `mise run enrich` here. Between two monthly refreshes,
`ingest` also picks up repos nobody asked for, and repos already in
`classifications.csv` may have a stale classifier signature (their
description, topics or README head changed). A plain `enrich` asks the
classifier about every one of them: each is a billed call, and the extra rows
land in this PR. On 2026-11-26 (#125), adding one repo surfaced 38 new
candidates and 31 drifted signatures: 32 paid calls instead of 1.

`--only` lets only the named repo reach the classifier (repeat it for each repo
the request adds). Every other row that would have been asked is **deferred**:
its cached answer goes to `repos.enriched.csv` as it is and its cache entry
keeps its stale signature, so the monthly `refresh-metadata` run still asks it;
a candidate with no cached answer is left out of `repos.enriched.csv`, so it
does not render. Cached rows with an empty category are deferred too. The
run's summary line counts them (`deferred: N`), and the per-row `⏸️ deferred`
lines name them: report that count in the PR body as left to the next
refresh. `--only` fails when it names a repo absent from `repos.csv`, so a
typo cannot pass for a run that classified nothing.

- Enrichment is **incremental**: it reuses a cached classification while
  the repo's classifier signature (the `signals` column) is unchanged. The
  signature hashes the whole prompt: the repo's GitHub description, its topics
  and the first 4,000 characters of its README (`README_PROMPT_CHARS`), plus
  the taxonomy (`CATEGORY_TREE`) and the classifier instructions
  (`CLASSIFIER_INSTRUCTIONS`). README edits past that cutoff invalidate
  nothing; editing the taxonomy or the instructions invalidates every row.
  **Never pass `--refresh`** here — it ignores the cache and would overwrite
  hand-pinned cells.
- This can take a few minutes (it iterates all repos, fetching READMEs). Run it
  in the background and wait for it to finish rather than polling tightly.

Then check what category the classifier assigned:

```bash
grep "<owner>/<repo>" classifications.csv
```

### 4. Reconcile category with the request

- If the classifier's `Main > Sub` **matches** the requested category → good,
  nothing to do.
- If it **diverges** and the user's requested category is authoritative → pin it
  by editing that repo's `categories` cell in `classifications.csv` (leave
  `pushed_at` and `signals` untouched — `signals` is the cache key), then re-run
  `python pipeline.py enrich --token "$(gh auth token)" --max-llm-calls 0` so
  the edit flows into `repos.enriched.csv`. `--max-llm-calls 0` runs from the
  cache alone and defers the same rows as step 3; a plain `enrich` would pay
  for all of them. A repo can hold several categories separated by `|`.
  Edit only **after** an `enrich` has stamped the row's current signature: if
  any signature input changed since the row was written, the next `enrich`
  re-classifies it and overwrites the hand edit. That includes a change to the
  taxonomy or the classifier instructions, which overwrites **every** hand
  edit at once. The same holds for a hand-edited `description` cell.
- Alternatively, for a robust code-level override that survives `--refresh`, add
  an entry to `CATEGORY_OVERRIDES` in `pipeline.py` (key is the **lowercased**
  `owner/repo`, e.g. `"owner/repo": "Main > Sub"`); this applies at render time
  and needs no enrich.

### 5. Render → inject into README + standalone

```bash
python pipeline.py render --readme README.md --export-dir data
```

Verify the entry landed:

```bash
grep -n "<owner>/<repo>" README.md legacy-projects.md
```

The block a repo lands in (`Selection` vs collapsed `Dormant` / `To refine`) is
decided by a promotion score (star lists / contributor status), not by you — so
a low-star repo showing up under `To refine` is expected, not a bug.

### 6. Review the diff — only the new repo is classified

With `--only`, no other repo is re-classified, so the classification diff is
the new repo alone:

```bash
git --no-pager diff -U0 classifications.csv
```

It shows the new row, plus a `pushed_at` update on rows whose cached answer was
reused (the column records the repo's last push). Any other row whose
`categories` or `description` changed means a step ran without `--only` or
`--max-llm-calls 0`: stop and find out which before committing.

`README.md`, `legacy-projects.md` and `data/projects.json` can still move for
other repos, from metadata alone: stars, forks and dormancy are re-read for
every repo whose cached GitHub response has expired (24h `CACHE_TTL`), and a
repo can change block (`Selection` / `Dormant` / `To refine`) with them. That
costs no classifier call. Mention it in the commit body; it is not a reason to
re-classify anything.

### 7. Commit

Commit only the meaningful files. **Generated artifacts `repos.csv`,
`repos.enriched.csv`, `cache_github/`, `list.txt` are git-ignored — never commit
them.** Split into two commits so the issue's actual source change is traceable
and the data refresh is separate. The first commit only exists when you actually
edited `pipeline.py` — a repo discovered through `TOPICS`, a `STARRED_LISTS`
entry or a README link needs no source change, so go straight to the second:

```bash
# 1) the source change for the issue — skip if pipeline.py is unchanged
git add pipeline.py
git commit -m "feat(data): add <repo> to ADDITIONAL_REPOS

Requested in issue #<N>. <one-line description>. Classified as <Main > Sub>.

Closes #<N>"

# 2) the regenerated listing (the new repo, plus metadata drift)
git add classifications.csv README.md legacy-projects.md \
  data/projects.json data/manifest.json
git commit -m "chore(data): add <repo> to the project listing

Re-ran enrich --only <repo> + render. Injects <repo> (<Main > Sub>).
N rows were deferred to the next refresh-metadata run; stars and
forks moved for the repos whose cached GitHub data had expired."
```

Conventions to honor:

- **Conventional Commits**, in **English**.
- **No AI attribution** in commit messages — no `Co-Authored-By:` trailer
  naming an assistant, and no mention of one in the body, whichever assistant
  you are. This is a standing preference for this user.
- If the change is only the code override path (no data refresh), one `feat`
  commit on `pipeline.py` + `README.md` is enough.

### 8. Close the issue

`Closes #<N>` in the commit auto-closes it on push to the default branch. If you
only committed locally or want to comment, do it explicitly:

```bash
gh issue close <N> --repo juherr/awesome-ev-charging \
  --comment "Added — see <commit sha>. It now appears under <Main > Sub>."
```

Ask the user before pushing/closing if they haven't clearly authorized it —
outward-facing actions need confirmation.

## Golden rules

- ✅ Never edit `README.md` between the `GENERATED` markers by hand.
- ✅ Only commit `classifications.csv`, `README.md`,
  `legacy-projects.md`, `data/projects.json`, `data/manifest.json`, and (if
  changed) `pipeline.py`.
- ✅ Never pass `--refresh` when you want to keep hand-pinned classifications.
- ✅ Every `enrich` in this workflow carries `--only` or `--max-llm-calls 0`.
- ✅ No AI/assistant references in commit messages.
