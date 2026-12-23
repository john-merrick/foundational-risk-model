"""Command line: ``uv run python -m arf.asx.cli universe|announcements|select|download|pages|ocr [--period h1]``.

``--period h1`` runs select/download/pages/ocr for half-year (interim) reports (``index_h1.csv``, SPEC_v2 §5)
instead of full-year documents. All steps are resumable: pages and PDFs are cached on disk, so reruns only fetch
what is missing.
"""
from __future__ import annotations

import argparse
import logging
import sys

import pandas as pd

from . import ANN_DIR, UNIVERSE_DIR, Fetcher
from . import announcements as ann

log = logging.getLogger("arf.asx")


def ann_sources() -> pd.DataFrame:
    """(ticker, code, issuer_id, file) to crawl: current codes of the universe plus curated issuer rows.

    ``data/universe/issuers.csv`` lists codes read by ASX issuer id (delisted distress cases); ``issuer_id`` blank
    means "current holder of the code". ``file`` is the announcements file stem: the code, or ``CODE_ISSUERID``
    when the code now belongs to a different company in the universe (e.g. SGH: Slater & Gordon vs SGH Ltd).
    """
    uni = pd.read_csv(UNIVERSE_DIR / "universe.csv", dtype=str).fillna("")
    extra_p = UNIVERSE_DIR / "issuers.csv"
    extra = pd.read_csv(extra_p, dtype=str).fillna("") if extra_p.exists() else pd.DataFrame(
        columns=["ticker", "code", "issuer_id", "file"])
    cur = pd.DataFrame({"ticker": uni.ticker, "code": uni.ticker, "issuer_id": "", "file": uni.ticker})
    cur = cur[~cur.file.isin(extra.file)]  # curated rows take precedence (delisted distress codes)
    cols = ["ticker", "code", "issuer_id", "file"]
    return pd.concat([cur[cols], extra[cols]], ignore_index=True).drop_duplicates()


def cmd_universe(args, fetcher: Fetcher) -> None:
    from . import universe
    u = universe.build(fetcher)
    log.info("universe.csv: %d rows; groups %s", len(u), u.group.value_counts().to_dict())


def cmd_announcements(args, fetcher: Fetcher) -> None:
    src = ann_sources()
    if args.codes:
        src = src[src.code.isin(args.codes) | src.file.isin(args.codes)]
    fail_p = ANN_DIR / "_failed_years.csv"
    failed = pd.read_csv(fail_p, dtype=str) if fail_p.exists() else pd.DataFrame(columns=["file", "year"])
    for i, r in enumerate(src.itertuples(), 1):
        rows, bad = ann.crawl(fetcher, r.code, issuer_id=r.issuer_id or None)
        ann.write_csv(rows, ANN_DIR / f"{r.file}.csv")
        failed = pd.concat([failed[failed.file != r.file],
                            pd.DataFrame({"file": r.file, "year": [str(y) for y in bad]})], ignore_index=True)
        failed.to_csv(fail_p, index=False)
        log.info("[%d/%d] %s (issuer %s): %d announcements%s; %d requests so far", i, len(src), r.file,
                 r.issuer_id or "current", len(rows), f"; FAILED years {bad}" if bad else "",
                 fetcher.network_requests)
    from .universe import load_code_changes
    uni = pd.read_csv(UNIVERSE_DIR / "universe.csv", dtype=str).fillna("")
    delisted = set(uni.ticker[uni.source.str.startswith("distress case")])
    changes = load_code_changes().sort_values(["ticker", "changed_on"])
    changes["after"] = changes.groupby("ticker").changed_on.shift().fillna("")
    for r in changes.itertuples():
        if args.codes and r.ticker not in args.codes and r.former_code not in args.codes:
            continue
        if r.ticker in delisted:  # the entity API only finds companies by their current code
            log.warning("former code %s of delisted %s: no entity-API history", r.former_code, r.ticker)
            continue
        try:
            rows = ann.former_code_rows(fetcher, r.ticker, r.former_code, before=r.changed_on, after=r.after)
        except LookupError as e:  # entity no longer searchable (delisted)
            log.warning("former code %s of %s: %s", r.former_code, r.ticker, e)
            continue
        ann.write_csv(rows, ANN_DIR / f"{r.former_code}.csv")
        log.info("former code %s of %s (entity API): %d announcements %s..%s", r.former_code, r.ticker, len(rows),
                 rows[0]["date"] if rows else "", rows[-1]["date"] if rows else "")


def cmd_select(args, fetcher: Fetcher) -> None:
    from . import docs
    docs.select_all_h1() if args.period == "h1" else docs.select_all()


def cmd_download(args, fetcher: Fetcher) -> None:
    from . import docs
    (docs.download_all_h1 if args.period == "h1" else docs.download_all)(fetcher, tickers=args.codes)


def cmd_pages(args, fetcher: Fetcher) -> None:
    from . import docs
    (docs.extract_all_h1 if args.period == "h1" else docs.extract_all)(tickers=args.codes, workers=args.workers)


def cmd_ocr(args, fetcher: Fetcher) -> None:
    from . import docs
    ids = (docs.ocr_all_h1 if args.period == "h1" else docs.ocr_all)(tickers=args.codes, workers=args.workers)
    log.info("OCR'd %d documents: %s", len(ids), " ".join(ids))


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="arf.asx.cli")
    p.add_argument("command", choices=["universe", "announcements", "select", "download", "pages", "ocr"])
    p.add_argument("--codes", nargs="*", help="restrict to these codes/tickers")
    p.add_argument("--interval", type=float, default=0.5, help="seconds between ASX requests (>= 0.5)")
    p.add_argument("--workers", type=int, default=6, help="parallel pdftotext processes (pages)")
    p.add_argument("--period", choices=["fy", "h1"], default="fy",
                   help="document set for select/download/pages/ocr: full-year (fy) or half-year (h1) reports")
    args = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", stream=sys.stdout)
    fetcher = Fetcher(min_interval=max(0.5, args.interval))
    globals()[f"cmd_{args.command}"](args, fetcher)


if __name__ == "__main__":
    main()
