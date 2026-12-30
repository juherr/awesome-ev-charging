"""Check that the pages the curated CSVs cite are still there.

`discovery.py --check-pages` runs it and adds the result to its review report.
It reads `resources.csv`, `csms.csv` and `csms-features.csv`, and never writes
them: a page can move for a week, and a new address needs a person to read it.

Only two outcomes are reported, because only those are evidence:

    gone   404 or 410, or a host name that no longer exists
    moved  a permanent redirect to another address, or any redirect of an inner
           page to a home page, which is how many sites retire one

Everything else that is not a success is `uncertain`: a refusal (403, 429), a
timeout, a TLS or a server error. Many of these sites refuse automated reading,
so an uncertain page goes to the log, never to the report.
"""

import csv
import errno
import os
import re
import socket
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import date, timedelta
from urllib.parse import urljoin, urlsplit

import requests
from requests.utils import get_environ_proxies, requote_uri, select_proxy

import resources

# Every cell that holds addresses: `{file: (id column, columns)}`. A cell may hold
# several, separated by `|` or by spaces. `contributor:<login>` is not one.
PAGE_FIELDS = {
  "resources.csv": ("id", ["url", "docs_url", "pricing_url", "sources"]),
  "csms.csv": ("slug", ["website", "api_docs", "pricing_url", "changelog", "sources"]),
  "csms-features.csv": ("slug", ["source_url"]),
}
OK, GONE, MOVED, UNCERTAIN = "ok", "gone", "moved", "uncertain"
NOT_OPENED = "not opened, out of time"
TIMEOUT = (10, 20)  # seconds to connect, then between two packets
WORKERS = 8
MAX_REDIRECTS = 10
# Seconds after which no other page is opened: the report must come out well within the
# 30 minutes of the weekly job.
TIME_BUDGET = 600
# A row of resources.csv is worth reading again after this long.
STALE_AFTER = timedelta(days=365)
# No contact address and no GitHub token: these are third-party sites.
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; link-check)", "Accept": "*/*"}


@dataclass(frozen=True)
class Page:
  """The outcome for one address; `where` names the cells that hold it."""
  url: str
  where: tuple
  status: str
  detail: str = ""


def collect(root="."):
  """`{url: ["file: id (column)", ...]}` over the curated files, sorted by URL."""
  found = defaultdict(list)
  for name, (key, columns) in PAGE_FIELDS.items():
    with open(os.path.join(root, name), newline="", encoding="utf-8") as f:
      for row in csv.DictReader(f):
        for column in columns:
          for url in re.split(r"[|\s]+", row[column] or ""):
            place = f"{name}: {row[key]} ({column})"
            if url.startswith(("http://", "https://")) and place not in found[url]:
              found[url].append(place)
  return {url: found[url] for url in sorted(found) if found[url]}


def _address(url):
  """What makes two URLs the same page here: not the scheme, `www.`, the case of
  the host, a default port, a trailing slash or the fragment."""
  parts = urlsplit(url)
  host = (parts.hostname or "").removeprefix("www.")
  port = None if parts.port == {"http": 80, "https": 443}.get(parts.scheme) else parts.port
  return host, port, parts.path.rstrip("/"), parts.query


class _Session(requests.Session):
  """A session that stops at the headers. Even with `allow_redirects=False`, requests
  prepares the next request of a redirect, and reads its whole body to do so."""

  def get_redirect_target(self, resp):
    return None


def _has_proxy(url):
  return bool(select_proxy(url, get_environ_proxies(url)))


def _host_is_unknown(error):
  """The name does not exist, as opposed to a resolver that did not answer."""
  seen = set()
  while error is not None and id(error) not in seen:
    seen.add(id(error))
    if isinstance(error, socket.gaierror):
      return error.errno in (socket.EAI_NONAME, getattr(socket, "EAI_NODATA", errno.ENOENT))
    # requests keeps the urllib3 error in `args`, and urllib3 keeps its own in `reason`.
    nested = [getattr(error, "reason", None), *getattr(error, "args", ())]
    error = (next((e for e in nested if isinstance(e, BaseException)), None)
             or error.__cause__ or error.__context__)
  return False


def check(url):
  """`(status, detail)` of one address. Follows the redirects itself, to tell a
  permanent one from a temporary one, and never downloads a body."""
  current, permanent = url, False
  try:
    for _ in range(MAX_REDIRECTS + 1):
      with _Session() as session, session.get(
          current, headers=HEADERS, timeout=TIMEOUT, stream=True,
          allow_redirects=False) as response:
        code, location = response.status_code, response.headers.get("Location")
      if code not in (301, 302, 303, 307, 308) or not location:
        break
      target = urljoin(current, location)
      if urlsplit(target).scheme not in ("http", "https"):
        return UNCERTAIN, "redirect to an address that is not http(s)"
      # A permanent change of scheme alone does not make a later detour permanent.
      permanent = permanent or (code in (301, 308) and _address(target) != _address(current))
      current = target
    else:
      return UNCERTAIN, "too many redirects"
  except (requests.RequestException, ValueError) as error:
    # Behind a proxy, the name that failed here is the proxy's, never the page's.
    if _host_is_unknown(error) and not _has_proxy(current):
      return GONE, f"{urlsplit(current).hostname} does not exist"
    return UNCERTAIN, type(error).__name__
  if code in (404, 410):
    return GONE, str(code)
  if not 200 <= code < 300:
    return UNCERTAIN, str(code)
  old, new = _address(url), _address(current)
  to_home = bool(old[2]) and not new[2]
  if old != new and (permanent or to_home):
    return MOVED, requote_uri(current)  # the site chose it: no space, < > or backtick
  return OK, ""


def _check_host(urls, deadline):
  """One host at a time, one page at a time. A page that looks gone is asked twice."""
  outcomes = {}
  for url in urls:
    if time.monotonic() >= deadline:
      outcomes[url] = (UNCERTAIN, NOT_OPENED)
      continue
    status, detail = check(url)
    if status == GONE:
      status, detail = check(url)
    outcomes[url] = (status, detail)
  return outcomes


def check_all(places):
  """The `Page` of each address of `collect`, in the same order."""
  hosts = defaultdict(list)
  for url in places:
    hosts[urlsplit(url).hostname].append(url)
  outcomes = {}
  deadline = time.monotonic() + TIME_BUDGET
  with ThreadPoolExecutor(WORKERS) as pool:
    for result in pool.map(lambda urls: _check_host(urls, deadline), hosts.values()):
      outcomes.update(result)
  return [Page(url, tuple(where), *outcomes[url]) for url, where in places.items()]


def _checked_on(text, today):
  """The date of a `checked_at` cell, or None when it is not a past YYYY-MM-DD date."""
  try:
    day = date.fromisoformat(text)
  except ValueError:
    return None
  return day if day.isoformat() == text and day <= today else None


def stale_rows(today, path=resources.RESOURCES_PATH):
  """`(id, reason)` of the active rows to read again: first those whose `checked_at`
  says nothing, then those not read for `STALE_AFTER`, oldest first."""
  unusable, stale = [], []
  with open(path, newline="", encoding="utf-8") as f:
    for row in csv.DictReader(f):
      if row["status"] == "discontinued":
        continue
      text = row["checked_at"] or ""
      day = _checked_on(text, today)
      if day is None:
        unusable.append((row["id"], f"Unusable check date ({text})" if text else "No check date"))
      elif day < today - STALE_AFTER:
        stale.append((day, row["id"]))
  return sorted(unusable) + [(id_, f"Not checked since {day}") for day, id_ in sorted(stale)]


def report_lines(pages, stale):
  """The lines of the report section. Uncertain pages are left out: they change from
  one run to the next, and would edit the rolling issue every week for nothing."""
  lines = []
  for page in pages:
    if page.status == GONE:
      lines.append(f"- Gone ({page.detail}): <{page.url}> in {', '.join(page.where)}")
  for page in pages:
    if page.status == MOVED:
      lines.append(f"- Moved: <{page.url}> to <{page.detail}> in {', '.join(page.where)}")
  if any(page.detail == NOT_OPENED for page in pages):
    lines.append("- Incomplete: some pages were not opened in time, the job log lists them")
  lines += [f"- {reason}: `{id_}` in resources.csv" for id_, reason in stale]
  return lines


def run(root=".", today=None):
  """Check every page; log the uncertain ones and return the report lines."""
  start = time.monotonic()
  pages = check_all(collect(root))
  seconds = time.monotonic() - start
  uncertain = [page for page in pages if page.status == UNCERTAIN]
  print(f"🔗 {len(pages)} pages checked in {seconds:.0f} s, {len(uncertain)} uncertain")
  for page in uncertain:
    print(f"   {page.detail}: {page.url}")
  return report_lines(pages, stale_rows(today or date.today(),
                                        os.path.join(root, "resources.csv")))
