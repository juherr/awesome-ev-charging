"""`resources.py`, the committed resources.csv and the README blocks it renders.

No network: the committed files and fixture rows are the only inputs.
"""

import csv
import json
import pathlib
import types

import pytest
from jsonschema import Draft202012Validator, FormatChecker

import pipeline
import resources
from export_helpers import render, row

ROOT = pathlib.Path(pipeline.__file__).parent
README = ROOT / "README.md"
EXPORTS = {"resources": "resources", "project_facts": "project-facts"}
SCHEMAS = {key: json.loads((ROOT / f"data/schema/{name}.schema.json").read_text(encoding="utf-8"))
           for key, name in EXPORTS.items()}

TREE = {"OCPP": ["Simulator"], "Other": ["Analytics & data"]}


def resource(id="acme-lab", **fields):
  """A valid hosted tool, with only the required cells filled in."""
  out = dict.fromkeys(resources.FIELDS, "")
  out.update(id=id, name="Acme Lab", url=f"https://{id}.example", kind="tool",
             categories="OCPP > Simulator", description="Simulates a charge point.",
             status="active", sources="https://acme.example/docs", checked_at="2026-12-28")
  out.update(fields)
  return out


def project(id="acme-tool", **fields):
  """A valid `project` row: facts about acme/tool, and nothing the listing has."""
  out = dict.fromkeys(resources.FIELDS, "")
  out.update(id=id, repo="acme/tool", kind="project", checked_at="2026-12-28",
             sources="https://github.com/acme/tool#readme")
  out.update(fields)
  return out


def write(path, *rows, fields=resources.FIELDS):
  with open(path, "w", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(f, fields, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
  return str(path)


# --- Committed files ----------------------------------------------------------

def test_the_readme_blocks_are_a_fresh_render_of_the_committed_csv(tmp_path):
  copy = tmp_path / "README.md"
  copy.write_bytes(README.read_bytes())
  pipeline.render_resources(types.SimpleNamespace(
    infile=resources.RESOURCES_PATH, readme=str(copy)))
  assert copy.read_bytes() == README.read_bytes(), "run `mise run resources`"


def test_the_committed_exports_are_a_fresh_render_of_the_committed_csv(tmp_path, monkeypatch):
  monkeypatch.chdir(ROOT)  # the manifest records input paths relative to it
  (tmp_path / "README.md").write_bytes(README.read_bytes())
  pipeline.render_resources(types.SimpleNamespace(
    infile="resources.csv", readme=str(tmp_path / "README.md"), export_dir=str(tmp_path)))
  stale = "run `mise run resources`"
  committed, fresh = (json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
                      for directory in (ROOT / "data", tmp_path))
  for key, name in EXPORTS.items():
    assert (ROOT / f"data/{name}.json").read_bytes() \
      == (tmp_path / f"{name}.json").read_bytes(), stale
    assert committed["payloads"][key] == fresh["payloads"][key], stale


@pytest.mark.parametrize("key", EXPORTS)
def test_the_committed_export_validates(key):
  Draft202012Validator.check_schema(SCHEMAS[key])
  payload = json.loads((ROOT / f"data/{EXPORTS[key]}.json").read_text(encoding="utf-8"))
  assert payload[key]
  validator = Draft202012Validator(SCHEMAS[key], format_checker=FormatChecker())
  assert [e.message for e in validator.iter_errors(payload)] == []
  payload[key][0]["checked_at"] = "2026-02-31"  # the right shape, and no such day
  assert [e.validator for e in validator.iter_errors(payload)] == ["format"]


@pytest.mark.parametrize("key, definition", [("resources", "resource"),
                                             ("project_facts", "facts")])
def test_the_schemas_and_the_csv_share_their_vocabulary(key, definition):
  fields = SCHEMAS[key]["$defs"][definition]["properties"]
  for field in resources.VOCABULARY.keys() & fields.keys():
    enum = fields[field].get("enum") or fields[field]["items"]["enum"]
    assert [value for value in enum if value is not None] \
      == [value for value in resources.VOCABULARY[field] if value != resources.PROJECT]


def test_the_repositories_of_the_csv_stay_out_of_the_project_listing():
  repos = resources.listed_repos()
  assert repos, "the datasets hosted on GitHub are missing"
  assert repos <= pipeline.HAND_LISTED_REPOS


def test_a_hosted_api_and_the_code_behind_it_are_two_entries():
  """The API is a resource, its open-source server a project: `sources` links the
  repository as evidence, and must not take it out of the project listing."""
  rows = {row["id"]: row for row in resources.load(pipeline.CATEGORY_TREE)}
  for resource_id, repo in {"open-charge-map-api": "openchargemap/ocm-system",
                            "open-idro-directory-api": "juherr/open-idro-directory"}.items():
    assert f"https://github.com/{repo}" in resources.split(rows[resource_id]["sources"])
    assert repo not in pipeline.unlisted_repos()


# --- Validation ---------------------------------------------------------------

def test_empty_optional_cells_are_accepted_as_unknown(tmp_path):
  [loaded] = resources.load(TREE, write(tmp_path / "r.csv", resource()))
  assert loaded["pricing"] == loaded["source_model"] == loaded["data_license"] == ""


def test_an_underscore_inside_a_word_is_no_emphasis(tmp_path):
  resources.load(TREE, write(tmp_path / "r.csv", resource(description="Reads charge_point.")))


def test_source_model_pricing_and_data_license_are_independent(tmp_path):
  rows = [
    resource("a-free-closed", source_model="closed_source", pricing="free"),
    resource("b-paid-open", source_model="open_source", code_license="MIT",
             data_license="proprietary", pricing="paid",
             pricing_url="https://b.example/pricing", deployment="hosted|self_hosted"),
  ]
  assert resources.load(TREE, write(tmp_path / "r.csv", *rows)) == rows


def test_custom_terms_are_proprietary_only_when_they_restrict_reuse():
  """The licence of each was read. Empty with `source_available` means custom terms that
  have no SPDX identifier, and `proprietary` a verified restriction."""
  facts = {r["repo"]: (r["source_model"], r["code_license"]) for r in resources.load(
    pipeline.CATEGORY_TREE) if r["kind"] == "project"}
  for repo in ("codetics-software/ev-server-lite",            # attribution, reuse allowed
               "universaldevices/oadr30"):                    # reuse without conditions
    assert facts[repo] == ("source_available", "")
  for repo in ("robeertm/ev-charge-tracker",                  # no modification
               "amolsurjuse/ocpp-service"):                   # all rights reserved
    assert facts[repo] == ("source_available", "proprietary")


def test_a_project_row_leaves_out_what_is_sold_beside_the_repository():
  """One documents a paid API, the other holds a sample of a paid dataset."""
  facts = {r["repo"]: r for r in resources.load(pipeline.CATEGORY_TREE)
           if r["kind"] == "project"}
  assert "chargeprice/chargeprice-api-docs" not in facts
  sample = facts["vbalagovic/cars-dataset"]
  assert (sample["data_license"], sample["pricing"], sample["deployment"]) == ("proprietary", "", "")


@pytest.mark.parametrize("fields, problem", [
  ({"sources": ""}, "sources is empty"),
  ({"checked_at": ""}, "checked_at is empty"),
  ({"checked_at": "28/12/2026"}, "checked_at"),
  ({"checked_at": "20261228"}, "checked_at"),
  ({"id": "Acme Lab"}, "not a lowercase slug"),
  ({"kind": "saas"}, "kind"),
  ({"pricing": "unknown"}, "pricing"),
  ({"deployment": "hosted|cloud"}, "deployment: 'cloud'"),
  ({"categories": "OCPP > Testing"}, "not in CATEGORY_TREE"),
  ({"categories": "OCPP"}, "not in CATEGORY_TREE"),
  ({"url": "acme.example"}, "not a URL"),
  ({"sources": "https://a.example|the vendor"}, "sources: 'the vendor'"),
  ({"data_license": "CC BY 4.0"}, "data_license"),
  # Plausible, and not on the SPDX list.
  ({"data_license": "CC-BY-4"}, "data_license: 'CC-BY-4' is not in LICENSES"),
  ({"code_license": "Apache-2"}, "code_license: 'Apache-2' is not in LICENSES"),
  ({"code_license": "Proprietary"}, "code_license: 'Proprietary' is not in LICENSES"),
  ({"pricing": "paid"}, "paid needs a pricing_url"),
  ({"source_model": "open_source"}, "needs an OSI-approved code_license"),
  ({"source_model": "open_source", "code_license": "proprietary"}, "needs an OSI-approved"),
  ({"source_model": "open_source", "code_license": "BUSL-1.1"}, "needs an OSI-approved"),
  ({"source_model": "source_available", "code_license": "MIT"}, "so open_source"),
  # Each would break the link, or inject markup, in the README line.
  ({"name": "Acme] Lab"}, "name: holds"),
  ({"name": "Acme <b>"}, "name: holds"),
  ({"url": "https://acme.example/a)b"}, "url: "),
  ({"url": "https://acme.example/<b>"}, "url: "),
  ({"description": "One line.\n- [Other](https://o.example) - Another."}, "description: holds"),
  ({"description": "An [unclosed](https://o.example link."}, "description: holds"),
  ({"description": "A [script](javascript:alert) link."}, "description: holds"),
  ({"description": "Text <!-- END GENERATED RESOURCES: tool -->"}, "description: holds"),
  ({"description": "A *fast* lab."}, "description: holds Markdown emphasis"),
  ({"description": "A _fast_ lab."}, "description: holds Markdown emphasis"),
  ({"categories": " | "}, "categories: holds no item"),
  ({"sources": "|"}, "sources: holds no item"),
  ({"deployment": "hosted|hosted"}, "deployment: repeats an item"),
  ({"url": "https://github.com/acme/data", "kind": "dataset"}, "repo: must name"),
  ({"repo": "acme/api", "kind": "api"}, "repo: must name"),
  ({"repo": "https://github.com/acme/lab", "kind": "dataset"}, "not owner/repo"),
  ({"repo": "acme/lab", "url": "https://github.com/acme/lab"}, "belongs to the generated project listing"),
])
def test_a_row_that_breaks_the_contract_is_refused(tmp_path, fields, problem):
  with pytest.raises(SystemExit) as error:
    resources.load(TREE, write(tmp_path / "r.csv", resource(**fields)))
  assert problem in str(error.value)


@pytest.mark.parametrize("rows, problem", [
  ([resource("a"), resource("a", url="https://other.example")], "same id"),
  ([resource("a"), resource("b", url="https://A.example/")], "same url"),
  ([resource("a", kind="dataset", repo="acme/data", url="https://github.com/acme/data"),
    resource("b", kind="dataset", repo="Acme/Data",
             url="https://github.com/Acme/Data/tree/main")], "same repo"),
  ([resource("b"), resource("a")], "not sorted by id"),
])
def test_rows_that_conflict_are_refused(tmp_path, rows, problem):
  with pytest.raises(SystemExit) as error:
    resources.load(TREE, write(tmp_path / "r.csv", *rows))
  assert problem in str(error.value)


def test_a_missing_column_or_cell_is_refused(tmp_path):
  short = write(tmp_path / "short.csv", {"id": "a"}, fields=["id"])
  with pytest.raises(SystemExit, match="expected the columns"):
    resources.load(TREE, short)
  path = tmp_path / "cell.csv"
  path.write_text(",".join(resources.FIELDS) + "\nacme-lab,Acme Lab\n", encoding="utf-8")
  with pytest.raises(SystemExit, match="wrong number of cells"):
    resources.load(TREE, str(path))


# --- Rendering ----------------------------------------------------------------

def test_blocks_are_sorted_by_name_and_skip_discontinued_resources():
  blocks = resources.render_blocks([
    resource("a", name="zeta"), resource("b", name="Alpha"),
    resource("c", name="Gone", status="discontinued"),
    resource("d", name="Data", kind="dataset", description="Daily prices"),
  ])
  assert blocks["tool"] == ("- [Alpha](https://b.example) - Simulates a charge point.\n"
                            "- [zeta](https://a.example) - Simulates a charge point.")
  assert blocks["dataset"] == "- [Data](https://d.example) - Daily prices."
  assert blocks["api"] == ""


def test_a_missing_block_leaves_the_readme_untouched(tmp_path):
  readme = tmp_path / "README.md"
  readme.write_text("# List\n", encoding="utf-8")
  with pytest.raises(SystemExit, match="markers not found"):
    pipeline.render_resources(types.SimpleNamespace(
      infile=resources.RESOURCES_PATH, readme=str(readme)))
  assert readme.read_text(encoding="utf-8") == "# List\n"


@pytest.mark.parametrize("extra", [resources.MARKER_BEGIN, resources.MARKER_END])
def test_a_repeated_marker_leaves_the_readme_untouched(tmp_path, extra):
  readme = tmp_path / "README.md"
  before = README.read_text(encoding="utf-8") + extra.format("tool") + "\n"
  readme.write_text(before, encoding="utf-8")
  with pytest.raises(SystemExit, match="markers repeated"):
    pipeline.render_resources(types.SimpleNamespace(
      infile=resources.RESOURCES_PATH, readme=str(readme)))
  assert readme.read_text(encoding="utf-8") == before


def test_an_atomic_write_keeps_the_permissions_of_the_file(tmp_path):
  path = tmp_path / "README.md"
  path.write_text("old", encoding="utf-8")
  path.chmod(0o644)
  pipeline.write_atomic(str(path), "new")
  assert path.read_text(encoding="utf-8") == "new"
  assert path.stat().st_mode & 0o777 == 0o644


def _export(tmp_path):
  """A README and an export directory that already holds another render."""
  data = tmp_path / "data"
  data.mkdir()
  readme = tmp_path / "README.md"
  readme.write_bytes(README.read_bytes())
  args = types.SimpleNamespace(infile=write(tmp_path / "r.csv", resource()),
                               readme=str(readme), export_dir=str(data))
  (data / "resources.json").write_text("previous", encoding="utf-8")
  (data / "project-facts.json").write_text("previous facts", encoding="utf-8")
  (data / "manifest.json").write_text('{"payloads": {}}', encoding="utf-8")
  return args, [readme, data / "resources.json", data / "project-facts.json",
                data / "manifest.json"]


@pytest.mark.parametrize("failing", ["README.md", "resources.json", "project-facts.json",
                                     "manifest.json"])
def test_a_failed_write_leaves_every_output_as_it_was(tmp_path, monkeypatch, failing):
  args, outputs = _export(tmp_path)
  before = [path.read_bytes() for path in outputs]
  replace = pipeline.os.replace

  def refuse(source, target):
    if source.endswith(".tmp") and target.endswith(failing):
      raise OSError("disk full")
    replace(source, target)

  monkeypatch.setattr(pipeline.os, "replace", refuse)
  with pytest.raises(OSError, match="disk full"):
    pipeline.render_resources(args)
  assert [path.read_bytes() for path in outputs] == before
  assert not [*tmp_path.rglob("*.tmp"), *tmp_path.rglob("*.bak")]


@pytest.mark.parametrize("absent", [["resources.json"], ["project-facts.json"],
                                    ["resources.json", "project-facts.json"]])
def test_a_failed_first_write_leaves_no_new_file(tmp_path, monkeypatch, absent):
  args, outputs = _export(tmp_path)
  for path in outputs:
    if path.name in absent:
      path.unlink()
  before = {path: path.read_bytes() for path in outputs if path.exists()}
  replace = pipeline.os.replace

  def refuse(source, target):
    if target.endswith("manifest.json"):
      raise OSError("disk full")
    replace(source, target)

  monkeypatch.setattr(pipeline.os, "replace", refuse)
  with pytest.raises(OSError, match="disk full"):
    pipeline.render_resources(args)
  assert {path: path.read_bytes() for path in outputs if path.exists()} == before


def test_a_failed_rollback_keeps_the_backup_and_restores_the_other_files(tmp_path, monkeypatch):
  args, [readme, payload, facts, manifest] = _export(tmp_path)
  before = [path.read_bytes() for path in (readme, payload, facts, manifest)]
  replace = pipeline.os.replace

  def refuse(source, target):
    # The manifest cannot be written, then the README cannot be restored.
    if target.endswith("manifest.json") or source.endswith(".bak") and target.endswith("README.md"):
      raise OSError("disk full")
    replace(source, target)

  monkeypatch.setattr(pipeline.os, "replace", refuse)
  with pytest.raises(OSError, match="disk full") as error:
    pipeline.render_resources(args)
  [backup] = tmp_path.rglob("*.bak")
  assert [path.read_bytes() for path in (backup, payload, facts, manifest)] == before
  [note] = error.value.__notes__
  assert str(readme) in note and str(backup) in note
  assert not [*tmp_path.rglob("*.tmp")]


def test_an_unreadable_manifest_stops_before_any_write(tmp_path):
  args, [readme, payload, facts, manifest] = _export(tmp_path)
  manifest.write_text("{", encoding="utf-8")
  before = readme.read_bytes()
  with pytest.raises(json.JSONDecodeError):
    pipeline.render_resources(args)
  assert readme.read_bytes() == before and payload.read_text(encoding="utf-8") == "previous"


# --- Public export ------------------------------------------------------------

def test_an_empty_cell_is_exported_as_null():
  record = resources.public_record(resource())
  unknown = {field for field, value in record.items() if value is None}
  assert unknown == {"docs_url", "repo", "source_model", "code_license", "data_license",
                     "pricing", "pricing_url", "deployment"}
  assert record["categories"] == [{"main": "OCPP", "sub": "Simulator"}]


def test_the_exported_description_is_plain_text_and_keeps_its_links():
  record = resources.public_record(resource(
    description="A lab with [a guide](https://a.example/g) and [an API](https://a.example/api)."))
  assert record["description"] == "A lab with a guide and an API."
  assert record["links"] == [{"text": "a guide", "url": "https://a.example/g"},
                             {"text": "an API", "url": "https://a.example/api"}]


def test_a_repeated_link_label_is_exported_once_per_link_and_without_its_position():
  """The contract: `links` lists the links and does not say where they stand."""
  record = resources.public_record(resource(
    description="Docs exist: [docs](https://a.example/1) and [docs](https://a.example/2), docs."))
  assert record["description"] == "Docs exist: docs and docs, docs."
  assert record["links"] == [{"text": "docs", "url": "https://a.example/1"},
                             {"text": "docs", "url": "https://a.example/2"}]


# --- Project rows and the commercial marker -----------------------------------

@pytest.mark.parametrize("fields, problem", [
  ({"repo": ""}, "repo is empty"),
  ({"sources": ""}, "sources is empty"),
  ({"name": "Acme"}, "name: must stay empty"),
  ({"description": "A tool"}, "description: must stay empty"),
  ({"status": "active"}, "status: must stay empty"),
  ({"url": "https://github.com/acme/tool"}, "url: must stay empty"),
])
def test_a_project_row_holds_facts_and_nothing_the_listing_has(tmp_path, fields, problem):
  resources.load(TREE, write(tmp_path / "ok.csv", project()))
  with pytest.raises(SystemExit) as error:
    resources.load(TREE, write(tmp_path / "r.csv", project(**fields)))
  assert problem in str(error.value)


def test_a_project_row_stays_in_the_listing_and_out_of_the_blocks(tmp_path):
  path = write(tmp_path / "r.csv", project())
  assert resources.listed_repos(path) == set()
  assert set(resources.render_blocks(resources.load(TREE, path)).values()) == {""}


@pytest.mark.parametrize("pricing, marked", [
  ("paid", True), ("freemium", True), ("free", False), ("", False)])
def test_only_a_paid_or_freemium_resource_is_marked(pricing, marked):
  line = resources.render_line(resource(pricing=pricing))
  mark = " 💲" if marked else ""
  assert line == f"- [Acme Lab](https://acme-lab.example){mark} - Simulates a charge point."


def _render_with(tmp_path, monkeypatch, *facts):
  """The Markdown of a selected, an unpriced and a pending project, by project."""
  path = write(tmp_path / "r.csv", *facts)
  prices = resources.project_prices
  monkeypatch.setattr(resources, "project_prices", lambda: prices(path))
  out = render(tmp_path, [row("acme/tool"), row("acme/other"),
                          row("acme/pending", starred_by="", promoted="0")])
  legacy = (out / "legacy-projects.md").read_text(encoding="utf-8")
  text = (out / "README.md").read_text(encoding="utf-8") + legacy
  lines = {name: line for line in text.splitlines()
           for name in ("acme/tool", "acme/other", "acme/pending") if f"[{name}]" in line}
  return lines, legacy


@pytest.mark.parametrize("pricing, marked", [("paid", True), ("free", False)])
def test_render_marks_a_project_from_its_curated_price(tmp_path, monkeypatch, pricing, marked):
  """The enriched CSV knows no price, so a refresh cannot lose or invent one."""
  lines, legacy = _render_with(tmp_path, monkeypatch, project(
    repo="Acme/Tool", pricing=pricing, pricing_url="https://acme.example/pricing"))
  assert ("(https://github.com/acme/tool) 💲 - " in lines["acme/tool"]) == marked
  assert "💲" not in lines["acme/other"]
  assert "💲" not in legacy


def test_the_legacy_file_marks_a_commercial_project_and_explains_the_mark(tmp_path, monkeypatch):
  lines, legacy = _render_with(tmp_path, monkeypatch, project(
    repo="acme/pending", pricing="freemium", pricing_url="https://acme.example/pricing"))
  assert "(https://github.com/acme/pending) 💲 - " in lines["acme/pending"]
  assert "💲 marks a paid or freemium project" in legacy


def test_a_mistake_in_the_curated_csv_does_not_stop_the_project_render(tmp_path, monkeypatch):
  """The monthly refresh must go on; `load` and the committed-file tests refuse the row."""
  rows = [resource(categories="Gone > Label", checked_at="yesterday"),
          project("other", repo="acme/other", pricing="payed"),
          project(repo="acme/tool", pricing="paid", pricing_url="https://acme.example/pricing")]
  with pytest.raises(SystemExit):
    resources.load(TREE, write(tmp_path / "bad.csv", *rows))
  lines, _ = _render_with(tmp_path, monkeypatch, *rows)
  assert "💲" in lines["acme/tool"] and "💲" not in lines["acme/other"]


def test_facts_about_an_unlisted_project_are_refused_before_any_write(tmp_path):
  args, outputs = _export(tmp_path)
  (tmp_path / "data/projects.json").write_text('{"projects": [{"id": "acme/tool"}]}',
                                               encoding="utf-8")
  args.infile = write(tmp_path / "r.csv", project(), project("acme-typo", repo="acme/typo"))
  before = [path.read_bytes() for path in outputs]
  with pytest.raises(SystemExit, match="facts about acme/typo, which"):
    pipeline.render_resources(args)
  assert [path.read_bytes() for path in outputs] == before
  args.infile = write(tmp_path / "r.csv", project())
  pipeline.render_resources(args)


def test_every_committed_fact_joins_a_committed_project():
  """A refresh that renames or drops a repository fails here until its row follows."""
  facts, projects = (json.loads((ROOT / f"data/{name}.json").read_text(encoding="utf-8"))
                     for name in ("project-facts", "projects"))
  orphans = {fact["project_id"] for fact in facts["project_facts"]} \
    - {project["id"] for project in projects["projects"]}
  assert not orphans, "correct or remove these `project` rows of resources.csv"
