"""Collect every number the deck shows (deck/data.json) and render the image charts (deck/img/*.png).

Run: uv run python deck/build_data.py   (from the repo root)
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from arf import metrics, pipeline as P  # noqa: E402
from arf.train import load_checkpoint  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output"
DECK = ROOT / "deck"
IMG = DECK / "img"
IMG.mkdir(parents=True, exist_ok=True)
INK, SLATE, TEAL, CORAL, AMBER, MUTED = "#14213D", "#3D4A5C", "#1F8A8A", "#E4572E", "#F2A541", "#9AA5B1"
STOCKS = {"high": "PDN", "low": "TNE", "volatile": "BSL"}
FEATS = ["rev_growth", "ebitda_margin", "nd_ebitda", "interest_cover", "gearing"]


def _f(v, d=3):
    return None if v is None or (isinstance(v, float) and np.isnan(v)) else round(float(v), d)


def main():
    bt = OUT / "backtest"
    s = pd.read_csv(bt / "scores.csv", dtype={"company": str})
    summ = pd.read_csv(bt / "summary.csv").set_index("scorer")
    meta = json.loads((bt / "summary_meta.json").read_text())
    exp = json.loads((bt / "exploratory.json").read_text())
    gen = pd.read_csv(bt / "generative.csv")
    cur = pd.read_csv(OUT / "current/scores.csv", dtype={"company": str})
    cov = {r["Item"]: r["Value"] for r in json.loads((OUT / "data_coverage.json").read_text())["table"]}
    ops = {r["Item"]: r["Value"] for r in json.loads((OUT / "ops.json").read_text())["table"]}
    t = pd.read_csv(OUT / "timings.csv")
    d = s[s["at_risk"].astype(bool) & s["complete_2y"].astype(bool)]
    y = d["onset_2y"].astype(bool).to_numpy()

    data = {"meta": meta, "coverage": cov, "ops": ops}
    data["summary"] = {k: {c: _f(summ.loc[k, c]) for c in summ.columns if c in summ} for k in summ.index}
    data["coverage80"], data["coverage95"] = _f(gen["hit80"].mean()), _f(gen["hit95"].mean())
    data["auc_by_origin"] = {
        "years": [int(v) for v in sorted(d["origin_year"].unique())],
        **{name: [_f(metrics.auc(g[col].to_numpy(float), g["onset_2y"].astype(bool).to_numpy()))
                  for _, g in d.groupby("origin_year")]
           for name, col in (("model", "model_p_breach_2y"), ("scorecard", "scorecard_2y"),
                             ("leverage", "leverage_rank"))}}
    per = d.groupby("origin_year").agg(n=("company", "size"), onsets=("onset_2y", lambda x: int(x.astype(bool).sum())))
    data["per_origin"] = {"years": [int(v) for v in per.index], "n": per["n"].astype(int).tolist(),
                          "onsets": per["onsets"].tolist()}
    cal = metrics.calibration(d["model_p_breach_2y"].to_numpy(float), y)
    data["calibration"] = {"decile": [int(b) + 1 for b in cal["bin"]], "predicted": [_f(v) for v in cal["predicted"]],
                           "realised": [_f(v) for v in cal["realised"]]}
    data["exploratory"] = exp
    data["timings"] = {k: _f(v, 1) for k, v in t.groupby("stage")["seconds"].mean().items()}
    data["n_pretrain_frames"] = json.loads((ROOT / "models/pretrain_2026-12-16/meta.json").read_text())["n_frames"]

    # Today
    cur_nb = cur[~cur["in_breach_now"].astype(bool)].head(10)
    data["today"] = {"n": len(cur), "n_breach": int(cur["in_breach_now"].sum()),
                     "breach_names": cur[cur["in_breach_now"].astype(bool)]["company"].head(8).tolist(),
                     "watch": [dict(ticker=r.company, name=r.name.title(), p2y=_f(r.p_breach_2y), p1y=_f(r.p_breach_1y),
                                    nd=_f(r.nd_ebitda, 2), cover=_f(r.interest_cover, 2), rule=r.main_driver)
                               for r in cur_nb.itertuples()]}

    # Example frame -> tokens (BlueScope FY2012) using the production tokenizer
    _, tok, _ = load_checkpoint(ROOT / "models/finetune_2026-12-17", device="cpu")
    fr = P.frames_at(None)
    ex = fr[(fr["company"] == "BSL") & (fr["fiscal_year"] == 2012)].copy()
    ex = P.F_.attach_macro(ex, P.F_.load_macro(ROOT / "data"), None, tok.macro_series)
    toks = tok.tokens_to_str(tok.encode_frames(ex)[0])
    data["example_frame"] = {"company": "BSL", "fy": 2012,
                             "values": {f: _f(ex.iloc[0][f]) for f in FEATS + ["cfo_rev", "equity_assets"]},
                             "tokens": toks, "frame_len": tok.frame_len, "vocab": tok.vocab_size}

    # Highlight stocks
    s = s.copy()
    s["rank"] = s.groupby("origin_year")["model_p_breach_2y"].rank(ascending=False, method="min")
    s["n"] = s.groupby("origin_year")["model_p_breach_2y"].transform("count")
    ev = P.events_table()
    paths = pd.read_parquet(OUT / "current/paths.parquet")
    data["stocks"] = {}
    for role, tkr in STOCKS.items():
        g = s[s["company"] == tkr].sort_values("origin_year")
        f = fr[fr["company"] == tkr].sort_values("fiscal_year")
        e = ev[(ev["company"] == tkr) & ev["event_type"].isin(["administration", "covenant", "going_concern",
                                                                 "capital_raise", "suspension"])]
        e = e.assign(year=pd.to_datetime(e["date"]).dt.year).groupby(["year", "event_type"]).size().reset_index(name="count")
        c = cur[cur["company"] == tkr].iloc[0]
        data["stocks"][role] = dict(
            ticker=tkr, name=c["name"].title(), group=c["group"],
            origins=g["origin_year"].astype(int).tolist(), p2y=[_f(v) for v in g["model_p_breach_2y"]],
            scorecard=[_f(v) for v in g["scorecard_2y"]], rank=[int(v) for v in g["rank"]], n=[int(v) for v in g["n"]],
            breach=[bool(v) for v in g["breach_at_origin"]], onset=[bool(v) for v in g["onset_2y"]],
            fy=f["fiscal_year"].astype(int).tolist(), **{k: [_f(v, 2) for v in f[k]] for k in FEATS},
            events=[dict(year=int(r.year), type=r.event_type, n=int(r.count)) for r in e.itertuples(index=False)],
            now=dict(p1y=_f(c["p_breach_1y"]), p2y=_f(c["p_breach_2y"]), dtd=_f(c["dtd"], 2), rule=c["main_driver"],
                     fy=int(c["fiscal_year"])))
        _fan(paths[paths["company"] == tkr], tkr, c["name"].title())
    (DECK / "data.json").write_text(json.dumps(data, indent=1, default=str))


def _fan(p: pd.DataFrame, tkr: str, name: str):
    """Fan of the 500 sampled paths for interest cover and EBITDA margin (steps 0–2), with the covenant thresholds."""
    fig, axes = plt.subplots(1, 2, figsize=(8.0, 3.0), dpi=200)
    for ax, (feat, thr, lo, hi, label) in zip(axes, (("interest_cover", 1.5, -10, 30, "Interest cover (x)"),
                                                     ("ebitda_margin", 0.0, -0.6, 0.8, "EBITDA margin"))):
        q = p.groupby("step")[feat].quantile([0.1, 0.25, 0.5, 0.75, 0.9]).unstack().clip(lo, hi)
        x = q.index.to_numpy()
        ax.fill_between(x, q[0.1], q[0.9], color=TEAL, alpha=0.18, lw=0, label="10–90% of paths")
        ax.fill_between(x, q[0.25], q[0.75], color=TEAL, alpha=0.35, lw=0, label="25–75%")
        ax.plot(x, q[0.5], color=TEAL, lw=2, label="median")
        ax.axhline(thr, color=CORAL, lw=1.4, ls="--", label=f"stress threshold ({thr:g})")
        ax.set_xticks([0, 1, 2], ["latest FY", "+1 year", "+2 years"], fontsize=8)
        ax.set_title(label, fontsize=10, color=INK, loc="left")
        ax.tick_params(labelsize=8, colors=SLATE)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        for sp in ("left", "bottom"):
            ax.spines[sp].set_color(MUTED)
    axes[0].legend(fontsize=7, frameon=False, loc="upper left")
    fig.tight_layout()
    fig.savefig(IMG / f"fan_{tkr}.png", transparent=True)
    plt.close(fig)


if __name__ == "__main__":
    main()
