"""v3 evaluation (SPEC_v3 §8–§11) → `output/v3/backtest/summary.json`, `scores.csv`.

`uv run python -m arf.evaluate_v3`
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

from . import backtest_v2 as B2
from . import backtest_v3 as B3
from . import engine_v2 as E
from . import features as F_
from . import metrics
from . import pipeline as P
from .exploratory import bootstrap_auc_diff

ROOT = Path(__file__).resolve().parents[2]
OUT = B3.OUT
NONFIN = ("corporate", "resources", "infrastructure", "utility")
ABLATIONS = {"no rate pass-through": "p_nopass", "no EBITDA fill in paths": "p_nofill",
             "uniform macro scenarios": "p_uniform", "no post-period event tokens": "p_noevents"}


def _read(variant: str) -> pd.DataFrame:
    files = sorted((OUT / variant).glob("cutoff_*.parquet"))
    return pd.concat([pd.read_parquet(f) for f in files], ignore_index=True) if files else pd.DataFrame()


def onset_dates(d: pd.DataFrame, final: pd.DataFrame, events: pd.DataFrame, cases) -> np.ndarray:
    """First onset date after the cutoff within 2 years: earliest of a stressed later frame's period end and a
    distress event / verified case date (NaT if none)."""
    ev = events.assign(date=pd.to_datetime(events["date"]))
    ev = ev[ev["event_type"].isin(("administration", "covenant", "going_concern"))]
    ev_by = {c: g for c, g in ev.groupby("company")}
    case_by = {} if cases is None else {c: pd.to_datetime(g["event_date"]) for c, g in cases.groupby("company")}
    fr = final.assign(period_end=pd.to_datetime(final["period_end"]))
    fr_by = {c: g[g["breach"]] for c, g in fr.groupby("company")}
    out = []
    for co, grp, e, c in zip(d["company"], d["group"], pd.to_datetime(d["period_end"]), pd.to_datetime(d["cutoff"])):
        end = e + pd.DateOffset(years=2)
        cand = []
        g = fr_by.get(co)
        if g is not None:
            cand += list(g.loc[(g["period_end"] > e) & (g["period_end"] <= end), "period_end"])
        eg = ev_by.get(co)
        if eg is not None:
            w = eg[(eg["date"] > c) & (eg["date"] <= end)]
            if grp in ("bank", "insurer", "divfin"):
                w = w[w["event_type"].eq("administration")]
            cand += list(w["date"])
        cd = case_by.get(co)
        if cd is not None:
            cand += list(cd[(cd > c) & (cd <= end)])
        out.append(min(cand) if cand else pd.NaT)
    return pd.to_datetime(pd.Series(out, dtype="object")).to_numpy()


@lru_cache(maxsize=1)
def scores() -> pd.DataFrame:
    d = _read("main")
    final = B3.final_frames("main")
    events, cases = P.events_table(), P.cases_table()
    labs = []
    for c, g in d.groupby("cutoff"):
        labs.append(B3.origin_labels(g, pd.Timestamp(c), final, events, cases))
    d = pd.concat([d, pd.concat(labs).reindex(d.index)], axis=1)
    d["at_risk"] = ~d["breach_at_origin"].astype(bool)
    d["onset_date"] = onset_dates(d, final, events, cases)
    # v2 model (stored raw scores) on the same origins, v3 labels, v3 calibration
    v2 = pd.concat([pd.read_parquet(f) for f in sorted(B2.OUT.glob("cutoff_*.parquet"))], ignore_index=True)
    v2 = v2[["cutoff", "company", "model_raw_2y"]].rename(columns={"model_raw_2y": "raw_v2"})
    d = d.merge(v2.assign(cutoff=pd.to_datetime(v2["cutoff"])), on=["cutoff", "company"], how="left")
    d["p_v2"] = np.nan
    for c, g in d.groupby("cutoff"):
        ok = g["raw_v2"].notna()
        if ok.any():
            d.loc[g.index[ok], "p_v2"] = B2.calibrate(g.loc[ok, "raw_v2"].to_numpy(float), g.loc[ok, "at_risk"].to_numpy(),
                                                      pd.DataFrame(columns=["cutoff", "p_raw", "onset_2y"]),
                                                      g["hist_base_rate"].iloc[0])[0]
    return d


def evaluable(d: pd.DataFrame) -> pd.DataFrame:
    return d[d["at_risk"] & d["complete_2y"].astype(bool)].reset_index(drop=True)


def _auc(e, col):
    ok = e[col].notna()
    return metrics.auc(e.loc[ok, col].to_numpy(float), e.loc[ok, "onset_2y"].astype(bool).to_numpy())


def _brier(e, col):
    ok = e[col].notna()
    return metrics.brier(e.loc[ok, col].to_numpy(float), e.loc[ok, "onset_2y"].astype(bool).to_numpy())


# ---- §8 ------------------------------------------------------------------------------------------------------------
def criteria(d: pd.DataFrame) -> dict:
    e = evaluable(d)
    y = e["onset_2y"].astype(bool).to_numpy()
    base = float(y.mean())
    gen = pd.concat([pd.read_parquet(f) for f in sorted((OUT / "main").glob("gen_*.parquet"))], ignore_index=True)
    b_sc = bootstrap_auc_diff(e, "p_main", "scorecard_2y")
    pv = e.dropna(subset=["p_v2"]).reset_index(drop=True)
    b_v2 = bootstrap_auc_diff(pv, "p_main", "p_v2")
    gap = e[e["covenant_class"].isin(NONFIN) & e["ebitda_missing_v2"]].reset_index(drop=True)
    c = {
        "1_brier": dict(model=_brier(e, "p_main"), base=base * (1 - base), scorecard=_brier(e, "scorecard_2y")),
        "2_auc_vs_scorecard": dict(model=_auc(e, "p_main"), scorecard=_auc(e, "scorecard_2y"), diff=b_sc["diff"],
                                   ci95=[float(x) for x in b_sc["ci95"]]),
        "3_intervals": dict(cov80=float(gen["hit80"].mean()), cov95=float(gen["hit95"].mean()),
                            n=int(gen["hit80"].notna().sum())),
        "4_vs_v2": dict(n=len(pv), v3=_auc(pv, "p_main"), v2=_auc(pv, "p_v2"), diff=b_v2["diff"],
                        ci95=[float(x) for x in b_v2["ci95"]]),
        "5_gap_parity": dict(n=len(gap), onsets=int(gap["onset_2y"].sum()), model=_auc(gap, "p_main"),
                             scorecard=_auc(gap, "scorecard_2y")),
    }
    c["1_brier"]["passed"] = c["1_brier"]["model"] < min(c["1_brier"]["base"], c["1_brier"]["scorecard"])
    c["2_auc_vs_scorecard"]["passed"] = b_sc["diff"] > 0 and b_sc["ci95"][0] > 0
    c["3_intervals"]["passed"] = abs(c["3_intervals"]["cov80"] - .8) <= .05 and abs(c["3_intervals"]["cov95"] - .95) <= .05
    c["4_vs_v2"]["passed"] = b_v2["diff"] > 0 and b_v2["ci95"][0] > 0
    c["5_gap_parity"]["passed"] = c["5_gap_parity"]["model"] >= c["5_gap_parity"]["scorecard"]
    return dict(n_cutoffs=int(d["cutoff"].nunique()), n_evaluable=len(e), onsets=int(y.sum()), base_rate=base,
                criteria=c, passed=all(v["passed"] for v in c.values()))


def metric_table(e: pd.DataFrame) -> list[dict]:
    rows = []
    for name, col in (("v3 model", "p_main"), ("v3 raw", "raw_main"), ("v2 model (v3 labels)", "p_v2"),
                      ("scorecard (v3 features)", "scorecard_2y"), ("scorecard (v2 features)", "scorecard_v2_2y"),
                      ("Altman Z''", "altman_z2"), ("leverage rank", "leverage_rank")):
        ok = e[col].notna()
        g = e[ok]
        y = g["onset_2y"].astype(bool).to_numpy()
        r = dict(scorer=name, n=int(ok.sum()), auc=metrics.auc(g[col].to_numpy(float), y),
                 auc_within=metrics.auc_within(g[col].to_numpy(float), y, g["cutoff"].astype(str).to_numpy()),
                 top_decile_capture=metrics.top_decile_capture(g[col].to_numpy(float), y, g["cutoff"].astype(str).to_numpy()))
        if col.startswith("p_") or col.startswith("raw") or col.startswith("scorecard"):
            r.update(brier=metrics.brier(g[col].to_numpy(float), y), mean=float(g[col].mean()))
        rows.append(r)
    return rows


# ---- §9 predictability -----------------------------------------------------------------------------------------------
def predictability(d: pd.DataFrame) -> dict:
    e = evaluable(d).copy()
    e["pct"] = e.groupby("cutoff")["p_main"].rank(pct=True)
    e["pct_sc"] = e.groupby("cutoff")["scorecard_2y"].rank(pct=True)
    e["months"] = (pd.to_datetime(e["onset_date"]) - pd.to_datetime(e["cutoff"])).dt.days / 30.44
    neg = e[~e["onset_2y"].astype(bool)]
    out = {}
    # 1. horizon slices
    sl = []
    for lo, hi in ((0, 6), (6, 12), (12, 24)):
        pos = e[e["onset_2y"].astype(bool) & (e["months"] > lo) & (e["months"] <= hi)]
        g = pd.concat([pos, neg])
        y = g["onset_2y"].astype(bool).to_numpy()
        sl.append(dict(window=f"{lo}-{hi}m", onsets=len(pos), auc_model=metrics.auc(g["pct"].to_numpy(), y),
                       auc_scorecard=metrics.auc(g["pct_sc"].to_numpy(), y)))
    out["horizon_auc"] = sl
    # 2. event-time curve (median within-cutoff percentile by months before onset)
    pos = e[e["onset_2y"].astype(bool)].copy()
    pos["bucket"] = pd.cut(pos["months"], [0, 6, 12, 18, 24], labels=["0-6", "6-12", "12-18", "18-24"])
    out["event_time"] = [dict(months_before=str(b), n=len(g), median_pct_model=float(g["pct"].median()),
                              median_pct_scorecard=float(g["pct_sc"].median()))
                         for b, g in pos.groupby("bucket", observed=True)]
    out["event_time_non_onset_median"] = dict(model=float(neg["pct"].median()), scorecard=float(neg["pct_sc"].median()))
    # 3. lead time vs false alarms: episodes = (company, onset date)
    lt = []
    allr = d[d["at_risk"]].copy()
    allr["pct"] = allr.groupby("cutoff")["p_main"].rank(pct=True)
    eps = e[e["onset_2y"].astype(bool)].groupby(["company", "onset_date"]).size().reset_index()[["company", "onset_date"]]
    for q in (0.9, 0.8, 0.7, 0.6):
        leads, caught = [], 0
        for co, od in zip(eps["company"], pd.to_datetime(eps["onset_date"])):
            g = allr[(allr["company"] == co) & (pd.to_datetime(allr["cutoff"]) < od)].sort_values("cutoff")
            if g.empty:
                continue
            flags = (g["pct"] >= q).to_numpy()
            if flags[-1]:
                caught += 1
                k = len(flags) - 1
                while k > 0 and flags[k - 1]:
                    k -= 1
                leads.append((od - pd.Timestamp(g["cutoff"].iloc[k])).days / 30.44)
        flagged = e[e["pct"] >= q]
        lt.append(dict(threshold=f"top {int(round((1 - q) * 100))}%", episodes=len(eps), caught=caught,
                       capture=caught / max(len(eps), 1), median_lead_months=float(np.median(leads)) if leads else None,
                       false_alarm_rate=float((~flagged["onset_2y"].astype(bool)).mean()) if len(flagged) else None))
    out["lead_vs_false_alarm"] = lt
    # 4. CAP / accuracy ratio (within-cutoff percentiles, pooled)
    y = e["onset_2y"].astype(bool).to_numpy()
    order = np.argsort(-e["pct"].to_numpy())
    cum = np.cumsum(y[order]) / y.sum()
    out["cap"] = [dict(population=q, captured=float(cum[int(q * len(cum)) - 1])) for q in (0.1, 0.2, 0.3, 0.5)]
    out["accuracy_ratio"] = dict(model=2 * metrics.auc(e["pct"].to_numpy(), y) - 1,
                                 scorecard=2 * metrics.auc(e["pct_sc"].to_numpy(), y) - 1)
    # 5. gradual vs sudden
    out["gradual_vs_sudden"] = gradual_vs_sudden(e)
    # 6. verified failures
    out["cases"] = case_paths(d)
    return out


def frame_headroom(frames: pd.DataFrame) -> pd.Series:
    t = E.tests_for(frames, B2.covenants(), B2.defaults())
    pos = frames.index.get_indexer(t["frame"])
    vals = np.full(len(t), np.nan)
    for c in t["column"].unique():
        if c in frames:
            m = (t["column"] == c).to_numpy()
            vals[m] = frames[c].to_numpy(float)[pos[m]]
    thr = t["threshold"].to_numpy(float)
    lo = t["metric"].map(E.DIRECTION).eq("min").to_numpy()
    room = np.where(lo, vals - thr, thr - vals) / np.abs(thr)
    return pd.Series(room, index=t["frame"].to_numpy()).groupby(level=0).min().reindex(frames.index)


def gradual_vs_sudden(e: pd.DataFrame) -> list[dict]:
    final = B3.final_frames("main")
    hr = final.assign(h=frame_headroom(final)).set_index(["company", "seq"])["h"]
    g0 = hr.reindex(list(zip(e["company"], e["seq"]))).to_numpy()
    g1 = hr.reindex(list(zip(e["company"], e["seq"] - 2))).to_numpy()
    g2 = hr.reindex(list(zip(e["company"], e["seq"] - 4))).to_numpy()
    kind = np.where(np.isnan(g0) | np.isnan(g1) | np.isnan(g2), "unknown",
                    np.where((g2 > g1) & (g1 > g0), "gradual", "sudden"))
    e = e.assign(kind=kind)
    neg = e[~e["onset_2y"].astype(bool)]
    rows = []
    for k in ("gradual", "sudden", "unknown"):
        pos = e[e["onset_2y"].astype(bool) & (e["kind"] == k)]
        g = pd.concat([pos, neg])
        y = g["onset_2y"].astype(bool).to_numpy()
        rows.append(dict(kind=k, onsets=len(pos), share=len(pos) / max(int(e["onset_2y"].sum()), 1),
                         auc_model=metrics.auc(g["pct"].to_numpy(), y) if len(pos) else None,
                         auc_scorecard=metrics.auc(g["pct_sc"].to_numpy(), y) if len(pos) else None,
                         top_quintile_capture=float((pos["pct"] >= 0.8).mean()) if len(pos) else None))
    return rows


def case_paths(d: pd.DataFrame) -> list[dict]:
    cases = P.cases_table()
    if cases is None:
        return []
    s = d.copy()
    s["pct"] = s[s["at_risk"]].groupby("cutoff")["p_main"].rank(pct=True)
    out = []
    for c in cases.sort_values("event_date").groupby("company").head(1).itertuples(index=False):
        ev = pd.Timestamp(c.event_date)
        g = s[(s["company"] == c.company) & (pd.to_datetime(s["cutoff"]) < ev)].sort_values("cutoff").tail(4)
        if g.empty:
            continue
        out.append(dict(company=c.company, event_date=str(ev.date()), path=[
            dict(cutoff=str(pd.Timestamp(r.cutoff).date()), in_stress=bool(r.breach_at_origin),
                 p2y=None if pd.isna(r.p_main) else float(r.p_main),
                 pct=None if pd.isna(r.pct) else float(r.pct)) for r in g.itertuples()]))
    return out


# ---- §10 leverage and inherent risk ------------------------------------------------------------------------------------
def _dol_pairs(frames: pd.DataFrame) -> pd.DataFrame:
    """Year-on-year DOL per frame vs the same chain's frame one year earlier."""
    f = frames.set_index(["company", "seq"])
    prev = f.reindex(list(zip(frames["company"], frames["seq"] - 2)))
    m0, m1 = prev["ebit_margin"].to_numpy(), frames["ebit_margin"].to_numpy()
    g = np.expm1(frames["rev_growth"].to_numpy())
    ebit_g = (m1 / m0) * (1 + g) - 1
    dol = np.where((m0 > 0.02) & (np.abs(g) > 0.02), ebit_g / g, np.nan)
    return frames.assign(dol=np.clip(dol, -20, 20))


def leverage(d: pd.DataFrame) -> dict:
    out = {}
    final = _dol_pairs(B3.final_frames("main"))
    fk = final.set_index(["company", "seq"])
    rows = []
    for (co, seq, cut), dm in zip(zip(d["company"], d["seq"], pd.to_datetime(d["cutoff"])), d["dol_model"]):
        if pd.isna(dm):
            continue
        hist = final[(final["company"] == co) & (final["seq"] < seq) & (final["seq"] % 2 == seq % 2)
                     & (pd.to_datetime(final["available_date"]) <= cut)]["dol"].dropna()
        realised = fk["dol"].get((co, seq + 2), np.nan)
        rows.append((dm, hist.median() if len(hist) >= 4 else np.nan, realised))
    r = pd.DataFrame(rows, columns=["model", "historical", "realised"])
    sp = lambda a, b: r[[a, b]].dropna().corr(method="spearman").iloc[0, 1]  # noqa: E731
    out["operating_leverage"] = dict(n=len(r), n_hist=int(r["historical"].notna().sum()),
                                     median_model=float(r["model"].median()),
                                     median_historical=float(r["historical"].median()),
                                     rho_model_historical=float(sp("model", "historical")),
                                     rho_model_realised=float(sp("model", "realised")),
                                     rho_historical_realised=float(sp("historical", "realised")))
    # financial leverage: cover elasticity and pass-through response by debt maturity
    nf = d[d["covenant_class"].isin(NONFIN) & d["at_risk"]]
    out["cover_elasticity"] = dict(n=int(nf["cover_elasticity"].notna().sum()),
                                   median=float(nf["cover_elasticity"].median()),
                                   iqr=[float(nf["cover_elasticity"].quantile(.25)), float(nf["cover_elasticity"].quantile(.75))])
    dd = nf.assign(pt=nf["raw_main"] - nf["raw_nopass"], st=pd.cut(nf["o_st_debt_share"], [-0.01, 0.1, 0.4, 1.0],
                                                                  labels=["<10%", "10-40%", ">40%"]))
    out["passthrough_by_maturity"] = [dict(st_debt_share=str(k), n=len(g), mean_change_p2y=float(g["pt"].mean()))
                                      for k, g in dd.groupby("st", observed=True)]
    # inherent risk: predicted spread vs realised error
    gen = pd.concat([pd.read_parquet(f) for f in sorted((OUT / "main").glob("gen_*.parquet"))], ignore_index=True)
    gen["abs_err"] = (gen["observed"] - gen["median"]).abs()
    disp = []
    for feat, g in gen.groupby("feature"):
        g = g.dropna(subset=["spread", "abs_err"])
        g = g.assign(tercile=pd.qcut(g["spread"].rank(method="first"), 3, labels=["low", "mid", "high"]))
        disp.append(dict(feature=feat, n=len(g), rho_spread_error=float(g[["spread", "abs_err"]].corr("spearman").iloc[0, 1]),
                         cov80_by_tercile={str(k): float(v) for k, v in g.groupby("tercile", observed=True)["hit80"].mean().items()}))
    out["dispersion"] = disp
    # structural decomposition
    e = evaluable(d).dropna(subset=["headroom_med", "headroom_iqr", "p_main"]).reset_index(drop=True)
    e["z"] = e["headroom_med"] / (e["headroom_iqr"] / 1.349).replace(0, np.nan)
    e = e.dropna(subset=["z"]).reset_index(drop=True)
    y = e["onset_2y"].astype(int).to_numpy()
    xz, xp = -e["z"].clip(-20, 20).to_numpy(), B2._logit(e["p_main"])
    out["structural"] = dict(n=len(e), auc_z=metrics.auc(xz, y.astype(bool)), auc_model=metrics.auc(xp, y.astype(bool)),
                             **_coef_boot(np.c_[xz, xp], y, e["company"].to_numpy(), ("z", "model")))
    out["macro_beta"] = macro_beta(d)
    return out


def _coef_boot(x, y, comp, names, n=500, seed=0):
    fit = lambda ix: LogisticRegression(C=1e6, max_iter=2000).fit((x[ix] - x.mean(0)) / x.std(0), y[ix]).coef_[0]  # noqa: E731
    uniq = np.unique(comp)
    idx = {c: np.flatnonzero(comp == c) for c in uniq}
    rng = np.random.default_rng(seed)
    b = np.array([fit(np.concatenate([idx[c] for c in rng.choice(uniq, len(uniq))])) for _ in range(n)])
    pt = fit(np.arange(len(y)))
    return {f"coef_{nm}_std": dict(coef=float(pt[i]), ci95=[float(np.quantile(b[:, i], .025)), float(np.quantile(b[:, i], .975))])
            for i, nm in enumerate(names)}


def macro_beta(d: pd.DataFrame) -> dict:
    """Model-implied revenue betas (from scenario variation) vs each company's historical betas (frames known at the
    cutoff, ≥ 8 years, same chain)."""
    final = B3.final_frames("main")
    fr = F_.attach_macro(final, F_.load_macro(ROOT / "data"), None, ["commodity_aud", "audusd", "gdp_growth"])
    cols = ["m_commodity_aud", "m_audusd", "m_gdp_growth"]
    rows = []
    for r in d.dropna(subset=["beta_commodity_aud"]).itertuples():
        h = fr[(fr["company"] == r.company) & (fr["period"] == r.period)
               & (pd.to_datetime(fr["available_date"]) <= pd.Timestamp(r.cutoff))].dropna(subset=["rev_growth", *cols])
        if len(h) < 8:
            continue
        X = np.c_[np.ones(len(h)), h[cols].to_numpy(float)]
        b = np.linalg.lstsq(X, h["rev_growth"].to_numpy(float), rcond=None)[0]
        rows.append(dict(cls=r.covenant_class, model_cmdty=r.beta_commodity_aud, hist_cmdty=b[1],
                         model_fx=r.beta_audusd, hist_fx=b[2], model_gdp=r.beta_gdp_growth, hist_gdp=b[3]))
    m = pd.DataFrame(rows)
    if m.empty:
        return {}
    res = {"n": len(m)}
    for k in ("cmdty", "fx", "gdp"):
        res[k] = dict(rho_all=float(m[[f"model_{k}", f"hist_{k}"]].corr("spearman").iloc[0, 1]),
                      median_model=float(m[f"model_{k}"].median()), median_hist=float(m[f"hist_{k}"].median()))
    rs = m[m["cls"] == "resources"]
    res["cmdty"]["rho_resources"] = float(rs[["model_cmdty", "hist_cmdty"]].corr("spearman").iloc[0, 1]) if len(rs) > 10 else None
    res["cmdty"]["median_model_resources"] = float(rs["model_cmdty"].median()) if len(rs) else None
    res["cmdty"]["median_hist_resources"] = float(rs["hist_cmdty"].median()) if len(rs) else None
    return res


# ---- §11 ablations -------------------------------------------------------------------------------------------------------
def ablations(d: pd.DataFrame) -> list[dict]:
    e = evaluable(d)
    rows = [dict(variant="v3 (all changes)", auc=_auc(e, "p_main"), brier=_brier(e, "p_main"))]
    for name, col in ABLATIONS.items():
        if col in e:
            b = bootstrap_auc_diff(e, "p_main", col)
            rows.append(dict(variant=f"minus {name}", auc=_auc(e, col), brier=_brier(e, col),
                             v3_minus_this=b["diff"], ci95=[float(x) for x in b["ci95"]]))
    for variant, name in (("nodebt", "debt-maturity tokens"), ("nogap", "gap fill and D&A imputation")):
        v = _read(variant)
        if v.empty:
            continue
        m = e.merge(v[["cutoff", "company", "p_main"]].rename(columns={"p_main": "p_var"}), on=["cutoff", "company"])
        b = bootstrap_auc_diff(m, "p_main", "p_var")
        rows.append(dict(variant=f"minus {name}", n=len(m), auc=_auc(m, "p_var"), brier=_brier(m, "p_var"),
                         v3_minus_this=b["diff"], ci95=[float(x) for x in b["ci95"]]))
    # calibration ablation: v2's logistic layer on v3 raw scores is not re-fit here (needs walk-forward history);
    # raw scores reported instead
    rows.append(dict(variant="raw (no calibration)", auc=_auc(e, "raw_main"), brier=_brier(e, "raw_main")))
    return rows


def run() -> dict:
    d = scores()
    d.to_csv(OUT / "scores.csv", index=False)
    e = evaluable(d)
    out = criteria(d)
    out["metrics"] = metric_table(e)
    out["predictability"] = predictability(d)
    out["leverage"] = leverage(d)
    out["ablations"] = ablations(d)
    out["by_class"] = [dict(cls=k, n=len(g), onsets=int(g["onset_2y"].sum()), auc_model=_auc(g, "p_main"),
                            auc_scorecard=_auc(g, "scorecard_2y")) for k, g in e.groupby("covenant_class")
                       if 0 < g["onset_2y"].sum() < len(g)]
    (OUT / "summary.json").write_text(json.dumps(out, indent=1, default=lambda v: v.item() if hasattr(v, "item") else str(v)))
    return out


if __name__ == "__main__":
    o = run()
    print(json.dumps({k: o[k] for k in ("criteria", "passed", "n_evaluable", "onsets")}, indent=1, default=str))
