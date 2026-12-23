"""Macro regime sensitivity (exploratory): does the macro path change the model's stress probabilities, and which tests?

At a cutoff, every origin is scored under macro scenarios whose 2-year windows are drawn only from a chosen set of
historical months (`REGIMES`), instead of uniformly from all history (the backtest default). Same fine-tuned model,
same seed, same origins. Outputs mean p₂ by regime, per-rule shares, by covenant class, and the rank correlation of
company scores across regimes, to `output/v2/macro_sensitivity_<cutoff>.json`.

`uv run python -m arf.macro_sensitivity 2024-10-31`
"""
from __future__ import annotations

import json
import sys

import numpy as np
import pandas as pd

from . import backtest_v2 as B
from . import engine_v2 as E
from . import features as F_
from . import train as T
from .halfyear import frames_v2_at
from .sample import sample_paths

# anchor months a: step k uses the 12-month macro values to month a + 12k
REGIMES = {
    "all_history": None,
    "gfc": ("2007-06-30", "2008-03-31"),       # step 1 ≈ mid-2008 to Mar-2009, step 2 ≈ 2009-10
    "covid": ("2019-03-31", "2019-09-30"),     # step 1 ≈ Mar–Sep 2020
    "rate_hikes": ("2021-05-31", "2022-04-30"),  # step 1 ≈ mid-2022 to Apr-2023 (RBA tightening)
    "benign": ("2016-01-31", "2017-06-30"),    # step 1 ≈ 2017–18
}


def regime_paths(series, cutoff, n, horizon, seed, window):
    macro = F_.load_macro(B.ROOT / "data")
    m = macro[macro["available_date"] <= pd.Timestamp(cutoff)]
    rng = np.random.default_rng(seed)
    out = {}
    for country, g in m.groupby("country"):
        wide = g.pivot_table(index="period_end", columns="series", values="value", aggfunc="last")
        wide = wide.reindex(columns=series).sort_index()
        months = wide.index
        ok = [i for i in range(len(months)) if i + 12 * horizon < len(months)]
        if window is not None:
            lo, hi = pd.Timestamp(window[0]), pd.Timestamp(window[1])
            ok = [i for i in ok if lo <= months[i] <= hi]
        if not ok:
            return None
        pick = rng.choice(ok, size=n, replace=True)
        out[country] = np.stack([wide.iloc[[a + 12 * k for k in range(1, horizon + 1)]].to_numpy(float) for a in pick])
    return out


def run(cutoff: str) -> dict:
    c = pd.Timestamp(cutoff)
    fc = frames_v2_at(c, B.ROOT / "data")
    orig = B.origins(fc, c)
    model, tok, _ = T.load_checkpoint(B.finetune_v2(c))
    h = fc.assign(company=fc["company"] + "|" + fc["period"])
    h = h[h["company"].isin(set(orig["company"] + "|" + orig["period"]))]
    h = F_.attach_macro(h, F_.load_macro(B.ROOT / "data"), c, tok.macro_series)
    at_risk = ~E.breach(orig, B.covenants(), B.defaults(),
                        fc.set_index(["company", "seq"]).reindex(list(zip(orig["company"], orig["seq"] - 2)))
                        .reset_index(drop=True)).to_numpy()
    ar = set(orig.loc[at_risk, "company"])
    cls = orig.set_index("company")["covenant_class"]
    res, scores, macro_means = {}, {}, {}
    for name, win in REGIMES.items():
        mp = regime_paths(tok.macro_series, c, B.N_PATHS, B.HORIZON, B.SEED, win)
        if mp is None:  # window not yet public at this cutoff
            continue
        macro_means[name] = dict(zip(tok.macro_series, np.nanmean(mp["AU"][:, 0, :], axis=0).round(3).tolist()))
        paths = sample_paths(model, tok, h, mp, B.N_PATHS, B.HORIZON, seed=B.SEED, half=True)
        paths["company"] = paths["company"].str.split("|").str[0]
        p = E.path_breach_probability(paths, B.HORIZON, B.classes(), c, B.covenants(), B.defaults())
        p = p[p.index.isin(ar)]
        scores[name] = p["p_breach_2y"]
        rules = {k[7:]: round(float(v), 4) for k, v in p.filter(like="p_rule_").mean().items() if v > 0}
        res[name] = dict(mean_p2y=round(float(p["p_breach_2y"].mean()), 4), rules=rules,
                         by_class=p.groupby(cls.reindex(p.index))["p_breach_2y"].mean().round(4).to_dict())
    s = pd.DataFrame(scores)
    out = dict(cutoff=cutoff, n_at_risk=len(s), regimes=res, macro_step1_au=macro_means,
               rank_corr=s.corr(method="spearman").round(3).to_dict(),
               top_movers_gfc_vs_benign=(s["gfc"] - s["benign"]).sort_values(ascending=False).head(8).round(3).to_dict()
               if {"gfc", "benign"} <= set(s) else {})
    (B.ROOT / f"output/v2/macro_sensitivity_{cutoff}.json").write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    print(json.dumps(run(sys.argv[1]), indent=1))
