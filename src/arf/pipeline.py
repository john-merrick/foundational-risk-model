"""End-to-end v1 pipeline: ASX frames → walk-forward backtest → current scores → report inputs.

Commands (`uv run python -m arf.pipeline <cmd>`):
  events      classify announcement headlines + report text into `data/asx/events/` (judge optional)
  pretrain    SEC pretraining checkpoints at the PRETRAIN_CUTOFFS (skips existing)
  backtest    walk-forward FY2012–FY2023 with per-origin fine-tuning → `output/backtest/`
  current     fine-tune at today's date and score every company → `output/current/scores.csv`
  report      build `output/report.html`

Model at a cutoff: the latest SEC pretraining checkpoint whose cutoff ≤ the origin cutoff, fine-tuned on ASX frames
public by the origin cutoff (`models/finetune_<cutoff>`). Scenario macro paths: historical analogue windows — path i
takes the 12-month macro values at anchor month a_i + 12k for step k, with anchors drawn uniformly from months whose
whole window was public by the cutoff; the same anchors are used for every company (joint scenarios).
"""
from __future__ import annotations

import argparse
import json
import time
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import torch

from . import engine, evaluate
from . import features as F_
from . import train as T
from .sample import sample_paths

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "output"
MODELS = ROOT / "models"
PRETRAIN_CUTOFFS = ("2013-04-30", "2016-04-30", "2019-04-30", "2022-04-30", "2026-12-16")
N_PATHS = 500
HORIZON = 2
SEED = 0
TIMINGS: list[dict] = []


def _timed(stage: str, **kw):
    class _T:
        def __enter__(self):
            self.t = time.time()

        def __exit__(self, *exc):
            TIMINGS.append(dict(stage=stage, seconds=round(time.time() - self.t, 1), **kw))
    return _T()


# ---- data ----------------------------------------------------------------------------------------------------------
@lru_cache(maxsize=1)
def asx_facts() -> pd.DataFrame:
    """ASX facts minus unreliable values (`arf.features.DROP_CHECKS`, applied by `load_asx_facts`)."""
    return F_.load_asx_facts(ROOT / "data")


@lru_cache(maxsize=1)
def universe() -> pd.DataFrame:
    return pd.read_csv(ROOT / "data/universe/universe.csv", dtype={"ticker": str})


@lru_cache(maxsize=1)
def events_table() -> pd.DataFrame:
    ev = F_.load_asx_events(ROOT / "data")
    if ev is None:
        return pd.DataFrame(columns=["company", "date", "event_type"])
    return ev.rename(columns={"ticker": "company"})


def groups() -> pd.Series:
    return universe().set_index("ticker")["group"]


def frames_at(cutoff=None) -> pd.DataFrame:
    """ASX frames from facts as known at `cutoff` (all facts when None) with events announced by then."""
    facts = asx_facts() if cutoff is None else F_.facts_as_of(asx_facts(), cutoff)
    ev = events_table()
    if cutoff is not None:
        ev = ev[pd.to_datetime(ev["date"]) <= pd.Timestamp(cutoff)]
        fr = F_.build_frames(facts, groups(), ev, country="AU")
        return fr[pd.to_datetime(fr["available_date"]) <= pd.Timestamp(cutoff)].reset_index(drop=True)
    return F_.build_frames(facts, groups(), ev, country="AU")


def cases_table() -> pd.DataFrame | None:
    p = ROOT / "data/universe/distress_cases.csv"
    return pd.read_csv(p, dtype={"ticker": str}).rename(columns={"ticker": "company"}) if p.exists() else None


# ---- macro scenarios -----------------------------------------------------------------------------------------------
def macro_paths(series: list[str], cutoff, n: int, horizon: int, seed: int) -> dict[str, np.ndarray]:
    macro = F_.load_macro(ROOT / "data")
    m = macro[macro["available_date"] <= pd.Timestamp(cutoff)]
    rng = np.random.default_rng(seed)
    out = {}
    for country, g in m.groupby("country"):
        wide = g.pivot_table(index="period_end", columns="series", values="value", aggfunc="last")
        wide = wide.reindex(columns=series).sort_index()
        months = wide.index
        anchors = [i for i in range(len(months)) if i + 12 * horizon < len(months)]
        pick = rng.choice(anchors, size=n, replace=True)
        arr = np.stack([wide.iloc[[a + 12 * k for k in range(1, horizon + 1)]].to_numpy(float) for a in pick])
        out[country] = arr
    return out


# ---- model ---------------------------------------------------------------------------------------------------------
def pretrain_ckpt(cutoff) -> Path:
    usable = [c for c in PRETRAIN_CUTOFFS if pd.Timestamp(c) <= pd.Timestamp(cutoff)]
    if not usable:
        raise SystemExit(f"no pretraining checkpoint at or before {cutoff}")
    p = MODELS / f"pretrain_{usable[-1]}"
    if not (p / "model.pt").exists() and not any(p.glob("*.pt")):
        raise SystemExit(f"missing pretraining checkpoint {p}; run `python -m arf.pipeline pretrain`")
    return p


def finetune(cutoff) -> Path:
    cutoff = pd.Timestamp(cutoff)
    out = MODELS / f"finetune_{cutoff.date()}"
    if any(out.glob("*.pt")):
        return out
    args = SimpleNamespace(cmd="finetune", cutoff=str(cutoff.date()), out=str(out), epochs=30, batch=32, lr=1e-4,
                           warmup=20, patience=4, max_steps=None, max_companies=None, device=None, seed=SEED,
                           no_amp=False, synthetic=False, **{"from": str(pretrain_ckpt(cutoff))})
    with _timed("finetune", cutoff=str(cutoff.date())):
        T.run(args)
    return out


def code_map() -> dict[str, str]:
    """ASX code (current or former) → universe ticker."""
    m = {t: t for t in universe()["ticker"]}
    p = ROOT / "data/universe/code_changes.csv"
    if p.exists():
        cc = pd.read_csv(p, dtype=str)
        m.update(dict(zip(cc["former_code"], cc["ticker"])))
    return m


def cmd_events(_):
    """Rules on every announcement headline + going-concern text in annual reports, merged with the judge's
    verdicts (`data/asx/events_judged.csv` adds ambiguous lender headlines; `data/asx/events_rejected.csv` drops
    rule hits about other companies). Both files come from `scripts/judge_events.py` (run in an omp eval cell)."""
    from . import events as E
    cmap = code_map()
    ann = E.load_announcements(sorted({p.stem for p in E.ANN_DIR.glob("*.csv")}))
    ann = ann[ann["code"].isin(cmap)]
    ev = [E.headline_events(ann, cmap)]
    judged = ROOT / "data/asx/events_judged.csv"
    if judged.exists():
        j = pd.read_csv(judged, dtype=str).dropna(subset=["event_type"])
        a = ann.merge(j, on="ids_id")
        ev.append(pd.DataFrame({"ticker": a["code"].map(cmap), "code": a["code"], "date": a["date"],
                                "event_type": a["event_type"], "headline": a["headline"], "ids_id": a["ids_id"],
                                "method": "judge"}))
    idx = pd.read_csv(ROOT / "data/asx/docs/index.csv", dtype=str)
    ev.append(E.report_going_concern(idx))
    allev = pd.concat(ev, ignore_index=True)
    rejected = ROOT / "data/asx/events_rejected.csv"
    if rejected.exists():  # judge: rule hits that concern another company
        r = pd.read_csv(rejected, dtype=str)
        drop = allev.set_index(["ids_id", "event_type"]).index.isin(r.set_index(["ids_id", "event_type"]).index)
        allev = allev[~drop]
    E.write_events(allev)
    print(allev.groupby(["event_type", "method"]).size().to_string())


def score_at(cutoff, hist: pd.DataFrame, companies, n: int = N_PATHS) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(scores by company, sampled paths) from the model fine-tuned at `cutoff`."""
    model, tok, _ = T.load_checkpoint(finetune(cutoff))
    h = hist[hist["company"].isin(set(companies))]
    h = F_.attach_macro(h, F_.load_macro(ROOT / "data"), cutoff, tok.macro_series)
    mp = macro_paths(tok.macro_series, cutoff, n, HORIZON, SEED)
    with _timed("sample", cutoff=str(pd.Timestamp(cutoff).date()), companies=int(h["company"].nunique()), paths=n):
        paths = sample_paths(model, tok, h, mp, n, HORIZON, seed=SEED, half=True)
    del model
    if torch.backends.mps.is_available():
        torch.mps.empty_cache()
    return engine.path_breach_probability(paths, HORIZON), paths


def model_fn(cutoff, hist, orig):
    return score_at(cutoff, hist, orig["company"])


# ---- commands ------------------------------------------------------------------------------------------------------
def cmd_pretrain(_):
    for c in PRETRAIN_CUTOFFS:
        out = MODELS / f"pretrain_{c}"
        if any(out.glob("*.pt")):
            continue
        args = SimpleNamespace(cmd="pretrain", cutoff=c, out=str(out), epochs=40, batch=64, lr=3e-4, warmup=200,
                               patience=3, max_steps=None, max_companies=None, device=None, seed=SEED, no_amp=False,
                               synthetic=False, facts=None, max_frames=8, d_model=256, n_layers=6, n_heads=8,
                               dropout=0.1)
        with _timed("pretrain", cutoff=c):
            T.run(args)
    _save_timings()


def cmd_backtest(args):
    final = frames_at(None)
    origins = tuple(args.origins) if args.origins else evaluate.ORIGINS
    res = evaluate.run(final, events_table(), cases_table(), model_fn=None if args.no_model else model_fn,
                       origins=origins, frames_at=lru_cache(maxsize=None)(frames_at))
    bt = OUT / "backtest"
    bt.mkdir(parents=True, exist_ok=True)
    res.scores.to_csv(bt / "scores.csv", index=False)
    res.generative.to_csv(bt / "generative.csv", index=False)
    summ = evaluate.summary(res.scores)
    summ.to_csv(bt / "summary.csv", index=False)
    (bt / "summary_meta.json").write_text(json.dumps(summ.attrs))
    print(summ.to_string())
    _save_timings()


def cmd_current(_):
    cutoff = pd.Timestamp.today().normalize()
    hist = frames_at(cutoff)
    latest = hist.sort_values("fiscal_year").groupby("company").tail(1)
    latest = latest[latest["fiscal_year"] >= cutoff.year - 2]
    scores, paths = score_at(cutoff, hist, latest["company"])
    prev = hist.set_index(["company", "fiscal_year"]).reindex(
        list(zip(latest["company"], latest["fiscal_year"] - 1))).reset_index(drop=True)
    u = universe().set_index("ticker")
    out = latest[["company", "group", "fiscal_year", "available_date", "nd_ebitda", "interest_cover", "gearing",
                  "equity_assets"]].reset_index(drop=True)
    out["in_breach_now"] = engine.breach(latest.reset_index(drop=True), prev).to_numpy()
    out.insert(1, "name", out["company"].map(u["name"]))
    out = out.join(scores, on="company")
    rule_cols = [c for c in scores.columns if c.startswith("p_rule_")]
    out["main_driver"] = out[rule_cols].idxmax(axis=1).str.replace("p_rule_", "", regex=False).where(
        out[rule_cols].max(axis=1) > 0, "")
    out = out.drop(columns=rule_cols).sort_values("p_breach_2y", ascending=False)
    cur = OUT / "current"
    cur.mkdir(parents=True, exist_ok=True)
    out.to_csv(cur / "scores.csv", index=False)
    paths.to_parquet(cur / "paths.parquet")
    print(out.head(25).to_string())
    _save_timings()


def report_inputs() -> None:
    """Write `output/data_coverage.json` and `output/ops.json` from the coverage files and run logs."""
    cov = pd.read_csv(ROOT / "data/asx/docs/coverage.csv", dtype={"ticker": str})
    exp = cov[cov["expected"].eq(1)]
    log = pd.read_csv(ROOT / "data/asx/extract_log.csv")
    log = log[log["chars_in"].fillna(0) > 0]
    facts = F_.load_asx_facts(ROOT / "data")
    cur = facts[facts["basis"].eq("current")]
    audit = pd.read_csv(ROOT / "data/asx/extract_audit.csv")
    manual = audit[audit["audit_set"].eq("sample")]
    rand = audit[audit["audit_set"].eq("random_model")]
    sec = pd.read_parquet(ROOT / "data/sec/facts.parquet", columns=["ticker", "fiscal_year", "basis"])
    sec = sec[sec["basis"].eq("current")]
    frames = frames_at(None)
    ev = events_table()
    rows = [
        ("ASX universe", f"{cov['ticker'].nunique()} companies (200 current ASX 200 + "
                         f"{cov['ticker'].nunique() - 200} historical distress cases)"),
        ("Annual reports found / expected", f"{int(exp['status'].eq('found').sum()):,} / {len(exp):,} "
                                            f"({exp['status'].eq('found').mean():.1%}), FY2008–FY2026"),
        ("Reports extracted by language model", f"{log['ids_id'].nunique():,}"),
        ("Extracted values (current year, after dropping failed checks)", f"{len(cur):,}"),
        ("Hand-audited values correct (development sample)",
         f"{int(manual['ok'].sum())} / {len(manual)} ({manual['ok'].mean():.1%})"),
        ("Random audit: values confirmed by independent re-read of cited page",
         f"{int(rand['ok'].sum())} / {len(rand)} ({rand['ok'].sum() / max(len(rand), 1):.1%})"),
        ("Company-years with model frames (ASX)", f"{len(frames):,} across {frames['company'].nunique()} companies"),
        ("Distress events (administration / covenant / going concern)",
         " / ".join(str(int(ev["event_type"].eq(t).sum())) for t in ("administration", "covenant", "going_concern"))),
        ("US SEC pretraining data", f"{sec['ticker'].nunique():,} companies, "
                                    f"{len(sec.drop_duplicates(['ticker', 'fiscal_year'])):,} company-years"),
    ]
    (OUT / "data_coverage.json").write_text(json.dumps({"table": [{"Item": a, "Value": b} for a, b in rows]},
                                                       indent=1))
    t = pd.read_csv(OUT / "timings.csv") if (OUT / "timings.csv").exists() else pd.DataFrame(
        columns=["stage", "seconds"])

    def mins(stage, agg="mean"):
        s = t.loc[t["stage"].eq(stage), "seconds"]
        return f"{getattr(s, agg)() / 60:.1f} min" if len(s) else "n/a"
    cost = log["est_cost"].sum()
    per = cost / max(log["ids_id"].nunique(), 1)
    ops = [
        ("Extraction cost (all reports, estimated)", f"US${cost:,.0f} (US${per:.3f} per report)"),
        ("Extraction cost per reporting season (~200 new reports)", f"~US${200 * per:,.0f}"),
        ("SEC pretraining per checkpoint (local)", f"{mins('pretrain')} average, {mins('pretrain', 'max')} largest"),
        ("ASX fine-tune per cutoff", mins("finetune")),
        ("Scoring ~200 companies × 500 paths × 2 years", mins("sample")),
        ("Hardware", "one laptop (Apple M5, 24 GB); no GPU server or cloud needed"),
    ]
    (OUT / "ops.json").write_text(json.dumps({"table": [{"Item": a, "Value": b} for a, b in ops]}, indent=1))


def cmd_report(_):
    from . import exploratory, narrative, report
    report_inputs()
    exploratory.run()
    narrative.build()
    print(report.build())


def _save_timings():
    p = OUT / "timings.csv"
    if TIMINGS:
        new = pd.DataFrame(TIMINGS)
        old = pd.read_csv(p) if p.exists() else pd.DataFrame()
        pd.concat([old, new], ignore_index=True).to_csv(p, index=False)
        TIMINGS.clear()


def main(argv=None):
    ap = argparse.ArgumentParser(prog="arf.pipeline")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("events")
    sub.add_parser("pretrain")
    b = sub.add_parser("backtest")
    b.add_argument("--origins", type=int, nargs="*")
    b.add_argument("--no-model", action="store_true", help="benchmarks only")
    sub.add_parser("current")
    sub.add_parser("report")
    args = ap.parse_args(argv)
    globals()[f"cmd_{args.cmd}"](args)


if __name__ == "__main__":
    main()
