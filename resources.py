"""Curated resources that the GitHub pipeline cannot discover.

`resources.csv` holds them: hosted test tools, official programmes, datasets and
data APIs. It is hand-edited, and no script ever writes it. This module reads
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
  "kind": ["tool", "certification", "dataset", "api"],
  "source_model": ["open_source", "source_available", "closed_source"],
  "pricing": ["free", "freemium", "paid"],
  "deployment": ["hosted", "self_hosted", "local"],
  "status": ["active", "discontinued"],
}
MULTIPLE = {"deployment"}  # `|`-separated, like `categories` and `sources`
URL_FIELDS = ["url", "docs_url", "pricing_url"]
PROPRIETARY = "proprietary"  # the one licence value that is not an SPDX id

# The README block of each kind: `<!-- BEGIN GENERATED RESOURCES: tool -->`.
MARKER_BEGIN = "<!-- BEGIN GENERATED RESOURCES: {} -->"
MARKER_END = "<!-- END GENERATED RESOURCES: {} -->"

_ID = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
_REPO = re.compile(r"[\w.-]+/[\w.-]+")
_SPDX = re.compile(r"[A-Za-z0-9][A-Za-z0-9.+-]*")
_URL = re.compile(r"https?://[^\s|]+")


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
  return {row["repo"].strip() for row in _read(path)[1] if (row.get("repo") or "").strip()}


def _row_problems(row, category_tree):
  problems = [f"{field} is empty" for field in REQUIRED if not row[field]]
  for field, allowed in VOCABULARY.items():
    values = split(row[field]) if field in MULTIPLE else [row[field]] if row[field] else []
    problems += [f"{field}: {value!r} is not one of {', '.join(allowed)}"
                 for value in values if value not in allowed]
  if row["id"] and not _ID.fullmatch(row["id"]):
    problems.append(f"id: {row['id']!r} is not a lowercase slug")
  if row["repo"] and not _REPO.fullmatch(row["repo"]):
    problems.append(f"repo: {row['repo']!r} is not owner/repo")
  if row["repo"] and row["kind"] == "tool":
    problems.append("a tool with a repository belongs to the generated project listing")
  for label in split(row["categories"]):
    main, _, sub = map(str.strip, label.partition(">"))
    if sub not in category_tree.get(main, []):
      problems.append(f"categories: {label!r} is not in CATEGORY_TREE")
  urls = [(field, row[field]) for field in URL_FIELDS if row[field]]
  urls += [("sources", source) for source in split(row["sources"])]
  problems += [f"{field}: {url!r} is not a URL" for field, url in urls if not _URL.fullmatch(url)]
  problems += [f"{field}: {row[field]!r} is neither an SPDX id nor {PROPRIETARY!r}"
               for field in ("code_license", "data_license")
               if row[field] and not _SPDX.fullmatch(row[field])]
  if row["source_model"] == "open_source" and row["code_license"] in ("", PROPRIETARY):
    problems.append("source_model: open_source needs the code_license that makes it so")
  if row["pricing"] in ("freemium", "paid") and not row["pricing_url"]:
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


def render_line(row):
  """One awesome-lint-clean item: `- [name](url) - Description.`"""
  return f"- [{row['name']}]({row['url']}) - {row['description'].rstrip('.')}."


def render_blocks(rows):
  """`{kind: Markdown list}`, each sorted by name so that no order is a ranking.

  A discontinued resource stays in the CSV but leaves the README, which only
  lists what a reader can use.
  """
  active = sorted((row for row in rows if row["status"] == "active"),
                  key=lambda row: (row["name"].casefold(), row["id"]))
  return {kind: "\n".join(render_line(row) for row in active if row["kind"] == kind)
          for kind in VOCABULARY["kind"]}
