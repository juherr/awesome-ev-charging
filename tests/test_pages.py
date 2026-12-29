"""The check of the pages the curated CSVs cite. `requests.get` is stubbed: no network."""

import socket
from datetime import date

import pytest
import requests

import discovery
import pages


class Answer:
  def __init__(self, status_code, location=None):
    self.status_code = status_code
    self.headers = {"Location": location} if location else {}

  def __enter__(self):
    return self

  def __exit__(self, *exc):
    return False


@pytest.fixture
def web(monkeypatch):
  """`{url: Answer or exception}`; an address that is not listed answers 200."""
  answers, calls = {}, []

  def get(url, **kwargs):
    calls.append((url, kwargs))
    answer = answers.get(url, Answer(200))
    if isinstance(answer, Exception):
      raise answer
    return answer

  monkeypatch.setattr(pages.requests, "get", get)
  answers["calls"] = calls
  return answers


def unknown_host(code):
  """The nesting of a real failure: requests > urllib3 (reason) > socket."""
  inner = Exception("resolution")
  inner.__cause__ = socket.gaierror(code, "x")
  outer = Exception("retries")
  outer.reason = inner
  return requests.ConnectionError(outer)


PAGE = "https://a.example/docs/page"


@pytest.mark.parametrize("answer, expected", [
  (Answer(200), ("ok", "")),
  (Answer(404), ("gone", "404")),
  (Answer(410), ("gone", "410")),
  (Answer(403), ("uncertain", "403")),
  (Answer(429), ("uncertain", "429")),
  (Answer(503), ("uncertain", "503")),
  (requests.Timeout(), ("uncertain", "Timeout")),
  (requests.exceptions.SSLError(), ("uncertain", "SSLError")),
  (unknown_host(socket.EAI_NONAME), ("gone", "a.example does not exist")),
  (unknown_host(socket.EAI_AGAIN), ("uncertain", "ConnectionError")),
])
def test_only_a_missing_page_or_host_is_gone(web, answer, expected):
  web[PAGE] = answer
  assert pages.check(PAGE) == expected


@pytest.mark.parametrize("code, target, status", [
  (301, "https://b.example/new", "moved"),
  (308, "/docs/other", "moved"),
  (302, "https://a.example/en/docs/page", "ok"),         # a language choice
  (302, "https://a.example/", "moved"),                  # retired to the home page
  (301, "https://www.a.example/docs/page/", "ok"),       # the same page
])
def test_a_redirect_is_a_move_when_it_is_permanent_or_ends_on_a_home_page(web, code, target, status):
  web[PAGE] = Answer(code, target)
  assert pages.check(PAGE)[0] == status


def test_the_end_of_a_redirect_decides(web):
  web[PAGE] = Answer(301, "/gone")
  web["https://a.example/gone"] = Answer(404)
  assert pages.check(PAGE) == ("gone", "404")
  web["https://a.example/gone"] = Answer(403)
  assert pages.check(PAGE) == ("uncertain", "403")
  web["https://a.example/gone"] = Answer(301, PAGE)
  assert pages.check(PAGE) == ("uncertain", "too many redirects")


def test_a_page_is_read_with_a_timeout_and_no_token(web):
  pages.check(PAGE)
  (_, kwargs), = web["calls"]
  assert kwargs["timeout"] and kwargs["stream"]
  assert "Authorization" not in kwargs["headers"]


def test_a_page_gone_once_is_asked_again(web, monkeypatch):
  outcomes = iter([("gone", "404"), ("ok", "")])
  monkeypatch.setattr(pages, "check", lambda url: next(outcomes))
  assert pages.check_all({PAGE: ["x"]}) == [pages.Page(PAGE, ("x",), "ok")]


@pytest.fixture
def root(tmp_path):
  (tmp_path / "resources.csv").write_text(
    "id,url,docs_url,pricing_url,sources,status,checked_at\n"
    f"lab,{PAGE},,,{PAGE}|https://b.example/,active,2025-01-01\n"
    "old,https://c.example/,,,https://c.example/,discontinued,2020-01-01\n", encoding="utf-8")
  (tmp_path / "csms.csv").write_text(
    "slug,website,api_docs,pricing_url,changelog,sources\n"
    f"acme,https://acme.example/,,,,contributor:someone {PAGE}\n", encoding="utf-8")
  (tmp_path / "csms-features.csv").write_text(
    "slug,feature,source_url,note\nacme,Core,https://acme.example/,\n", encoding="utf-8")
  return tmp_path


def test_every_cited_address_is_collected_once_with_its_cells(root):
  places = pages.collect(root)
  assert list(places) == [PAGE, "https://acme.example/", "https://b.example/", "https://c.example/"]
  assert places[PAGE] == ["resources.csv: lab (url)", "resources.csv: lab (sources)",
                          "csms.csv: acme (sources)"]


def test_the_report_names_the_cells_and_leaves_the_uncertain_pages_to_the_log(web, root, capsys):
  web[PAGE] = Answer(404)
  web["https://acme.example/"] = Answer(301, "https://new.example/")
  web["https://b.example/"] = Answer(403)
  assert pages.run(root, date(2026, 1, 2)) == [
    f"- Gone (404): <{PAGE}> in resources.csv: lab (url), resources.csv: lab (sources), "
    "csms.csv: acme (sources)",
    "- Moved: <https://acme.example/> to <https://new.example/> in "
    "csms.csv: acme (website), csms-features.csv: acme (source_url)",
    "- Not checked since 2025-01-01: `lab` in resources.csv"]
  assert "403: https://b.example/" in capsys.readouterr().out
  assert pages.stale_rows(date(2026, 1, 1), root / "resources.csv") == []


def test_the_committed_files_have_the_columns_the_check_reads():
  places = pages.collect()
  assert len(places) > 100
  assert all(url.startswith("http") for url in places)


# --- In the discovery report ---------------------------------------------------

def test_the_section_is_there_only_when_the_pages_were_checked():
  assert discovery.PAGES_SECTION not in discovery.render_report([], [], {})
  report = discovery.render_report([], [], {}, page_lines=[])
  assert f"## {discovery.PAGES_SECTION}\n\nNone.\n" in report


def test_a_page_stays_a_link_but_never_references_an_issue():
  lines = [f"- Gone (404): <{PAGE}> in x", "- Gone (404): <https://github.com/a/b/issues/1> in @x"]
  report = discovery.render_report([], [], {}, page_lines=lines)
  assert lines[0] in report
  assert "- Gone (404): `https://github.com/a/b/issues/1` in @\u200bx" in report


def test_the_command_line_checks_the_pages_only_on_request(tmp_path, monkeypatch):
  monkeypatch.setattr(discovery, "load_sources", lambda path: [])
  monkeypatch.setattr(discovery, "load_tracked", lambda: None)
  monkeypatch.setattr(discovery, "run", lambda *args: (str(args[-1]), True))
  monkeypatch.setattr(pages, "run", lambda: ["- a page"])
  report = tmp_path / "report.md"
  args = ["--sources", "x", "--report", str(report)]
  discovery.main(args)
  assert report.read_text(encoding="utf-8") == "None"
  discovery.main([*args, "--check-pages"])
  assert report.read_text(encoding="utf-8") == "['- a page']"
