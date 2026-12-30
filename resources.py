"""Curated resources that the GitHub pipeline cannot discover.

`resources.csv` holds them: hosted test tools, official programmes, datasets and
data APIs. Its `project` rows are different: they only add verified facts to a
repository of the generated listing. The file is hand-edited, and no script ever writes it. This module reads
it, refuses a row that breaks the contract, and renders the README blocks.

It imports nothing from `pipeline.py`, which imports it: the taxonomy is passed
in. Run it with `python pipeline.py resources --readme README.md`.
"""

import csv
import os
import re
from datetime import date

RESOURCES_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "resources.csv")

FIELDS = [
  "id", "name", "url", "docs_url", "repo", "kind", "categories", "description",
  "source_model", "code_license", "data_license", "pricing", "pricing_url",
  "deployment", "status", "sources", "checked_at",
]
REQUIRED = ["id", "name", "url", "kind", "categories", "description", "status",
            "sources", "checked_at"]
# The controlled vocabularies. An empty cell is allowed wherever the column is
# not in REQUIRED, and always means unknown, never "no".
VOCABULARY = {
  "kind": ["tool", "certification", "dataset", "api", "roaming_hub", "project"],
  "source_model": ["open_source", "source_available", "closed_source"],
  "pricing": ["free", "freemium", "paid"],
  "deployment": ["hosted", "self_hosted", "local"],
  "status": ["active", "discontinued"],
}
# A `project` row is not an entry: the listing already has its name, link, text and
# categories, and its activity comes from the repository. Typing them again would
# make two sources for one fact.
PROJECT = "project"
PROJECT_REQUIRED = ["id", "repo", "kind", "sources", "checked_at"]
PROJECT_EMPTY = ["name", "url", "categories", "description", "status"]
# The prices behind the commercial marker, which is derived and never typed.
COMMERCIAL = {"freemium", "paid"}
COMMERCIAL_MARK = "💲"
MULTIPLE = {"deployment"}  # `|`-separated, like `categories` and `sources`
URL_FIELDS = ["url", "docs_url", "pricing_url"]

# A closed subset of https://spdx.org/licenses/, so that a mistyped or invented
# identifier is refused offline. Add one here when a resource needs it, after
# checking its spelling and its "OSI Approved" column on that page.
OSI_LICENSES = {
  "0BSD", "AGPL-3.0-only", "AGPL-3.0-or-later", "Apache-2.0", "BSD-2-Clause",
  "BSD-3-Clause", "BSL-1.0", "EPL-2.0", "EUPL-1.2", "GPL-2.0-only",
  "GPL-2.0-or-later", "GPL-3.0-only", "GPL-3.0-or-later", "ISC", "LGPL-2.1-only",
  "LGPL-2.1-or-later", "LGPL-3.0-only", "LGPL-3.0-or-later", "MIT", "MPL-2.0",
  "Unlicense",
}
OTHER_LICENSES = {
  "BUSL-1.1", "CC-BY-4.0", "CC-BY-NC-4.0", "CC-BY-SA-4.0", "CC0-1.0",
  "DL-DE-BY-2.0", "DL-DE-ZERO-2.0", "Elastic-2.0", "ODC-By-1.0", "ODbL-1.0",
  "CDLA-Permissive-2.0", "OGL-UK-3.0", "PDDL-1.0", "PolyForm-Noncommercial-1.0.0",
  "SSPL-1.0", "etalab-2.0",
}
# Not a licence but a sentinel: the terms were read, and they restrict use, modification
# or redistribution. A custom licence that allows all three has no identifier: leave empty.
PROPRIETARY = "proprietary"
LICENSES = OSI_LICENSES | OTHER_LICENSES | {PROPRIETARY}

# The README block of each kind, `project` apart: `<!-- BEGIN GENERATED RESOURCES: tool -->`.
MARKER_BEGIN = "<!-- BEGIN GENERATED RESOURCES: {} -->"
MARKER_END = "<!-- END GENERATED RESOURCES: {} -->"

_ID = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
_REPO = re.compile(r"[\w.-]+/[\w.-]+")
# Without the characters that would end a Markdown link or open an HTML tag: a URL
# that needs one carries it percent-encoded.
_URL = re.compile(r"https?://[^\s|()<>\[\]\\\"`]+")
_LINK = re.compile(r"\[([^\[\]]+)\]\((" + _URL.pattern + r")\)")
_MARKUP = re.compile(r"[\[\]<>`\\\r\n]")
# Not in _MARKUP, because `charge_point` is no emphasis.
_EMPHASIS = re.compile(r"\*|(?<!\w)_|_(?!\w)")
_GITHUB = re.compile(r"https?://(?:www\.)?github\.com/([^/#?]+/[^/#?]+)", re.IGNORECASE)


def split(value):
  """The items of a `|`-separated cell."""
  return [part.strip() for part in (value or "").split("|") if part.strip()]


def _read(path):
  with open(path, "r", encoding="utf-8", newline="") as f:
    reader = csv.DictReader(f)
    return reader.fieldnames, list(reader)


def listed_repos(path=RESOURCES_PATH):
  """The repositories of the rows, which the generated project listing must skip.

  Read without validation: `pipeline.py` needs it at import, and a bad cell must
  not break the commands that have nothing to do with this file.
  """
  return {row["repo"].strip() for row in _read(path)[1]
          if (row.get("repo") or "").strip() and row.get("kind") != PROJECT}


def is_commercial(row):
  """Access to the listed use, or to a real part of it, is sold.

  False covers an unknown price as well as a free one: it is no promise.
  """
  return row.get("pricing") in COMMERCIAL


def _row_problems(row, category_tree):
  is_project = row["kind"] == PROJECT
  problems = [f"{field} is empty" for field in (PROJECT_REQUIRED if is_project else REQUIRED)
              if not row[field]]
  if is_project:
    problems += [f"{field}: must stay empty on a project row, the listing has it"
                 for field in PROJECT_EMPTY if row[field]]
  for field, allowed in VOCABULARY.items():
    values = split(row[field]) if field in MULTIPLE else [row[field]] if row[field] else []
    problems += [f"{field}: {value!r} is not one of {', '.join(allowed)}"
                 for value in values if value not in allowed]
  if row["id"] and not _ID.fullmatch(row["id"]):
    problems.append(f"id: {row['id']!r} is not a lowercase slug")
  if row["repo"] and not _REPO.fullmatch(row["repo"]):
    problems.append(f"repo: {row['repo']!r} is not owner/repo")
  # `repo` says that the entry *is* the repository. A hosted service and the code
  # behind it are two entries, so the code goes in `sources` instead.
  linked = _GITHUB.match(row["url"])
  if not is_project and (linked[1].lower() if linked else "") != row["repo"].lower():
    problems.append("repo: must name the GitHub repository that url links, and only that one")
  if row["repo"] and row["kind"] == "tool":
    problems.append("a tool with a repository belongs to the generated project listing: "
                    "use kind project to add facts to it")
  # The export schema refuses an empty list, and a repeated item.
  for field in sorted(MULTIPLE | {"categories", "sources"}):
    items = split(row[field])
    if row[field] and not items:
      problems.append(f"{field}: holds no item")
    if len(set(items)) < len(items):
      problems.append(f"{field}: repeats an item")
  for label in split(row["categories"]):
    main, _, sub = map(str.strip, label.partition(">"))
    if sub not in category_tree.get(main, []):
      problems.append(f"categories: {label!r} is not in CATEGORY_TREE")
  urls = [(field, row[field]) for field in URL_FIELDS if row[field]]
  urls += [("sources", source) for source in split(row["sources"])]
  problems += [f"{field}: {url!r} is not a URL" for field, url in urls if not _URL.fullmatch(url)]
  # Both land in the README as Markdown. Only a description may hold links.
  for field, text in (("name", row["name"]),
                      ("description", _LINK.sub(r"\1", row["description"]))):
    if _MARKUP.search(text):
      problems.append(f"{field}: holds a line break, a broken link or one of [ ] < > ` \\")
  if _EMPHASIS.search(_LINK.sub(r"\1", row["description"])):
    problems.append("description: holds Markdown emphasis, and the export is plain text")
  problems += [f"{field}: {row[field]!r} is not in LICENSES (resources.py)"
               for field in ("code_license", "data_license")
               if row[field] and row[field] not in LICENSES]
  if row["source_model"] == "open_source" and row["code_license"] not in OSI_LICENSES:
    problems.append("source_model: open_source needs an OSI-approved code_license")
  if row["source_model"] == "source_available" and row["code_license"] in OSI_LICENSES:
    problems.append(f"source_model: {row['code_license']} is OSI-approved, so open_source")
  if row["pricing"] in COMMERCIAL and not row["pricing_url"]:
    problems.append(f"pricing: {row['pricing']} needs a pricing_url")
  if row["checked_at"]:
    try:
      valid = date.fromisoformat(row["checked_at"]).isoformat() == row["checked_at"]
    except ValueError:
      valid = False
    if not valid:
      problems.append(f"checked_at: {row['checked_at']!r} is not a YYYY-MM-DD date")
  return problems


def load(category_tree, path=RESOURCES_PATH):
  """The validated rows, in file order. Exits with every problem found."""
  fields, rows = _read(path)
  if fields != FIELDS:
    raise SystemExit(f"❌ {path}: expected the columns {', '.join(FIELDS)}")
  problems = []
  seen = {}
  for number, row in enumerate(rows, start=1):
    where = f"row {number} ({row['id'] or 'no id'})"
    if None in row or None in row.values():
      problems.append(f"{where}: wrong number of cells")
      continue
    problems += [f"{where}: {problem}" for problem in _row_problems(row, category_tree)]
    for field in ("id", "url", "repo"):
      key = (field, row[field].rstrip("/").lower())
      if key[1] and key in seen:
        problems.append(f"{where}: same {field} as {seen[key]}")
      seen.setdefault(key, where)
  ids = [row["id"] for row in rows]
  if ids != sorted(ids):
    problems.append("rows are not sorted by id")
  if problems:
    raise SystemExit(f"❌ {path}:\n" + "\n".join(f"  {problem}" for problem in problems))
  return rows


def marker(row):
  """What follows the link of an entry: the mark is about the entry, so it stays out
  of the description, whose last sentence may be about something else."""
  return f" {COMMERCIAL_MARK}" if is_commercial(row) else ""


def render_line(row):
  """One awesome-lint-clean item: `- [name](url) 💲 - Description.`"""
  return (f"- [{row['name']}]({row['url']}){marker(row)} - "
          f"{row['description'].rstrip('.')}.")


def render_blocks(rows):
  """`{kind: Markdown list}`, each sorted by name so that no order is a ranking.

  A discontinued resource stays in the CSV but leaves the README, which only
  lists what a reader can use.
  """
  active = sorted((row for row in rows if row["status"] == "active"),
                  key=lambda row: (row["name"].casefold(), row["id"]))
  return {kind: "\n".join(render_line(row) for row in active if row["kind"] == kind)
          for kind in VOCABULARY["kind"] if kind != PROJECT}


def _category(label):
  main, _, sub = map(str.strip, label.partition(">"))
  return {"main": main, "sub": sub}


def _facts(row):
  """The facts both exports share."""
  return {
    "docs_url": row["docs_url"] or None,
    "source_model": row["source_model"] or None,
    "code_license": row["code_license"] or None,
    "data_license": row["data_license"] or None,
    "pricing": row["pricing"] or None,
    "pricing_url": row["pricing_url"] or None,
    "deployment": split(row["deployment"]) or None,
    "sources": split(row["sources"]),
    "checked_at": row["checked_at"],
  }


def project_facts(rows):
  """`{lowercased repo: row}` of the `project` rows."""
  return {row["repo"].lower(): row for row in rows if row["kind"] == PROJECT}


def project_prices(path=RESOURCES_PATH):
  """`{lowercased repo: pricing}` of the `project` rows, for the project render.

  Read without `load`, like `listed_repos`: the monthly refresh renders the listing,
  and a mistake in a curated row must not stop it. A price that is not in the
  vocabulary is skipped here, so it marks nothing. `pipeline.py resources` and the
  tests are what refuse the row.
  """
  return {row["repo"].strip().lower(): row["pricing"] for row in _read(path)[1]
          if row.get("kind") == PROJECT and row.get("repo")
          and row.get("pricing") in VOCABULARY["pricing"]}


def public_facts(row):
  """The public record of a `project` row; `project_id` is an id of projects.json."""
  return {"project_id": row["repo"].lower(), **_facts(row)}


def public_record(row):
  """One record of the public export. An empty cell becomes null: unknown.

  The description is plain text there. Its inline links move to `links`, so a
  consumer needs no Markdown parser and loses no URL. Their position in the text is
  dropped on purpose: `links` is a list to show beside it, not a way to rebuild it.
  """
  return {
    "id": row["id"],
    "name": row["name"],
    "kind": row["kind"],
    "status": row["status"],
    "url": row["url"],
    "repo": row["repo"] or None,
    "description": _LINK.sub(r"\1", row["description"]),
    "links": [{"text": text, "url": url} for text, url in _LINK.findall(row["description"])],
    "categories": [_category(label) for label in split(row["categories"])],
    **_facts(row),
  }
