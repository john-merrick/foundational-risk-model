"""ASX document pipeline: universe, announcement lists, periodic-report selection and download (SPEC §3, §4.1).

Sources (all public ASX pages, accessed from 2026-12-16):
- Historical announcement lists: https://www.asx.com.au/asx/v2/statistics/announcements.do
  (``by=asxCode`` for the current holder of a code, ``by=issuerId`` for delisted holders).
- Announcement documents: https://www.asx.com.au/asx/v2/statistics/displayAnnouncement.do?display=pdf&idsId=N,
  whose terms page carries the real ``https://announcements.asx.com.au/asxpdf/...pdf`` URL.

This module holds shared paths and a polite, disk-cached HTTP fetcher (throttled, retried with backoff).
"""
from __future__ import annotations

import hashlib
import threading
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "data"
UNIVERSE_DIR = DATA / "universe"
ANN_DIR = DATA / "asx" / "announcements"
DOCS_DIR = DATA / "asx" / "docs"
SCRATCH = ROOT / ".scratch" / "AsxDocs"
CACHE = SCRATCH / "cache"

USER_AGENT = "ASX Risk Foundation research isaacboorer@localhost"
ASX_BASE = "https://www.asx.com.au"
ANN_PAGE = ASX_BASE + "/asx/v2/statistics/announcements.do"
DISPLAY_URL = ASX_BASE + "/asx/v2/statistics/displayAnnouncement.do?display=pdf&idsId={ids_id}"

FIRST_YEAR = 2007
LAST_YEAR = 2026
TODAY = "2026-12-16"


class Fetcher:
    """Throttled HTTP GET with an on-disk cache keyed by URL.

    ``min_interval`` seconds between network requests (0.5 s = ASX limit of 2 requests/s), shared by all threads.
    ``max_age`` (seconds) lets callers refresh cached pages that can still change (e.g. the current year's list).
    """

    def __init__(self, min_interval: float = 0.5, cache_dir: Path = CACHE, retries: int = 5):
        self.min_interval = min_interval
        self.cache_dir = cache_dir
        self.retries = retries
        self.session = requests.Session()
        self.session.headers["User-Agent"] = USER_AGENT
        self._lock = threading.Lock()
        self._last = 0.0
        self.network_requests = 0

    def cache_path(self, url: str, suffix: str = ".html") -> Path:
        h = hashlib.sha1(url.encode()).hexdigest()
        return self.cache_dir / h[:2] / (h + suffix)

    def _wait_turn(self) -> None:
        with self._lock:
            delay = self._last + self.min_interval - time.monotonic()
            if delay > 0:
                time.sleep(delay)
            self._last = time.monotonic()

    def get_bytes(self, url: str, timeout: float = 120) -> bytes:
        """Uncached GET with throttle and exponential backoff on errors / 429 / 5xx."""
        err: Exception | None = None
        for attempt in range(self.retries):
            self._wait_turn()
            self.network_requests += 1
            try:
                r = self.session.get(url, timeout=timeout)
                if r.status_code == 200:
                    return r.content
                err = RuntimeError(f"HTTP {r.status_code} for {url}")
                if r.status_code in (400, 403, 404, 410):
                    break
            except requests.RequestException as e:
                err = e
            time.sleep(min(60.0, 2.0 * 2**attempt))
        raise err or RuntimeError(url)

    def get_text(self, url: str, max_age: float | None = None) -> str:
        """Cached GET returning decoded text; refetch if the cached copy is older than ``max_age`` seconds."""
        p = self.cache_path(url)
        if p.exists() and (max_age is None or time.time() - p.stat().st_mtime < max_age):
            return p.read_text(encoding="utf-8", errors="replace")
        text = self.get_bytes(url).decode("utf-8", errors="replace")
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(".tmp")
        tmp.write_text(text, encoding="utf-8")
        tmp.replace(p)
        return text
