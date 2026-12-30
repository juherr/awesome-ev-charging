"""The check of the pages the curated CSVs cite. `_Session.get` is stubbed: no network,
except one test that serves a redirect on the loopback interface."""

import http.server
import io
import socket
import threading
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

  def get(session, url, **kwargs):
    calls.append((url, kwargs))
    answer = answers.get(url, Answer(200))
    if isinstance(answer, Exception):
      raise answer
    return answer

  monkeypatch.setattr(pages._Session, "get", get)
  for name in ("http_proxy", "https_proxy", "all_proxy"):
    monkeypatch.delenv(name, raising=False)
    monkeypatch.delenv(name.upper(), raising=False)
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


def test_a_name_that_fails_behind_a_proxy_says_nothing_of_the_page(web, monkeypatch):
  web[PAGE] = unknown_host(socket.EAI_NONAME)
  monkeypatch.setenv("https_proxy", "http://proxy.example:3128")
  assert pages.check(PAGE) == ("uncertain", "ConnectionError")


def test_a_permanent_change_of_scheme_does_not_make_the_next_redirect_permanent(web):
  web["http://a.example/docs"] = Answer(301, "https://a.example/docs")
  web["https://a.example/docs"] = Answer(302, "/en/docs")
  assert pages.check("http://a.example/docs") == ("ok", "")
  web["https://a.example/docs"] = Answer(301, "/en/docs")
  assert pages.check("http://a.example/docs") == ("moved", "https://a.example/en/docs")


@pytest.mark.parametrize("source, target, status", [
  ("http://a.example:8080/x", "http://a.example:9090/x", "moved"),
  ("http://a.example:80/x", "https://a.example:443/x", "ok"),
  ("http://a.example/x", "https://a.example/x", "ok")])
def test_only_a_default_port_is_no_part_of_the_address(web, source, target, status):
  web[source] = Answer(301, target)
  assert pages.check(source)[0] == status


def test_the_body_of_a_redirect_is_never_read():
  """The server announces a body and never sends it: reading it would time out."""
  done = threading.Event()

  class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
      self.send_response(301)
      self.send_header("Location", "/new")
      self.send_header("Content-Length", "1000")
      self.end_headers()
      done.wait(5)

    def log_message(self, *args):
      pass

  with http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
    threading.Thread(target=server.serve_forever, daemon=True).start()
    session = pages._Session()
    session.trust_env = False
    try:
      with session.get(f"http://127.0.0.1:{server.server_port}/", timeout=(2, 1), stream=True,
                       allow_redirects=False) as response:
        assert response.status_code == 301
        assert response.headers["Location"] == "/new"
    finally:
      done.set()
      server.shutdown()


def test_the_end_of_a_redirect_decides(web):
  web[PAGE] = Answer(301, "/gone")
  web["https://a.example/gone"] = Answer(404)
  assert pages.check(PAGE) == ("gone", "404")
  web["https://a.example/gone"] = Answer(403)
  assert pages.check(PAGE) == ("uncertain", "403")
  web["https://a.example/gone"] = Answer(301, PAGE)
  assert pages.check(PAGE) == ("uncertain", "too many redirects")


@pytest.mark.parametrize("code", [301, 302])
@pytest.mark.parametrize("target", [
  "file:///tmp/x", "ftp://a.example/x", "mailto:a@a.example", "http://[broken",
  "https://a.example:port/x"])
def test_a_redirect_to_no_web_address_is_uncertain(monkeypatch, code, target):
  """Through the real `get`: only the answers to the cited page are stubbed."""
  opened = []

  def send(adapter, request, **kwargs):
    opened.append(request.url)
    response = requests.Response()
    response.raw = io.BytesIO()
    response.status_code, response.url, response.request = code, request.url, request
    response.headers["Location"] = target
    return response

  monkeypatch.setattr(requests.adapters.HTTPAdapter, "send", send)
  assert pages.check(PAGE)[0] == "uncertain"
  assert opened == [PAGE]


def test_a_page_is_read_with_a_timeout_and_no_token(web):
  pages.check(PAGE)
  (_, kwargs), = web["calls"]
  assert kwargs["timeout"] and kwargs["stream"]
  assert "Authorization" not in kwargs["headers"]


def test_a_page_gone_once_is_asked_again(web, monkeypatch):
  outcomes = iter([("gone", "404"), ("ok", "")])
  monkeypatch.setattr(pages, "check", lambda url: next(outcomes))
  assert pages.check_all({PAGE: ["x"]}) == [pages.Page(PAGE, ("x",), "ok")]


def test_no_page_is_opened_once_the_time_is_spent(web, monkeypatch):
  monkeypatch.setattr(pages, "TIME_BUDGET", 0)
  found = pages.check_all({PAGE: ["x"]})
  assert web["calls"] == []
  assert found[0].status == "uncertain"
  assert pages.report_lines(found, []) == [
    "- Incomplete: some pages were not opened in time, the job log lists them"]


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


def test_a_check_date_that_says_nothing_is_reported(tmp_path):
  path = tmp_path / "resources.csv"
  dates = {"blank": "", "short": "2025-1-2", "compact": "20250102", "future": "2026-01-03",
           "late": "2024-12-31", "today": "2026-01-02", "year": "2025-01-02"}
  path.write_text("id,status,checked_at\n" + "".join(
    f"{id_},active,{day}\n" for id_, day in dates.items()) + "off,discontinued,\n",
    encoding="utf-8")
  assert pages.stale_rows(date(2026, 1, 2), path) == [
    ("blank", "No check date"),
    ("compact", "Unusable check date (20250102)"),
    ("future", "Unusable check date (2026-01-03)"),
    ("short", "Unusable check date (2025-1-2)"),
    ("late", "Not checked since 2024-12-31")]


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


def test_a_redirect_target_cannot_leave_its_code_span(web):
  url = "https://github.com/a/b/issues/1`@victim"
  assert discovery._text_links(f"- Moved: <{url}>") == f"- Moved: ``{url}``"
  web[PAGE] = Answer(301, "https://b.example/a`@victim <x>")
  assert pages.check(PAGE) == ("moved", "https://b.example/a%60@victim%20%3Cx%3E")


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


def test_the_report_comes_out_when_the_page_check_fails(tmp_path, monkeypatch, capsys):
  def fail():
    raise RuntimeError("boom")

  monkeypatch.setattr(discovery, "load_sources", lambda path: [])
  monkeypatch.setattr(discovery, "load_tracked", lambda: None)
  monkeypatch.setattr(discovery, "run", lambda *args: (args[-1][0], True))
  monkeypatch.setattr(pages, "run", fail)
  report = tmp_path / "report.md"
  assert discovery.main(["--sources", "x", "--report", str(report), "--check-pages"]) == 0
  assert "The check failed (RuntimeError)" in report.read_text(encoding="utf-8")
  assert "boom" in capsys.readouterr().err
