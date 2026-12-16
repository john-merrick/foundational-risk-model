"""Structural risk score (financial leverage x operating leverage x market cycle).

    uv run python -m leverage_card.structural.cli score         # scores today -> output/structural/risk_scores.csv
    uv run python -m leverage_card.structural.cli reliability   # point-in-time diagnostics 2017H1-2026H1 + report
    uv run python -m leverage_card.structural.cli report        # rebuild the report from saved diagnostics
"""

from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]


def cmd_score(args) -> None:
    from .reliability import current

    args.out.mkdir(parents=True, exist_ok=True)
    tbl = current(args.data, args.macro, args.map, pd.Timestamp(args.as_of), args.tails, args.tails / "library.csv")
    tbl.to_csv(args.out / "risk_scores.csv", index=False)
    pd.set_option("display.width", 240)
    cols = ["ticker", "in_distress_now", "bank_leverage", "bank_cover", "dol_down", "rstar", "binding", "beta", "dtd",
            "own_24m", "lib_24m", "ttc_6m", "ttc_12m", "ttc_24m", "cur_24m", "dd24_p99", "p99_bank_leverage"]
    print(tbl[cols].round(3).to_string(index=False))


def cmd_reliability(args) -> None:
    from .reliability import point_in_time

    rel = args.out / "reliability"
    rel.mkdir(parents=True, exist_ok=True)
    origins = list(range(2 * 2017, 2 * 2026 + 1))
    lib = args.tails / "library.csv"
    res = point_in_time(args.data, args.macro, args.map, origins, tails_dir=args.tails, lib_path=lib)
    for name, df in res.items():
        df.to_csv(rel / f"{name}.csv", index=False)
    # sensitivity: beta from own data only (no shrinkage towards 1)
    own_beta = point_in_time(args.data, args.macro, args.map, origins, verbose=False, tails_dir=args.tails, lib_path=lib,
                             beta_prior_obs=0.0)
    own_beta["diagnostics"].to_csv(rel / "diagnostics_beta_own.csv", index=False)
    cmd_report(args)


def cmd_report(args) -> None:
    from .report import build

    print(build(args.out, args.data, args.macro, args.map, ROOT / "output" / "gen", args.tails))


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("command", choices=["score", "reliability", "report"])
    p.add_argument("--data", type=Path, default=ROOT / "data" / "raw")
    p.add_argument("--macro", type=Path, default=ROOT / "data" / "macro")
    p.add_argument("--map", type=Path, default=ROOT / "data" / "structural" / "market_map.csv")
    p.add_argument("--tails", type=Path, default=ROOT / "data" / "tails")
    p.add_argument("--out", type=Path, default=ROOT / "output" / "structural")
    p.add_argument("--as-of", default=pd.Timestamp.now().normalize().isoformat())
    args = p.parse_args()
    {"score": cmd_score, "reliability": cmd_reliability, "report": cmd_report}[args.command](args)


if __name__ == "__main__":
    main()
