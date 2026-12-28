"""The parts of the editorial policy (CONTRIBUTING.md) a machine can check.

No network and no LLM CLI: the committed README, classifications.csv and the
curation knobs of `pipeline.py` are the only inputs.
"""
import csv
import pathlib
import re

import pytest

import pipeline

ROOT = pathlib.Path(__file__).resolve().parent.parent

# "certified", "certifies", "certifying": the listed tool, or its tests, would
# hold or grant a certification. "certification" and "certificate" stay allowed:
# a description may say what a tool prepares for, or that it handles PKI.
CERTIFICATION_CLAIM = re.compile(r"\bcertif(?:ied|ies|ying)\b", re.IGNORECASE)

# The URL a list item's title links, when it is on GitHub.
GITHUB_ITEM = re.compile(r"^\s*- \[[^\]]+\]\((https://github\.com/[^)\s]+)", re.MULTILINE)


def rendered_descriptions():
  """{full_name: description} as `render` would print them, overrides applied."""
  with open(ROOT / "classifications.csv", encoding="utf-8", newline="") as f:
    rows = [pipeline._apply_overrides(dict(row)) for row in csv.DictReader(f)]
  excluded = pipeline.unlisted_repos()
  return {row["full_name"]: row["description"] for row in rows
          if row["full_name"].lower() not in excluded}


def hand_listed_repos(markdown):
  """Repositories a list item links outside the generated project block.

  A deep link counts for its repository: the names come from the function
  `ingest` uses, so both identify a repository in the same way.
  """
  before, _, rest = markdown.partition(pipeline.README_MARKER_BEGIN)
  _, _, after = rest.partition(pipeline.README_MARKER_END)
  return pipeline.repo_names_from_text("\n".join(GITHUB_ITEM.findall(before + after)))


def test_no_listed_project_claims_a_certification():
  descriptions = rendered_descriptions()
  assert descriptions, "no classification was read"
  claims = {name: text for name, text in descriptions.items()
            if CERTIFICATION_CLAIM.search(text)}
  assert claims == {}, (
    "only an official programme certifies: reword these in REPO_OVERRIDES")


@pytest.mark.parametrize("name", [
  "juherr/open-ocpp-tck",
  "OpenChargingCloud/OCPIExplorerDesktopApp",
  "OpenChargingCloud/CSMSApp",
])
def test_an_independent_test_tool_is_not_described_as_a_certification_tool(name):
  assert "certif" not in rendered_descriptions()[name].lower()


# Rows whose earlier description overstated the project (#184), each with the
# claim that must not come back and the facts that must survive its removal.
@pytest.mark.parametrize("name, claim, facts", [
  # An unverified "compliant" becomes what the project supports or implements.
  ("lbbrhzn/ocpp", "complian", ["support", "2.0.1"]),
  ("EVtivity/evtivity-csms", "complian", ["implement", "2.3.0"]),
  ("feightree/gocpp", "complian", ["implement", "2.1"]),
  ("lex/evse-id-generator", "complian", ["ISO 15118"]),
  # Marketing goes, the product description stays.
  ("savekar-ev/OCPP-1.6-Charging-Point-Management-System", "production", ["REST API"]),
  ("ocpp-balanz/balanz", "feature-rich", ["smart charging"]),
  ("vampirebyte/rabbitmq-web-ocpp", "scalable", ["AMQP"]),
  # A test tool tests; it does not certify.
  ("OpenChargingCloud/ChargingStationApp", "certif", ["simulator"]),
  # Handling certificates is a feature, not a certification claim.
  ("opencpo/opencpo-core", "certified", ["contract certificates"]),
])
def test_a_reworded_description_drops_the_claim_and_keeps_the_facts(name, claim, facts):
  text = rendered_descriptions()[name].lower()
  assert claim not in text
  for fact in facts:
    assert fact.lower() in text


def test_a_hand_listed_repository_is_not_listed_twice():
  """`ingest` reads every GitHub link of the README, so a dataset listed by hand
  also becomes a candidate of the generated listing. It would then appear twice,
  and awesome-lint rejects a duplicate link."""
  repos = hand_listed_repos((ROOT / "README.md").read_text(encoding="utf-8"))
  assert repos, "no hand-listed repository was found"
  listed = {name.lower() for name in repos} - {pipeline.SELF_REPO.lower()}
  declared = {name.lower() for name in pipeline.HAND_LISTED_REPOS}
  assert sorted(listed - declared) == [], "add each of these to HAND_LISTED_REPOS in pipeline.py"
  assert sorted(declared - listed) == [], (
    "the README no longer lists these by hand: drop them from HAND_LISTED_REPOS")


def test_a_repository_is_either_unwanted_or_hand_listed():
  unwanted = {name.lower() for name in pipeline.EXCLUDED_REPOS}
  assert unwanted & {name.lower() for name in pipeline.HAND_LISTED_REPOS} == set()


def test_hand_listed_repos_reads_deep_links_and_ignores_the_generated_block():
  markdown = "\n".join([
    "- [Dataset](https://github.com/acme/dataset) - By hand.",
    "- [Release](https://github.com/acme/spec/releases/download/1/spec.pdf) - A file.",
    pipeline.README_MARKER_BEGIN,
    "- [acme/tool](https://github.com/acme/tool) - Generated.",
    pipeline.README_MARKER_END,
    "Prose about [another tool](https://github.com/acme/prose).",
    "- [API](https://github.com/acme/api/) - By hand, after the block.",
    "- [Clone](https://github.com/acme/clone.git) - By hand, clone URL.",
  ])
  assert hand_listed_repos(markdown) == [
    "acme/dataset", "acme/spec", "acme/api", "acme/clone"]
