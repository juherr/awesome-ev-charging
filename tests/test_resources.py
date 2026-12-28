"""`resources.py`, the committed resources.csv and the README blocks it renders.

No network: the committed files and fixture rows are the only inputs.
"""

import csv
import pathlib
import types

import pytest

import pipeline
import resources

README = pathlib.Path(pipeline.__file__).parent / "README.md"

TREE = {"OCPP": ["Simulator"], "Other": ["Analytics & data"]}


def resource(id="acme-lab", **fields):
  """A valid hosted tool, with only the required cells filled in."""
  out = dict.fromkeys(resources.FIELDS, "")
  out.update(id=id, name="Acme Lab", url=f"https://{id}.example", kind="tool",
             categories="OCPP > Simulator", description="Simulates a charge point.",
             status="active", sources="https://acme.example/docs", checked_at="2026-12-28")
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


def test_the_repositories_of_the_csv_stay_out_of_the_project_listing():
  repos = resources.listed_repos()
  assert repos, "the datasets hosted on GitHub are missing"
  assert repos <= pipeline.HAND_LISTED_REPOS


# --- Validation ---------------------------------------------------------------

def test_empty_optional_cells_are_accepted_as_unknown(tmp_path):
  [row] = resources.load(TREE, write(tmp_path / "r.csv", resource()))
  assert row["pricing"] == row["source_model"] == row["data_license"] == ""


def test_source_model_pricing_and_data_license_are_independent(tmp_path):
  rows = [
    resource("a-free-closed", source_model="closed_source", pricing="free"),
    resource("b-paid-open", source_model="open_source", code_license="MIT",
             data_license="proprietary", pricing="paid",
             pricing_url="https://b.example/pricing", deployment="hosted|self_hosted"),
  ]
  assert resources.load(TREE, write(tmp_path / "r.csv", *rows)) == rows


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
  ({"pricing": "paid"}, "paid needs a pricing_url"),
  ({"source_model": "open_source"}, "needs the code_license"),
  ({"repo": "https://github.com/acme/lab", "kind": "dataset"}, "not owner/repo"),
  ({"repo": "acme/lab"}, "belongs to the generated project listing"),
])
def test_a_row_that_breaks_the_contract_is_refused(tmp_path, fields, problem):
  with pytest.raises(SystemExit) as error:
    resources.load(TREE, write(tmp_path / "r.csv", resource(**fields)))
  assert problem in str(error.value)


@pytest.mark.parametrize("rows, problem", [
  ([resource("a"), resource("a", url="https://other.example")], "same id"),
  ([resource("a"), resource("b", url="https://A.example/")], "same url"),
  ([resource("a", kind="dataset", repo="acme/data"),
    resource("b", kind="dataset", repo="Acme/Data")], "same repo"),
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
