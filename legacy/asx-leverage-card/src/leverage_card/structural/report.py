"""Report for the structural risk score: how it works, today's scores, the scores over time, and tests of each
component and of the score against actual distress onsets. Every number is computed here from
`output/structural/` and, for the comparison with the generative versions, `output/gen/reliability*/`."""

from __future__ import annotations

import html
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from ..charts import ACCENT, ALT, INK, MUTED, WARN, _png
from ..gen.report import (ERAS, _bool, _company_grid, _img, _num, _pct, _xticks, discrimination, lead_times,
                          onset_sample)
from ..gen.reliability import auc
from ..gen.scenarios import SCENARIOS
from ..render import CSS, _table
from .model import LAMBDAS, LIB_WEIGHT, library_catalog, load_market_map

COVID_WINDOWS = ("2018H1", "2019H2")  # origins whose 24-month window spans the pandemic onset (2020H1)


def compare(diag: pd.DataFrame, col: str, rank_only: bool = False) -> dict:
    """Onset metrics for score column `col` (higher = riskier). `rank_only`: a ranking, not a probability."""
    on = onset_sample(diag, "24m")
    y, s = on["y"].to_numpy(), on[col].to_numpy(float)
    cov = on["origin"].between(*COVID_WINDOWS).to_numpy()
    within = [auc(g[col], g["y"]) for _, g in on.groupby("origin")]
    within = [w for w in within if np.isfinite(w)]
    return {"Company-origins / onsets": f"{len(on)} / {int(y.sum())}",
            "Onset AUC, 24m (pooled)": auc(s, y),
            "Onset AUC, 24m (within origin, mean)": float(np.mean(within)) if within else np.nan,
            "Onset AUC, windows not spanning 2020H1": auc(s[~cov], y[~cov]),
            "Same windows, current bank leverage": auc(on["bank_leverage"].to_numpy()[~cov], y[~cov]),
            "Mean score vs actual onset rate": "–" if rank_only else f"{np.mean(s):.0%} vs {np.mean(y):.0%}",
            "Brier, 24m onset": "–" if rank_only else float(np.mean((s - y) ** 2)),
            "Brier, quoting the base rate": float(np.mean(y) * (1 - np.mean(y)))}


def _p90_col(lam: float) -> str:
    return "dd24_p90" if abs(lam - LIB_WEIGHT) < 1e-9 else f"dd24_p90_l{int(lam * 100)}"


def sensitivity(diag: pd.DataFrame, beta_own: pd.DataFrame | None) -> pd.DataFrame:
    """Onset and environment metrics for each library weight, and with beta from own data only."""
    rows = []
    for lam in LAMBDAS:
        d = diag.copy()
        d["s"] = (1 - lam) * d["own_24m"] + lam * d["lib_24m"].fillna(d["own_24m"])
        m = compare(d, "s")
        rows.append({"variant": f"revenue channel, library weight {lam:.0%}" + (" (headline)" if abs(lam - LIB_WEIGHT) < 1e-9 else ""),
                     "auc": m["Onset AUC, 24m (pooled)"], "auc_ex2020": m["Onset AUC, windows not spanning 2020H1"],
                     "mean": m["Mean score vs actual onset rate"], "brier": m["Brier, 24m onset"],
                     "above_p90": env_test(diag, _p90_col(lam)).iloc[0]["above_p90"]})
    if beta_own is not None:
        m = compare(beta_own, "rev_ttc_24m" if "rev_ttc_24m" in beta_own else "ttc_24m")
        rows.append({"variant": f"revenue channel, β from own data only (library weight {LIB_WEIGHT:.0%})", "auc": m["Onset AUC, 24m (pooled)"],
                     "auc_ex2020": m["Onset AUC, windows not spanning 2020H1"], "mean": m["Mean score vs actual onset rate"],
                     "brier": m["Brier, 24m onset"], "above_p90": env_test(beta_own).iloc[0]["above_p90"]})
    return pd.DataFrame(rows)


def library_table(tails_dir: Path, macro_dir: Path) -> pd.DataFrame:
    lib = pd.read_csv(tails_dir / "library.csv")
    cat = library_catalog(macro_dir, tails_dir)
    lib = lib.join(cat[["name", "source", "start"]], on="series_id")
    lib["country"] = lib["series_id"].str[:2].str.upper().replace({"WB": "World", "GA": "US", "JE": "US", "DI": "US", "BR": "World"})
    return lib


def env_test(diag: pd.DataFrame, p90: str = "dd24_p90") -> pd.DataFrame:
    e = diag.dropna(subset=["realized_drawdown_24m"])
    e = e[~_bool(e["drawdown_break"]).fillna(False)]
    rows = []
    for lab, s in (("all origins", e), ("excluding 2019–2020 origins (pandemic unprecedented)",
                                         e[~e["origin"].str[:4].isin(["2019", "2020"])])):
        cols = {"p50": "dd24_p50", "p80": "dd24_p80", "p90": p90}
        rows.append({"sample": lab, "n": len(s), **{f"above_{q}": float((s["realized_drawdown_24m"] > s[c]).mean())
                                                     for q, c in cols.items()}})
    return pd.DataFrame(rows)


def margin_test(diag: pd.DataFrame) -> pd.DataFrame:
    """Realised largest gross-margin fall over the next two fiscal years vs the predicted distribution."""
    if "realized_margin_fall_24m" not in diag:
        return pd.DataFrame()
    e = diag[_bool(diag["margin_applies"]).fillna(False)].dropna(subset=["realized_margin_fall_24m", "margin_dd24_p90"])
    e = e[~_bool(e["margin_break"]).fillna(False)]
    return e.groupby("ticker").agg(n=("origin", "size"), realised_median=("realized_margin_fall_24m", "median"),
                                   realised_max=("realized_margin_fall_24m", "max"), predicted_p90=("margin_dd24_p90", "median"),
                                   above_p90=("realized_margin_fall_24m",
                                              lambda x: float((x > e.loc[x.index, "margin_dd24_p90"]).mean()))).reset_index()


def env_by_company(diag: pd.DataFrame) -> pd.DataFrame:
    e = diag.dropna(subset=["realized_drawdown_24m"])
    e = e[~_bool(e["drawdown_break"]).fillna(False)]
    return e.groupby("ticker").agg(n=("origin", "size"), realised_median=("realized_drawdown_24m", "median"),
                                   realised_max=("realized_drawdown_24m", "max"), predicted_p90=("dd24_p90", "median"),
                                   above_p90=("realized_drawdown_24m", lambda x: float((x > e.loc[x.index, "dd24_p90"]).mean()))).reset_index()


def dol_test(diag: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Errors on the cases where every method has a prediction (cost-structure data available)."""
    need = ["dol_err_model"] + (["dol_err_struct"] if "dol_err_struct" in diag else [])
    x = diag.dropna(subset=need)
    x = x[(x["rev_change_1y"] < 0) & ~_bool(x["dol_break"]).fillna(False)]
    cols = {"dol_err_model": "headline: observed downturns + cost-structure prior",
            **({"dol_err_struct": "cost structure alone"} if "dol_err_struct" in diag else {}),
            "dol_err_pool": "sector / all-company downturns alone", "dol_err_const_margin": "constant margin (all costs variable)"}
    tot = pd.DataFrame([{"method": lab, "n": len(x), "mae_pts": float(x[c].abs().mean() * 100),
                         "bias_pts": float(x[c].mean() * 100)} for c, lab in cols.items()])
    by = x.groupby("ticker").agg(n=("origin", "size"), rev_change=("rev_change_1y", "mean"),
                                 model=("dol_err_model", lambda v: v.abs().mean() * 100),
                                 pool=("dol_err_pool", lambda v: v.abs().mean() * 100),
                                 const=("dol_err_const_margin", lambda v: v.abs().mean() * 100)).reset_index()
    return tot, by


def fig_monthly(monthly: pd.DataFrame, onsets: pd.DataFrame) -> str:
    tickers = sorted(monthly["ticker"].unique())
    fig, axes = _company_grid(len(tickers), h=2.0, w=2.7)
    for ax, t in zip(axes, tickers):
        m = monthly[monthly["ticker"] == t].sort_values("date")
        dates = pd.to_datetime(m["date"])
        dist = _bool(m["in_distress_now"]).fillna(False).to_numpy(bool)
        ax.plot(dates, np.where(dist, np.nan, m["ttc_24m"]), color=ACCENT, lw=1.3)
        ax.plot(dates, np.where(dist, np.nan, m["cur_24m"]), color=ALT, lw=0.9, ls="--")
        ax.fill_between(dates, 0, 1.05, where=dist, color=WARN, alpha=0.12, lw=0)
        for d in pd.to_datetime(onsets.loc[onsets["ticker"] == t, "onset_period_end"]):
            if d >= dates.min():
                ax.axvline(d, color=WARN, lw=1)
        ax.set_ylim(0, 1.05)
        ax.set_title(t, loc="left", fontsize=8)
        ax.tick_params(axis="x", labelsize=6, labelrotation=45)
    for ax in axes[len(tickers):]:
        ax.axis("off")
    fig.legend([plt.Line2D([], [], color=ACCENT), plt.Line2D([], [], color=ALT, ls="--"),
                plt.Rectangle((0, 0), 1, 1, color=WARN, alpha=0.12), plt.Line2D([], [], color=WARN)],
               ["through the cycle, 24m", "current environment, 24m", "in distress (not scored)", "actual onset (period end)"],
               loc="lower right", frameon=False, fontsize=7)
    fig.tight_layout()
    return _png(fig)


def fig_components(diag: pd.DataFrame) -> str:
    """Breakeven revenue decline R* and downside DOL by origin per company."""
    tickers = sorted(diag["ticker"].unique())
    origins = sorted(diag["origin"].unique())
    fig, axes = _company_grid(len(tickers), sharey=False)
    for ax, t in zip(axes, tickers):
        d = diag[diag["ticker"] == t].set_index("origin").reindex(origins)
        x = np.arange(len(origins))
        ax.plot(x, d["rstar"].replace(np.inf, 1.0).clip(0, 1) * 100, color=INK, lw=1.3)
        ax.set_ylim(0, 100)
        ax2 = ax.twinx()
        ax2.plot(x, d["dol_down"].clip(-1, 15), color=ACCENT, lw=1)
        ax2.set_ylim(0, 15)
        ax2.tick_params(labelsize=6)
        ax.set_title(t, loc="left", fontsize=8)
        _xticks(ax, origins)
    for ax in axes[len(tickers):]:
        ax.axis("off")
    fig.legend([plt.Line2D([], [], color=INK), plt.Line2D([], [], color=ACCENT)],
               ["breakeven revenue fall R* (%, left; 100 = none within 95%)", "downside DOL (x, right)"],
               loc="lower right", frameon=False, fontsize=8)
    fig.tight_layout()
    return _png(fig)


def fig_dol(diag: pd.DataFrame) -> str:
    x = diag.dropna(subset=["dol_err_model"])
    x = x[(x["rev_change_1y"] < 0) & ~_bool(x["dol_break"]).fillna(False)]
    actual = x["ebit_change_1y_actual"] * 100
    fig, ax = plt.subplots(figsize=(5.2, 3.6))
    ax.scatter(actual + x["dol_err_model"] * 100, actual, s=14, color=ACCENT, label="downside elasticity")
    ax.scatter(actual + x["dol_err_const_margin"] * 100, actual, s=10, color=MUTED, marker="x", label="constant margin")
    lim = [min(actual.min(), -15), max(actual.max(), 5)]
    ax.plot(lim, lim, color=INK, lw=0.8)
    ax.set_xlabel("predicted EBIT change, % of revenue")
    ax.set_ylabel("actual EBIT change, % of revenue")
    ax.legend(frameon=False, fontsize=7)
    ax.set_title("EBIT one year later given the actual revenue fall", loc="left", fontsize=9)
    fig.tight_layout()
    return _png(fig)


def build(out_dir: Path, data_dir: Path, macro_dir: Path, map_path: Path, gen_dir: Path, tails_dir: Path) -> Path:
    rel = out_dir / "reliability"
    diag = pd.read_csv(rel / "diagnostics.csv")
    monthly = pd.read_csv(rel / "monthly.csv")
    onsets = pd.read_csv(rel / "onsets.csv")
    scen = pd.read_csv(rel / "scenarios.csv")
    cur = pd.read_csv(out_dir / "risk_scores.csv") if (out_dir / "risk_scores.csv").exists() else None
    mmap = load_market_map(map_path)

    diag = diag.copy()  # consolidate the wide CSV's blocks before adding columns
    diag["neg_dtd"] = -diag["dtd"]
    versions = {"Structural, through the cycle": compare(diag, "ttc_24m"),
                "Revenue channel only": compare(diag, "rev_ttc_24m"),
                "Structural, current environment": compare(diag, "cur_24m"),
                "Distance to distress (ranking)": compare(diag, "neg_dtd", rank_only=True)}
    if (gen_dir / "reliability" / "diagnostics.csv").exists():
        versions["Generative v2 (drivers)"] = compare(pd.read_csv(gen_dir / "reliability" / "diagnostics.csv"), "p_onset_24m")
    if (gen_dir / "reliability_v1" / "diagnostics.csv").exists():
        versions["Generative v1"] = compare(pd.read_csv(gen_dir / "reliability_v1" / "diagnostics.csv"), "risk_score")
    names = list(versions)
    cmp_tbl = _table(["Metric", *names], [[k, *[(_num(v[k], 3) if isinstance(v[k], float) else v[k]) for v in versions.values()]]
                                          for k in versions[names[0]]])

    disc = discrimination(diag)
    dcur = diag.copy()
    for h in ("6m", "12m", "24m"):
        dcur[f"p_onset_{h}"] = dcur[f"cur_{h}"]
    disc_cur = discrimination(dcur)
    env = env_test(diag)
    envc = env_by_company(diag)
    bo = rel / "diagnostics_beta_own.csv"
    sens = sensitivity(diag, pd.read_csv(bo).copy() if bo.exists() else None)
    lib = library_table(tails_dir, macro_dir)
    dtot, dby = dol_test(diag)
    leads = lead_times(monthly.rename(columns={"ttc_24m": "risk_score"}), onsets)
    for name, df in (("discrimination", disc), ("environment_test", env), ("dol_test", dtot), ("lead_times", leads),
                     ("sensitivity", sens)):
        df.to_csv(rel / f"{name}.csv", index=False)

    s = versions[names[0]]
    sr = versions[names[1]]
    sc = versions[names[2]]
    sd = versions[names[3]]
    s0 = sens.iloc[0]
    a24 = disc[(disc["era"] == "all") & (disc["horizon"] == "24m")].iloc[0]
    m = dtot.set_index("method")["mae_pts"]
    env_all, env_ex = env.iloc[0], env.iloc[1]
    rank_lev = diag[["ttc_24m", "bank_leverage"]].corr("spearman").iloc[0, 1]
    on = onset_sample(diag, "24m")
    missed = on[on["y"] & (on["ttc_24m"] < 0.05)]
    mtest = margin_test(diag)
    flagged = (cur[cur["eps_struct"].notna() & cur["eps_own"].notna() & ((cur["eps_struct"] - cur["eps_own"]).abs() > 0.3)]
               if cur is not None and "eps_struct" in cur else pd.DataFrame())
    findings = [
        f"<b>Onset ranking.</b> 24-month AUC {s['Onset AUC, 24m (pooled)']:.2f} pooled, {s['Onset AUC, 24m (within origin, mean)']:.2f} "
        f"within origin; {s['Onset AUC, windows not spanning 2020H1']:.2f} on windows not spanning 2020H1 (current bank leverage "
        f"{s['Same windows, current bank leverage']:.2f}). The only onsets outside the pandemic windows are Ampol's, so that figure "
        f"is one episode.",
        f"<b>Level.</b> Mean score {s['Mean score vs actual onset rate']}; Brier {s['Brier, 24m onset']:.3f} vs "
        f"{s['Brier, quoting the base rate']:.3f} for quoting the base rate. The current-environment overlay: Brier "
        f"{sc['Brier, 24m onset']:.3f}, AUC {sc['Onset AUC, 24m (pooled)']:.2f}.",
        f"<b>Margin squeeze channel.</b> Revenue channel only: AUC {sr['Onset AUC, 24m (pooled)']:.2f}, "
        f"{sr['Onset AUC, windows not spanning 2020H1']:.2f} outside the pandemic windows, Brier {sr['Brier, 24m onset']:.3f}; "
        f"both channels: {s['Onset AUC, 24m (pooled)']:.2f}, {s['Onset AUC, windows not spanning 2020H1']:.2f}, "
        f"{s['Brier, 24m onset']:.3f}. At the onsets of companies the channel covers: "
        + ("; ".join(f"{r.ticker} {r.origin} margin {r.margin_24m:.0%} vs revenue {r.rev_ttc_24m:.0%}"
                     for r in on[on['y'] & _bool(on['margin_applies']).fillna(False)].itertuples()) or "none")
        + (f". Realised margin falls above the predicted 90th percentile in "
           f"{(mtest['above_p90'] * mtest['n']).sum() / mtest['n'].sum():.0%} of {int(mtest['n'].sum())} company-origins."
           if len(mtest) else "."),
        f"<b>Missed onsets.</b> {len(missed)} of {int(on['y'].sum())} onset observations scored below 5%: "
        f"{', '.join(sorted(set(missed['ticker'])))} at origins {missed['origin'].min()}–{missed['origin'].max()}. Why, per "
        "company: " + "; ".join(
            f"{t}: breakeven revenue fall {'none within 95%' if not np.isfinite(g['rstar']).any() else _pct(g['rstar'].replace(np.inf, np.nan).min()) + '–' + _pct(g['rstar'].replace(np.inf, np.nan).max())}, "
            f"downside cost elasticity {g['eps'].min():.2f}–{g['eps'].max():.2f}, β {g['beta'].min():.2f}–{g['beta'].max():.2f}"
            for t, g in missed.groupby("ticker")) + ". "
        + ("An elasticity above 1 makes a business unbreachable by any revenue fall. " if (missed["eps"] > 1).any() else "")
        + ("β near 0 disconnects a business from its market. " if (missed["beta"] < 0.2).any() else "")
        + f"In {int((missed['rstar'] > missed['dd24_p99']).sum())} of {len(missed)} the breakeven fall was beyond the predicted "
        "1-in-100 2-year revenue fall at that date." if len(missed) else "",
        f"<b>Operating leverage test.</b> EBIT one year after a revenue fall ({int(dtot['n'].iloc[0])} cases): mean absolute error "
        + ", ".join(f"{r.method} {r.mae_pts:.1f}" for r in dtot.itertuples()) + " points of revenue.",
        f"<b>Environment test.</b> Realised 2-year revenue falls above the predicted 90th percentile in {env_all['above_p90']:.0%} "
        f"of {int(env_all['n'])} cases (10% if calibrated; own market history only: {s0['above_p90']:.0%}); "
        f"{env_ex['above_p90']:.0%} excluding 2019–2020 origins.",
        f"<b>Tail library.</b> Revenue channel, own market history only: AUC {s0['auc']:.2f}, Brier {s0['brier']:.3f}, mean score "
        f"{s0['mean']}. With the library at {LIB_WEIGHT:.0%}: AUC {sr['Onset AUC, 24m (pooled)']:.2f}, Brier "
        f"{sr['Brier, 24m onset']:.3f}, mean score {sr['Mean score vs actual onset rate']}. The library gives non-zero scores to "
        f"{((on['lib_24m'] > 0) & ~on['y']).sum() / (~on['y']).sum():.0%} of non-onset cases (own history: "
        f"{((on['own_24m'] > 0) & ~on['y']).sum() / (~on['y']).sum():.0%}). The weight was fixed at {LIB_WEIGHT:.0%} before "
        "testing and is not tuned on outcomes; sensitivity in section 3e.",
        f"<b>Distance to distress.</b> As a ranking: AUC {sd['Onset AUC, 24m (pooled)']:.2f} pooled, "
        f"{sd['Onset AUC, 24m (within origin, mean)']:.2f} within origin, {sd['Onset AUC, windows not spanning 2020H1']:.2f} on "
        f"windows not spanning 2020H1. Unlike the probability it separates companies no historical window would breach.",
        f"<b>What drives it.</b> Rank correlation of the score with current bank leverage {rank_lev:+.2f}. The score is driven by "
        f"how close the breakeven revenue fall is to the falls the company's market has produced and, for materials-heavy "
        f"businesses, how close the breakeven margin fall is to the margin swings it and comparable spreads have shown.",
        (f"<b>Cost structure check.</b> Cost structure and own downturn record differ by more than 0.3 for: "
         + ", ".join(f"{r.ticker} ({r.eps_struct:.2f} vs {r.eps_own:.2f} from {int(r.eps_n)} falls)" for r in flagged.itertuples())
         + ". Disagreement means either the assumed variabilities do not fit this cost base or past small downturns are not "
         "representative of a large one; R* under more rigid and more flexible costs is shown in section 3a." if len(flagged) else
         "<b>Cost structure check.</b> Cost structure and own downturn record agree within 0.3 for every company."),
        "<b>Sample.</b> 12 onset observations from three episodes in overlapping windows; differences of a few AUC points are "
        "within noise.",
    ]

    if cur is not None:
        cur = cur.sort_values("dtd")
        cur_tbl = _table(["Ticker", "In distress", "Bank leverage", "Bank cover", "Downside elasticity", "Own falls", "Elasticity pool",
                          "Downside DOL", "Breakeven revenue fall R*", "Binding", "Distance to distress", "TTC 6m", "TTC 12m",
                          "TTC 24m", "of which own market / library", "Current 24m"],
                         [[r.ticker, "yes" if r.in_distress_now else "", _num(r.bank_leverage), _num(r.bank_cover, 1),
                           _num(r.eps), int(r.eps_n), r.eps_pool_name, _num(r.dol_down, 1),
                           _pct(r.rstar) if np.isfinite(r.rstar) else "> 95%", r.binding,
                           "> 50" if r.dtd >= 50 else _num(r.dtd, 1), _pct(r.ttc_6m, 1), _pct(r.ttc_12m, 1), _pct(r.ttc_24m, 1),
                           f"{_pct(r.own_24m, 1)} / {_pct(r.lib_24m, 1)}", _pct(r.cur_24m, 1)]
                          for r in cur.itertuples()])
        cur_tbl += _table(["Ticker", "Market series", "β", "Worst own-market window (start)", "Revenue fall in it",
                           "Bank leverage at that fall", "1-in-100 revenue fall (library mixture)", "Bank leverage at it",
                           "Bank cover at it"],
                          [[r.ticker, r.market_series.replace(";", " + "), _num(r.beta), r.worst_window_start[:7],
                            _pct(r.worst_revenue_fall), _num(r.worst_bank_leverage, 1), _pct(r.dd24_p99),
                            _num(r.p99_bank_leverage, 1), "no net interest" if r.p99_bank_cover >= 999 else _num(r.p99_bank_cover, 1)]
                           for r in cur.itertuples()])
        mc = cur[_bool(cur["margin_applies"]).fillna(False)] if "margin_applies" in cur else cur.iloc[:0]
        cur_tbl += "<h2>Margin squeeze channel (materials ≥ 50% of costs)</h2>" + _table(
            ["Ticker", "Materials share", "Gross margin", "Breakeven margin fall S*", "Binding", "Annual margin swing (own changes)",
             "Margin distance to distress", "Margin 24m", "Revenue 24m", "Combined 24m", "1-in-100 margin fall", "Bank leverage at it"],
            [[r.ticker, _pct(r.margin_share), _pct(r.gm, 1), _pct(r.sstar) if np.isfinite(r.sstar) else "> range", r.margin_binding,
              f"{_pct(r.margin_scale, 1)} ({int(r.margin_n)})", _num(r.dtd_margin, 1), _pct(r.margin_24m, 1), _pct(r.rev_ttc_24m, 1),
              _pct(r.ttc_24m, 1), _pct(r.margin_dd24_p99), _num(r.margin_p99_bank_leverage, 1)] for r in mc.sort_values("dtd_margin").itertuples()])
        w = {sname.name: cur[f"w_{sname.name}"].iloc[0] for sname in SCENARIOS if f"w_{sname.name}" in cur}
        cur_note = ("Current scenario weights: " + ", ".join(f"{k.replace('_', ' ')} {v:.0%}" for k, v in w.items()) + ".")
    else:
        cur_tbl, cur_note = "<p>Run <code>structural.cli score</code> for today's scores.</p>", ""

    if cur is not None and "eps_struct" in cur:
        cs = cur.sort_values("ticker")
        struct_tbl = _table(["Ticker", "Expense note", "Materials", "Contracted", "Employee", "Occupancy", "D&amp;A", "Other",
                             "Cost-structure elasticity", "Own downturn ratio (falls)", "Headline elasticity", "Flag",
                             "R* rigid costs", "R* headline", "R* flexible costs"],
                            [[r.ticker, f"FY{int(r.struct_fy)}" if pd.notna(r.struct_fy) else "none",
                              *[_pct(getattr(r, f"share_{k}"), 0) if pd.notna(r.struct_fy) else "–"
                                for k in ("materials", "contracted", "employee", "occupancy", "d_and_a", "other")],
                              _num(r.eps_struct), f"{_num(r.eps_own)} ({int(r.eps_n)})", _num(r.eps),
                              "check" if pd.notna(r.eps_struct) and pd.notna(r.eps_own) and abs(r.eps_struct - r.eps_own) > 0.3 else "",
                              _pct(getattr(r, "rstar_rigid", np.nan)), _pct(r.rstar) if np.isfinite(r.rstar) else "> 95%",
                              _pct(getattr(r, "rstar_flexible", np.nan))] for r in cs.itertuples()])
    else:
        struct_tbl = "<p>No cost-structure data.</p>"
    last = diag[diag["origin"] == diag["origin"].max()].set_index("ticker")
    map_tbl = _table(["Ticker", "Market series", "Basis", "β (n)", "Own trend vs market (μ, per year)", "Why", "Caveat"],
                     [[t, " + ".join(sp.series), sp.basis,
                       f"{last.loc[t, 'beta']:.2f} ({int(last.loc[t, 'beta_n'])})" if t in last.index else "–",
                       _pct(last.loc[t, "mu"], 1) if t in last.index else "–", html.escape(sp.rationale), html.escape(sp.caveat)]
                      for t, sp in sorted(mmap.items())])
    cmp_note = ("Same company-origins and outcome definition for every version; companies already in distress at the origin "
                "are excluded.")
    disc_tbl = _table(["Era", "Horizon", "n", "Onsets", "Companies", "Mean score", "Onset rate", "AUC", "AUC within origin",
                       "AUC bank leverage", "Brier", "Brier (base rate)"],
                      [[r.era, r.horizon, r.n, r.onsets, r.tickers_with_onset or "–", _pct(r.mean_score, 1), _pct(r.onset_rate, 1),
                        _num(r.auc), _num(r.auc_within_origin), _num(r.auc_bank_leverage), _num(r.brier, 3), _num(r.brier_base, 3)]
                       for r in disc.itertuples()])
    disc_cur_tbl = _table(["Era", "Horizon", "n", "Onsets", "Mean score", "AUC", "Brier"],
                          [[r.era, r.horizon, r.n, r.onsets, _pct(r.mean_score, 1), _num(r.auc), _num(r.brier, 3)]
                           for r in disc_cur[disc_cur["horizon"] == "24m"].itertuples()])
    lead_tbl = _table(["Ticker", "Onset (period end)", "Company baseline", "Score 24–12m before", "Score 12–0m before",
                       "Rank 12m before", "Rank 6m before"],
                      [[r.ticker, r.onset_period_end, _num(r.baseline), _num(r.score_24_12m_before), _num(r.score_12_0m_before),
                        r.rank_12m_before if isinstance(r.rank_12m_before, str) else "–",
                        r.rank_6m_before if isinstance(r.rank_6m_before, str) else "–"] for r in leads.itertuples()])
    dol_tbl = _table(["Method", "Cases", "Mean abs. error (pts of revenue)", "Mean error (pts)"],
                     [[r.method, r.n, _num(r.mae_pts, 2), _num(r.bias_pts, 2)] for r in dtot.itertuples()])
    dol_by = _table(["Ticker", "Cases", "Mean revenue change", "Downside elasticity", "Sector only", "Constant margin"],
                    [[r.ticker, r.n, _pct(r.rev_change, 1), _num(r.model), _num(r.pool), _num(r.const)] for r in dby.itertuples()])
    env_tbl = _table(["Sample", "n", "Above predicted median (50%)", "Above 80th pct (20%)", "Above 90th pct (10%)"],
                     [[r.sample, r.n, _pct(r.above_p50), _pct(r.above_p80), _pct(r.above_p90)] for r in env.itertuples()])
    sens_tbl = _table(["Variant", "AUC 24m", "AUC, windows not spanning 2020H1", "Mean score vs onset rate", "Brier",
                       "Realised fall above predicted 90th pct (10%)"],
                      [[r.variant, _num(r.auc), _num(r.auc_ex2020), r.mean, _num(r.brier, 3), _pct(r.above_p90)]
                       for r in sens.itertuples()])
    lib_sum = lib.groupby(["group", "country"]).agg(series=("series_id", "size"), earliest=("start", "min")).reset_index()
    lib_tbl = _table(["Group", "Country", "Series", "Earliest data"],
                     [[r.group, r.country, r.series, str(r.earliest)[:7]] for r in lib_sum.itertuples()])
    lib_list = _table(["Series", "Group", "Name", "Source", "From"],
                      [[r.series_id, r.group, html.escape(str(r.name)), html.escape(str(r.source)), str(r.start)[:7]]
                       for r in lib.itertuples()])
    envc_tbl = _table(["Ticker", "n", "Realised fall, median", "Realised fall, max", "Predicted 90th pct (median)", "Above 90th pct"],
                      [[r.ticker, r.n, _pct(r.realised_median, 1), _pct(r.realised_max, 1), _pct(r.predicted_p90, 1), _pct(r.above_p90)]
                       for r in envc.itertuples()])
    mt = margin_test(diag)
    mt_tbl = _table(["Ticker", "n", "Realised margin fall, median", "Realised margin fall, max", "Predicted 90th pct (median)",
                     "Above 90th pct (10%)"],
                    [[r.ticker, r.n, _pct(r.realised_median, 1), _pct(r.realised_max, 1), _pct(r.predicted_p90, 1), _pct(r.above_p90)]
                     for r in mt.itertuples()]) if len(mt) else "<p>No margin outcomes yet.</p>"
    score_piv = diag.pivot(index="ticker", columns="origin", values="ttc_24m")
    score_tbl = _table(["Ticker", *score_piv.columns], [[t, *[_num(v) for v in r]] for t, r in score_piv.iterrows()])
    eras = "; ".join(f"{n} = {lo}–{hi}" for n, lo, hi in ERAS)

    body = f"""
<div class='card'><h1>Structural risk score — financial leverage × operating leverage × market cycle</h1>
<div class='sub'>13 ASX companies · {diag['origin'].nunique()} point-in-time origins {diag['origin'].min()}–{diag['origin'].max()}
plus monthly updates ({len(monthly)} company-months) · each origin uses figures reported and statistics published within 60 days of
the half-year end · eras: {eras}</div></div>

<div class='card'><h2>How the score works</h2><ol>
<li><b>Operating leverage.</b> How far operating costs fall when revenue falls (downside cost elasticity): the company's own
half-years with revenue down at least 2% year on year, blended with the elasticity implied by its cost base (6
observations-equivalent): the latest annual expense note's shares of materials and contracted services (variability 1.0),
employee costs (0.5),
occupancy (0), D&amp;A (0) and other costs (0.5). Without an expense note, the sector's downturns are the prior (3
observations-equivalent). Downside DOL = (revenue − elasticity × costs) / EBIT.</li>
<li><b>Financial leverage.</b> Breakeven revenue fall R*: the smallest fall in trailing-twelve-month revenue at which bank
leverage reaches 3.0x (or EBITDAaL ≤ 0), bank cover falls to 3.0x, or EBIT ≤ 0, with costs moving by the elasticity and D&amp;A,
lease cash, net debt and interest held at today's values.</li>
<li><b>Environment.</b> The revenue falls this business's market can produce, from two sources mixed {1 - LIB_WEIGHT:.0%} /
{LIB_WEIGHT:.0%}: (a) its own market series since 1990, every historical window of 6, 12 and 24 months; (b) a tail library of
{len(lib)} official activity and price series from Australia, the US and the UK (from 1960 where available), each window
standardised by its own series' typical swing and rescaled to this market, so a market can suffer a fall it has not had yet.
Both are scaled by the company's revenue sensitivity to its market (β, shrunk towards 1 with 6 observations-equivalent), plus its
own trend and past idiosyncratic shocks.</li>
<li><b>Margin squeeze</b> (businesses whose costs are at least 50% bought-in materials). Breakeven margin fall S*: the fall in
gross profit with revenue unchanged (the materials bill rising) at which the same bank conditions breach. Environment: annual
changes in the company's own gross margin (materials / revenue from the expense notes) mixed {1 - LIB_WEIGHT:.0%} / {LIB_WEIGHT:.0%}
with a spread library of official price ratios (refining cracks, steel vs iron ore, urea vs natural gas; <code>data/tails/spreads.csv</code>)
rescaled to the company's own margin swing.</li></ol>
<p><b>Through-the-cycle score</b> = 1 − (1 − P(revenue fall within 24 months ≥ R*)) × (1 − P(margin fall ≥ S*)), the two
channels treated as independent (headline; changes when leverage or cost structure change, or when history adds a new shock).
<b>Distance to distress</b> = the nearer channel: (expected 2-year change − the fall to the breakeven) in units of the typical
2-year swing of revenue (β × market swing combined with own idiosyncratic swing) or of gross margin; continuous, so it ranks
every company. <b>Current-environment score</b> = the own-market part reweighted by today's
stress-scenario weights (rate-shock windows add 2.5pp to floating-rate interest). No revenue, volume, price or cost drivers are
forecast.</p></div>

<div class='card'><h2>Comparison with the generative versions</h2>{cmp_tbl}<p class='note'>{cmp_note}</p></div>
<div class='card'><h2>Findings</h2><ol>{''.join(f'<li>{f}</li>' for f in findings)}</ol></div>

<div class='card'><h2>1. Scores today</h2>{cur_tbl}<p class='note'>{cur_note} Sorted by distance to distress. Worst own-market
window = the historical window with the largest revenue fall for this business (β × market fall plus own trend, no idiosyncratic
shock). 1-in-100 revenue fall = 99th percentile of the 2-year fall under the mixture. Bank ratios at those falls use today's
balance sheet (99 = EBITDAaL ≤ 0).</p></div>

<div class='card'><h2>2. The score over time</h2>
{_img(fig_monthly(monthly, onsets))}
{_img(fig_components(diag))}
<details><summary><b>Through-the-cycle 24m score by origin</b></summary>{score_tbl}</details></div>

<div class='card'><h2>3. Tests</h2>
<h2>3a. Operating leverage: EBIT after an actual revenue fall</h2>{dol_tbl}{_img(fig_dol(diag))}
<h2>Cost structure vs observed downturns (today)</h2>{struct_tbl}
<p class='note'>Shares of the latest annual expense note (<code>data/raw/*_costs.csv</code>). Flag: the cost structure and the
company's own downturn record differ by more than 0.3. R* under less variable costs (employee and other 0.3) and more variable
costs (0.7) shows how much the breakeven depends on the variability assumption.</p>
<details><summary><b>By company</b></summary>{dol_by}</details>
<p class='note'>Company-origins where TTM revenue one year later was lower, without a structural break; prediction uses only the
revenue change and the elasticity known at the origin.</p>
<h2>3b. Environment: realised 2-year revenue falls vs the predicted distribution</h2>{env_tbl}{envc_tbl}
<h2>Margin environment: realised gross-margin falls over the next two fiscal years vs the predicted distribution</h2>{mt_tbl}
<h2>3c. Distress onset (through the cycle)</h2>{disc_tbl}
<h2>Current-environment overlay, 24m</h2>{disc_cur_tbl}
<h2>3d. Lead time before actual onsets</h2>{lead_tbl}
<h2>3e. Sensitivity</h2>{sens_tbl}
<p class='note'>Revenue channel only, so the variants isolate the revenue environment. Library weight = share of the tail
library in the through-the-cycle distribution (0% = own market history only). The β variant uses each company's own regression
slope without shrinkage (the locked rule weights it by how much its market moved).</p></div>

<div class='card'><h2>4. Market series per company</h2>{map_tbl}
<p class='note'>Series, sources and release lags: <code>data/macro/catalog_*.csv</code>; mapping and reasons:
<code>data/structural/market_map.csv</code>. β and μ at the latest origin.</p>
<h2>Tail library</h2>{lib_tbl}<details><summary><b>All series</b></summary>{lib_list}</details>
<p class='note'>Definitions: <code>data/tails/library.csv</code>; sources, release lags and fetch script:
<code>data/tails/catalog_tails.csv</code>, <code>data/tails/fetch_tails.py</code> (Federal Reserve G.17, US Census Bureau,
World Bank Pink Sheet, UK ONS) and <code>data/macro/catalog_*.csv</code>. Library windows end by each scoring date and use only
data published by then.</p></div>

<div class='card'><h2>5. Limits</h2><ul>
<li>12 onset observations from three episodes; the probability level and ranking cannot be validated on this sample.</li>
<li>Several market series are proxies (nominal GDP for Cleanaway, Telstra and Treasury Wine; Australian pathology for Sonic;
volume-only series for the travel companies). Companies with no own revenue falls of 2%+ borrow the elasticity of their sector
(Woolworths from Treasury Wine) or of all companies.</li>
<li>Balance sheet held at today's values through the window (no cash burn, refinancing or management action).</li>
<li>The margin channel uses annual gross margins (expense notes are annual) and only applies where materials are at least half of
costs: Qantas's fuel (about a quarter of costs) is not in it, so an airline fuel squeeze is captured only through the revenue
channel's cost elasticity. The two channels are combined as independent, which understates risk when a downturn hits volume and
spread together.</li>
<li>Cost-line variability is assumed (materials and contracted services 1.0, employee 0.5, occupancy and D&amp;A 0, other 0.5), not
measured. Contracted services are counted only where filings disclose them as separate lines (e.g. none for Ampol, JB Hi-Fi or
Treasury Wine).</li>
<li>Tails come from history since 1960 (US, UK, prices) and 1990 (Australia). A shock larger than anything in any library series
in units of its own typical swing (the pandemic for travel volumes) still has very low probability until it is in the data.</li>
<li>Today's restated company figures and unrevised macro data.</li></ul></div>
"""
    page = (f"<!doctype html><html><head><meta charset='utf-8'><title>Structural risk score</title><style>{CSS}</style></head>"
            f"<body><div class='wrap' style='max-width:1240px'>{body}</div></body></html>")
    path = out_dir / "structural_report.html"
    path.write_text(page, encoding="utf-8")
    plt.close("all")
    return path
