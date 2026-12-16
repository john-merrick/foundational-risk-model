"""OCR for documents whose embedded text is unreadable (``pdftotext`` returns undecodable glyphs or nothing).

Each page is rendered with ``pdftoppm -r 200 -gray`` and read with ``tesseract --psm 4`` (keeps table rows on one
line; ``preserve_interword_spaces`` keeps column gaps). Only pages whose own ``pdftotext`` text is unreadable are
OCR'd; readable pages are left as they are. Documents longer than ``FULL_OCR_MAX_PAGES`` are first read at 80 dpi to
rank pages with the extraction page locator (``arf.extract.locate``), and only the financial-report span around the
primary statements and key notes is OCR'd at 200 dpi.

Results: page files ``pages/{ids_id}/{page:04d}.txt`` are overwritten, ``_done.json`` records the OCR'd pages (so the
``pdftotext`` cache is not rebuilt over them), and ``data/asx/docs/ocr.csv`` logs every OCR'd document; ``index.csv``
column ``ocr`` is 1 for those documents.
"""
from __future__ import annotations

import csv
import json
import re
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import DOCS_DIR, TODAY

TESSERACT = "/opt/homebrew/bin/tesseract"
OCR_LOG = DOCS_DIR / "ocr.csv"
OCR_COLUMNS = ["ids_id", "ticker", "pages_total", "pages_ocr", "selection", "engine", "date"]
FULL_OCR_MAX_PAGES = 200
UNREADABLE_WORDS_PER_1K = 5.0
_COMMON = re.compile(r"\b(the|and|of|to|in|for|year|ended)\b", re.I)


def words_per_1k(text: str) -> float:
    """Common English words per 1,000 characters (~0 for undecodable glyph text)."""
    return 1000 * len(_COMMON.findall(text)) / max(1, len(text))


def page_unreadable(text: str) -> bool:
    """A page needs OCR when it has little text or its text is not English-like."""
    return len(text.strip()) < 200 or words_per_1k(text) < UNREADABLE_WORDS_PER_1K


def ocr_page(pdf: Path, page: int, dpi: int = 200, psm: int = 4) -> str:
    with tempfile.TemporaryDirectory() as tmp:
        stem = Path(tmp) / "p"
        subprocess.run(["pdftoppm", "-r", str(dpi), "-gray", "-png", "-f", str(page), "-l", str(page), "-singlefile",
                        str(pdf), str(stem)], check=True, capture_output=True)
        res = subprocess.run([TESSERACT, f"{stem}.png", "stdout", "--psm", str(psm), "-c",
                              "preserve_interword_spaces=1"], capture_output=True, check=True)
    return res.stdout.decode("utf-8", errors="replace")


def span_pages(fast_pages: list[str]) -> list[int]:
    """1-based pages to OCR in a long document: from just before the first primary statement located in a fast
    low-resolution read to just after the last located statement/key note."""
    from ..extract.locate import flat, select_pages
    chosen = flat(select_pages(fast_pages, wide=True))
    if not chosen:
        return list(range(1, len(fast_pages) + 1))
    lo, hi = max(1, min(chosen) - 3), min(len(fast_pages), max(chosen) + 2)
    return list(range(lo, hi + 1))


def ocr_document(pdf: Path, pages_dir: Path, workers: int = 4) -> dict:
    """OCR the unreadable pages of one document in place; returns a summary (pages OCR'd, selection rule)."""
    files = sorted(pages_dir.glob("[0-9]*.txt"))
    texts = [f.read_text(errors="replace") for f in files]
    n = len(texts)
    bad = [i for i, t in enumerate(texts, 1) if page_unreadable(t)]
    selection = "unreadable_pages"
    with ThreadPoolExecutor(workers) as ex:
        if n > FULL_OCR_MAX_PAGES:
            fast = list(texts)
            for i, t in zip(bad, ex.map(lambda p: ocr_page(pdf, p, dpi=80, psm=3), bad)):
                fast[i - 1] = t
            keep = set(span_pages(fast))
            bad = [p for p in bad if p in keep]
            selection = f"unreadable_pages_in_span_{min(keep)}-{max(keep)}"
        for p, t in zip(bad, ex.map(lambda p: ocr_page(pdf, p), bad)):
            (pages_dir / f"{p:04d}.txt").write_text(t)
    done = pages_dir / "_done.json"
    meta = json.loads(done.read_text()) if done.exists() else {"pages": n}
    meta.update({"ocr_pages": bad, "ocr_engine": "tesseract-psm4-200dpi"})
    done.write_text(json.dumps(meta))
    return {"pages_total": n, "pages_ocr": len(bad), "selection": selection}


def load_log() -> dict[str, dict]:
    if not OCR_LOG.exists():
        return {}
    with OCR_LOG.open() as f:
        return {r["ids_id"]: r for r in csv.DictReader(f)}


def record(ids_id: str, ticker: str, summary: dict) -> None:
    rows = load_log()
    rows[ids_id] = {"ids_id": ids_id, "ticker": ticker, **summary, "engine": "tesseract-psm4-200dpi", "date": TODAY}
    with OCR_LOG.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=OCR_COLUMNS)
        w.writeheader()
        w.writerows(sorted(rows.values(), key=lambda r: (r["ticker"], r["ids_id"])))
