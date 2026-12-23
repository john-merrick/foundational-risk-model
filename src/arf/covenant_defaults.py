"""Class default covenants (SPEC_v2 §4.2), derived once from the disclosed covenants and frozen.

For each covenant class × metric: the most frequently disclosed basis (unspecified bases are mapped to the metric's
default basis first), and the median threshold within that basis, rounded to 0.1x (cover, leverage) or 1 percentage
point (gearing). Classes with fewer than `MIN_DISCLOSURES` numeric disclosures of a metric get no default (the
engine then applies the v1 generic threshold). Each company-report counts once per metric and basis (the tightest
threshold), so companies that repeat the same covenant every year are weighted by years disclosed.

`uv run python -m arf.covenant_defaults` writes `data/universe/covenant_defaults.csv` and refuses to overwrite it.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

from .engine_v2 import BASIS_COLUMN, DIRECTION, load_covenants

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data/universe/covenant_defaults.csv"
MIN_DISCLOSURES = 5
DEFAULT_BASIS = {"interest_cover": "ebitda_interest", "leverage": "net_debt_ebitda", "gearing": "net_debt_assets"}


def derive(cov: pd.DataFrame, classes: pd.Series) -> pd.DataFrame:
    c = cov.assign(covenant_class=cov["ticker"].map(classes)).dropna(subset=["covenant_class"])
    c = c[c["covenant_class"].ne("financial")].copy()
    known = c["basis"].isin([b for m in BASIS_COLUMN.values() for b in m]) & c["basis"].ne("unspecified")
    c["basis"] = c["basis"].where(known, c["metric"].map(DEFAULT_BASIS))
    keys = ["ticker", "report_date", "covenant_class", "metric", "basis"]
    floor = c["metric"].map(DIRECTION).eq("min")  # tightest covenant per report: highest floor, lowest ceiling
    per_report = pd.concat([c[floor].groupby(keys)["threshold"].max(),
                            c[~floor].groupby(keys)["threshold"].min()]).reset_index()
    rows = []
    for (cls, m), g in per_report.groupby(["covenant_class", "metric"]):
        if len(g) < MIN_DISCLOSURES:
            continue
        basis = g["basis"].value_counts().idxmax()
        x = g.loc[g["basis"].eq(basis), "threshold"]
        thr = round(x.median(), 2 if m == "gearing" else 1)
        rows.append(dict(covenant_class=cls, metric=m, basis=basis, threshold=thr, n_disclosures=len(g),
                         n_basis=len(x), n_companies=g["ticker"].nunique(), p25=round(x.quantile(.25), 3),
                         p75=round(x.quantile(.75), 3)))
    return pd.DataFrame(rows)


def main():
    if OUT.exists() and "--force" not in sys.argv:
        raise SystemExit(f"{OUT} exists and is frozen (SPEC_v2 §4.2); not overwriting")
    classes = pd.read_csv(ROOT / "data/universe/covenant_class.csv", dtype={"ticker": str}).set_index("ticker")[
        "covenant_class"]
    d = derive(load_covenants(ROOT), classes)
    d.to_csv(OUT, index=False)
    print(d.to_string(index=False))


if __name__ == "__main__":
    main()
