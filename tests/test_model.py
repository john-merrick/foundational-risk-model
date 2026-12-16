"""Tests for features, tokenizer, model, training and sampling. All data here is SYNTHETIC (generated in memory by
`arf.train.synthetic_facts` or small hand-built fact tables that exercise the formulas); nothing is saved."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import torch

from arf import engine
from arf.features import COVER_CAP, EVENT_COLUMNS, TOKEN_FEATURES, attach_macro, build_frames, facts_as_of
from arf.sample import sample_paths
from arf.schema import FACT_COLUMNS
from arf.tokenizer import BOS, Bins, Tokenizer
from arf.train import (build_model, company_runs, cutoff_frames, fit, fit_tokenizer, is_val, load_frames,
                       synthetic_facts, windows)

CPU = torch.device("cpu")


def _facts(rows):
    """rows: (company, fy, basis, report_date, field, value) → FACT_COLUMNS frame."""
    out = []
    for co, fy, basis, rd, f, v in rows:
        out.append((co, fy, pd.Timestamp(f"{fy}-06-30"), pd.Timestamp(rd), basis, f, v, "AUD", "", "", "t", "ok"))
    return pd.DataFrame(out, columns=list(FACT_COLUMNS))


@pytest.fixture(scope="module")
def frames():
    return build_frames(synthetic_facts(n_companies=30, seed=1), None, None, country="US")


@pytest.fixture(scope="module")
def macro():
    """Synthetic monthly macro table in the `data/macro/annual.csv` layout."""
    me = pd.date_range("2000-01-31", "2022-12-31", freq="ME")
    rng = np.random.default_rng(0)
    rows = []
    for c in ("AU", "US"):
        for s in ("gdp_growth", "unemployment"):
            v = rng.normal(2.5 if s == "gdp_growth" else 5.0, 1.0, len(me))
            rows.append(pd.DataFrame({"country": c, "series": s, "period_end": me, "value": v,
                                      "available_date": me + pd.Timedelta(days=90)}))
    return pd.concat(rows, ignore_index=True)


# ---- features ------------------------------------------------------------------------------------------------------
def test_feature_formulas():
    rows = [("X", 2020, "current", "2020-08-20", f, v) for f, v in dict(
        revenue=200.0, profit_before_tax=30.0, finance_costs=12.0, finance_income=2.0, d_and_a=10.0,
        borrowings_current=20.0, borrowings_noncurrent=80.0, cash=40.0, total_assets=500.0,
        right_of_use_assets=50.0, lease_principal_paid=8.0, lease_interest=2.0).items()]
    rows += [("X", 2019, "current", "2019-08-20", "revenue", 100.0)]
    f = build_frames(_facts(rows), {"X": "nonfin"}, country="AU").set_index("fiscal_year")
    ebit = 30 + 12 - 2  # PBT + finance costs − finance income
    ebitda_bank = ebit + 10 - 8 - 2
    assert f.loc[2020, "ebit_margin"] == pytest.approx(ebit / 200)
    assert f.loc[2020, "ebitda_margin"] == pytest.approx((ebit + 10) / 200)
    assert f.loc[2020, "nd_ebitda"] == pytest.approx((100 - 40) / ebitda_bank)
    assert f.loc[2020, "interest_cover"] == pytest.approx(ebit / 10)
    assert f.loc[2020, "gearing"] == pytest.approx(60 / 500)
    assert f.loc[2020, "rev_growth"] == pytest.approx(np.log(2.0))
    # US filer: no lease adjustment
    fu = build_frames(_facts(rows), {"X": "nonfin"}, country="US").set_index("fiscal_year")
    assert fu.loc[2020, "nd_ebitda"] == pytest.approx(60 / (ebit + 10))


def test_cover_cap_and_negative_ebitda():
    rows = [("Y", 2020, "current", "2020-08-20", f, v) for f, v in dict(
        revenue=100.0, ebit=-20.0, d_and_a=5.0, finance_costs=1.0, finance_income=3.0,
        borrowings_noncurrent=50.0, cash=10.0, total_assets=200.0).items()]
    f = build_frames(_facts(rows), {"Y": "nonfin"}).iloc[0]
    assert f["interest_cover"] == COVER_CAP  # net finance income
    assert np.isnan(f["nd_ebitda"]) and f["ebitda_margin"] < 0
    assert engine.breach(pd.DataFrame([f])).iloc[0]


def test_comparative_fill_respects_cutoff():
    rows = [("Z", 2019, "current", "2019-08-20", "revenue", 100.0),
            ("Z", 2020, "current", "2020-08-20", "revenue", 110.0),
            ("Z", 2019, "comparative", "2020-08-20", "total_assets", 300.0)]
    facts = _facts(rows)
    full = build_frames(facts, {"Z": "nonfin"}).set_index("fiscal_year")
    assert full.loc[2019, "rev_assets"] == pytest.approx(100 / 300)
    assert full.loc[2019, "available_date"] == pd.Timestamp("2020-08-20")  # filled → later availability
    pit = build_frames(facts_as_of(facts, "2019-12-31"), {"Z": "nonfin"}).set_index("fiscal_year")
    assert list(pit.index) == [2019]
    assert np.isnan(pit.loc[2019, "rev_assets"]) and pit.loc[2019, "available_date"] == pd.Timestamp("2019-08-20")


def test_events_in_fiscal_year():
    rows = [("E", y, "current", f"{y}-08-20", "revenue", 100.0) for y in (2019, 2020)]
    ev = pd.DataFrame({"ticker": ["E"], "date": ["2020-03-01"], "event_type": ["covenant"]})
    f = build_frames(_facts(rows), {"E": "nonfin"}, ev).set_index("fiscal_year")
    assert f.loc[2020, "ev_covenant"] == 1 and f.loc[2019, "ev_covenant"] == 0
    assert f.loc[2020, "ev_administration"] == 0


# ---- tokenizer -----------------------------------------------------------------------------------------------------
def test_bins_atoms_tails_roundtrip():
    x = np.concatenate([np.zeros(300), np.linspace(0.01, 1, 600), [5.0, 7.0, -3.0]])
    b = Bins.fit(x, n_bins=16, tail_q=0.01)
    assert 0.0 in b.atoms
    rng = np.random.default_rng(0)
    codes = b.encode(x)
    back = b.decode(codes, rng)
    assert np.all(back[x == 0] == 0)
    np.testing.assert_array_equal(b.encode(back), codes)  # decoded values stay in their bin
    assert set(b.decode(b.encode([1e6]), rng)) <= set(b.hi_tail)  # open tail decodes to stored tail samples
    assert b.encode([np.nan])[0] == b.size - 1


def test_tokenizer_roundtrip_and_json(frames, macro):
    fr = attach_macro(frames, macro)
    tok = Tokenizer.fit(fr)
    ids = tok.encode_frames(fr)
    assert ids.shape == (len(fr), tok.frame_len)
    allowed = tok.slot_allowed()
    assert all(allowed[s, ids[:, s]].all() for s in range(tok.frame_len))
    dec = tok.decode_frames(ids, np.random.default_rng(0))
    redo = pd.concat([fr.drop(columns=list(TOKEN_FEATURES) + list(EVENT_COLUMNS)), dec], axis=1)
    np.testing.assert_array_equal(tok.encode_frames(redo), ids)
    tok2 = Tokenizer.from_json(tok.to_json())
    np.testing.assert_array_equal(tok2.encode_frames(fr), ids)
    assert tok2.vocab == tok.vocab


def test_quantile_fit_uses_training_companies_only(frames):
    base = fit_tokenizer(frames, None, "2030-01-01").to_json()
    val = frames["company"].map(is_val)
    assert val.any() and (~val).any()
    pert = frames.copy()
    pert.loc[val, list(TOKEN_FEATURES)] = pert.loc[val, list(TOKEN_FEATURES)] * 100 + 7
    assert fit_tokenizer(pert, None, "2030-01-01").to_json() == base
    pert2 = frames.copy()
    pert2.loc[~val, "ebitda_margin"] += 1.0
    assert fit_tokenizer(pert2, None, "2030-01-01").to_json() != base


# ---- model ---------------------------------------------------------------------------------------------------------
def _tiny(tok, **kw):
    torch.manual_seed(0)
    cfg = dict(max_frames=4, d_model=32, n_layers=2, n_heads=4, d_ff=64, dropout=0.0) | kw
    return build_model(tok, **cfg).eval()


def test_causal_mask(frames):
    tok = Tokenizer.fit(frames)
    m = _tiny(tok)
    seq = np.concatenate([[BOS], tok.encode_frames(frames.iloc[:3]).ravel()])
    x = torch.from_numpy(seq)[None]
    base = m(x)
    t = 50
    y = x.clone()
    y[0, t:] = torch.from_numpy(tok.encode_frames(frames.iloc[5:8]).ravel()[t - 1:])
    out = m(y)
    torch.testing.assert_close(out[0, :t], base[0, :t])
    assert not torch.allclose(out[0, t:], base[0, t:])


def test_cached_step_matches_full_forward(frames):
    tok = Tokenizer.fit(frames)
    m = _tiny(tok)
    L = tok.frame_len
    hist = tok.encode_frames(frames.iloc[:2]).ravel()
    fut = np.stack([tok.encode_frames(frames.iloc[[2]]).ravel(), tok.encode_frames(frames.iloc[[7]]).ravel()])
    prefix = torch.from_numpy(np.concatenate([[BOS], hist]))[None]
    logits0, cache = m.prefill(prefix)
    suffix = m.new_suffix(1, 2, L, CPU)
    P = prefix.shape[1]
    steps = []
    for t in range(L):
        steps.append(m.step(torch.from_numpy(fut[:, t])[None], P + t, cache, suffix, t)[0])
    for p in range(2):
        full = m(torch.cat([prefix[0], torch.from_numpy(fut[p])])[None])[0]
        torch.testing.assert_close(logits0[0], full[P - 1], atol=1e-4, rtol=1e-4)
        for t in range(L):
            a, b = steps[t][p], full[P + t]
            fin = torch.isfinite(b)
            torch.testing.assert_close(a[fin], b[fin], atol=1e-4, rtol=1e-4)


def test_tiny_model_overfits(frames):
    small = frames[frames["company"].isin(sorted(frames["company"].unique())[:4])]
    tok = Tokenizer.fit(small)
    m = _tiny(tok, d_model=64)
    runs = company_runs(small, tok.encode_frames(small))
    logs = []
    res = fit(m, runs, runs, epochs=150, batch=16, lr=3e-3, patience=1000, device=CPU, log=logs.append, warmup=10,
              weight_decay=0.0)
    first, last = res["curve"][0]["train_loss"], res["curve"][-1]["train_loss"]
    assert last < 0.3 * first, (first, last)


def test_windows_cover_each_frame_once():
    runs = [np.arange(11 * 3).reshape(11, 3), np.arange(2 * 3).reshape(2, 3)]
    ws = windows(runs, 4, np.random.default_rng(3))
    assert all(len(w) <= 4 for w in ws)
    assert sorted(np.concatenate([w[:, 0] for w in ws]).tolist()) == sorted(
        np.concatenate([r[:, 0] for r in runs]).tolist())


def test_cutoff_filtering():
    cutoff = pd.Timestamp("2014-12-31")
    fr, _ = load_frames("pretrain", cutoff, synthetic=True)
    assert len(fr) and pd.to_datetime(fr["available_date"]).max() <= cutoff
    assert fr["fiscal_year"].max() == 2014  # FY2014 (June) reported Aug 2014; FY2015 not public yet
    allf = build_frames(synthetic_facts(), None, country="US")
    assert len(cutoff_frames(allf, cutoff)) == len(fr) < len(allf)


def test_macro_cutoff_blanks_unpublished(frames, macro):
    fr = attach_macro(frames, macro, cutoff="2010-12-31")
    late = pd.to_datetime(fr["period_end"]) + pd.offsets.MonthEnd(0) + pd.Timedelta(days=90) > "2010-12-31"
    assert fr.loc[late, "m_gdp_growth"].isna().all() and fr.loc[~late, "m_gdp_growth"].notna().all()


# ---- sampling ------------------------------------------------------------------------------------------------------
def test_sampling_shapes_and_determinism(frames, macro):
    fr = attach_macro(frames, macro)
    tok = Tokenizer.fit(fr)
    m = _tiny(tok)
    hist = fr[fr["company"].isin(sorted(fr["company"].unique())[:3])]
    n, H = 5, 2
    mp = np.random.default_rng(1).normal(3, 1, (n, H, len(tok.macro_series)))
    a = sample_paths(m, tok, hist, mp, n, H, seed=7, max_batch=4)
    b = sample_paths(m, tok, hist, mp, n, H, seed=7, max_batch=4)
    c = sample_paths(m, tok, hist, mp, n, H, seed=8, max_batch=4)
    assert len(a) == 3 * n * (H + 1)
    assert list(a.columns[:4]) == ["company", "group", "path", "step"]
    pd.testing.assert_frame_equal(a, b)
    assert not a.equals(c)
    origin = a[a["step"] == 0]
    last = hist.sort_values("fiscal_year").groupby("company").tail(1).set_index("company")
    np.testing.assert_allclose(origin.groupby("company")["ebitda_margin"].first(),
                               last["ebitda_margin"].sort_index())
    probs = engine.path_breach_probability(a, H)
    assert len(probs) == 3 and probs["p_breach_2y"].between(0, 1).all()


def test_sec_loader_excludes_asx_dual_listings(tmp_path):
    from arf.train import sec_excluded_ciks
    excl = sec_excluded_ciks()
    if not excl:
        pytest.skip("data/sec/exclude_asx.csv not present")
    f = synthetic_facts(n_companies=3)
    ciks = [next(iter(excl)), 1, 2]
    f["cik"] = f["ticker"].map(dict(zip(sorted(f["ticker"].unique()), ciks)))
    f["sic"] = "1000"
    p = tmp_path / "facts.parquet"
    f.to_parquet(p)
    fr, _ = load_frames("pretrain", "2030-01-01", facts_path=p)
    assert fr["company"].nunique() == 2 and "SYN000" not in set(fr["company"])


def test_drop_unreliable_checks():
    from arf.features import drop_unreliable
    rows = [("U", 2020, "current", "2020-08-20", f, 1.0) for f in ("revenue", "cash", "npat", "ppe", "cfo", "ebit")]
    f = _facts(rows)
    f["check"] = ["ok", "cmp_diff", "prov", "label;x1000", "unparsed", "npat_pbt_tax;cmp_diff"]
    kept = drop_unreliable(f)
    assert list(kept["field"]) == ["revenue", "cash", "ebit"]
