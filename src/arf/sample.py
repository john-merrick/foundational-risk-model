"""Sampling future frames conditioned on macro scenarios (SPEC §5.3).

`sample_paths` takes each company's latest consecutive run of history frames, computes the history once (shared key/
value prefix), then generates `horizon` frames for `n` paths. In each generated frame the header (group, country, size
bucket carried forward from the origin frame) and macro tokens are forced; company feature and event tokens are sampled
from the model's slot-restricted distribution. Macro path index i is the same scenario for every company.

Output (DataFrame): one row per (company, path, step) with `company`, `group`, `path`, `step` (0 = origin frame copied
from history, 1..H generated) and `arf.features.TOKEN_FEATURES` + `ev_<type>` columns, ready for
`arf.engine.path_breach_probability(paths, H)`. Determinism: same inputs, seed and batch size → same output (tokens are
drawn on CPU from a seeded generator; values within bins from a seeded numpy generator).
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import torch

from .features import EVENT_COLUMNS, TOKEN_FEATURES
from .model import FrameTransformer
from .tokenizer import BOS, Tokenizer


def _history(frames: pd.DataFrame, max_hist: int) -> dict[str, pd.DataFrame]:
    """Latest run of consecutive fiscal years per company, last `max_hist` frames."""
    out = {}
    for co, g in frames.groupby("company", sort=True):
        g = g.sort_values("fiscal_year")
        fy = g["fiscal_year"].to_numpy()
        start = len(fy) - 1
        while start > 0 and fy[start] - fy[start - 1] == 1:
            start -= 1
        out[co] = g.iloc[max(start, len(g) - max_hist):]
    return out


def _macro_tokens(tok: Tokenizer, macro_paths, country: str, n: int, horizon: int) -> np.ndarray:
    """(n, horizon, n_macro) macro token ids; `macro_paths` is an array (n, horizon, n_macro) in
    `tok.macro_series` order or a dict country → such array."""
    arr = macro_paths[country] if isinstance(macro_paths, dict) else macro_paths
    if arr is None:
        arr = np.full((n, horizon, len(tok.macro_series)), np.nan)
    arr = np.asarray(arr, float)
    if arr.shape != (n, horizon, len(tok.macro_series)):
        raise ValueError(f"macro_paths shape {arr.shape} != {(n, horizon, len(tok.macro_series))}")
    return tok.encode_macro(arr)


def sample_paths(model: FrameTransformer, tok: Tokenizer, history_frames: pd.DataFrame, macro_paths, n: int,
                 horizon: int, seed: int = 0, max_batch: int = 2048, temperature: float = 1.0,
                 half: bool = False) -> pd.DataFrame:
    """Sample `n` paths of `horizon` future frames for every company in `history_frames` (frames with `m_<series>`
    columns from `arf.features.attach_macro`). See module docstring for the output layout. `half=True` runs the
    transformer under float16 autocast (≈2× faster on MPS/CUDA; token draws then differ slightly from float32)."""
    device = next(model.parameters()).device
    dtype = torch.bfloat16 if device.type == "cpu" else torch.float16
    with torch.no_grad(), torch.autocast(device.type, dtype=dtype, enabled=half):
        return _sample_paths(model, tok, history_frames, macro_paths, n, horizon, seed, max_batch, temperature)


def _sample_paths(model, tok, history_frames, macro_paths, n, horizon, seed, max_batch, temperature):
    model.eval()
    device = next(model.parameters()).device
    L = tok.frame_len
    max_hist = model.cfg.max_frames - horizon
    if max_hist < 1:
        raise ValueError("horizon must be smaller than model max_frames")
    gen = torch.Generator().manual_seed(seed)
    rng = np.random.default_rng(seed)
    allowed = tok.slot_allowed()
    allowed_ids = [torch.from_numpy(np.flatnonzero(allowed[s])) for s in range(L)]
    forced_slot = np.array([k in ("header", "macro") for k, _ in tok.slots])
    macro_slots = [s for s, (k, _) in enumerate(tok.slots) if k == "macro"]
    hist = _history(history_frames, max_hist)
    by_len: dict[int, list[str]] = {}
    for co, h in hist.items():
        by_len.setdefault(len(h), []).append(co)
    nb = min(n, max_batch)
    results = []
    for k, cos in sorted(by_len.items()):
        C = max(1, max_batch // nb)
        for c0 in range(0, len(cos), C):
            chunk = cos[c0:c0 + C]
            hframes = pd.concat([hist[c] for c in chunk])
            htok = tok.encode_frames(hframes).reshape(len(chunk), k * L)
            prefix = np.concatenate([np.full((len(chunk), 1), BOS), htok], axis=1)
            P = prefix.shape[1]
            logits0, cache = model.prefill(torch.from_numpy(prefix).to(device))
            header = htok[:, (k - 1) * L:(k - 1) * L + 3]  # origin frame header (group, country, size)
            countries = [hist[c]["country"].iloc[-1] for c in chunk]
            mtok_all = {c: _macro_tokens(tok, macro_paths, c, n, horizon) for c in set(countries)}
            for p0 in range(0, n, nb):
                pn = min(nb, n - p0)
                Cc = len(chunk)
                suffix = model.new_suffix(Cc, pn, horizon * L, device, dtype=cache[0][0].dtype)
                logits = logits0[:, None, :].expand(Cc, pn, -1)
                out = np.empty((Cc, pn, horizon, L), np.int64)
                mt = np.stack([mtok_all[c][p0:p0 + pn] for c in countries])  # (Cc, pn, horizon, n_macro)
                for s in range(horizon):
                    for j in range(L):
                        t = s * L + j
                        if forced_slot[j]:
                            if j < 3:
                                ids = np.broadcast_to(header[:, j:j + 1], (Cc, pn))
                            else:
                                ids = mt[:, :, s, macro_slots.index(j)]
                            ids = torch.from_numpy(np.array(ids))
                        else:
                            sub = logits[..., allowed_ids[j].to(device)].float().cpu() / temperature
                            draw = torch.multinomial(torch.softmax(sub.reshape(-1, sub.shape[-1]), -1), 1,
                                                     generator=gen)
                            ids = allowed_ids[j][draw.view(Cc, pn)]
                        out[:, :, s, j] = ids.numpy()
                        if t < horizon * L - 1:
                            logits = model.step(ids.to(device), P + t, cache, suffix, t)
                dec = tok.decode_frames(out.reshape(-1, L), rng)
                dec["company"] = np.repeat(chunk, pn * horizon)
                dec["path"] = np.tile(np.repeat(np.arange(p0, p0 + pn), horizon), Cc)
                dec["step"] = np.tile(np.arange(1, horizon + 1), Cc * pn)
                results.append(dec)
    origin = pd.concat([h.iloc[[-1]] for h in hist.values()])
    o = origin.reindex(columns=["company", *TOKEN_FEATURES, *EVENT_COLUMNS])
    o = o.loc[o.index.repeat(n)].reset_index(drop=True)
    o["path"] = np.tile(np.arange(n), len(origin))
    o["step"] = 0
    paths = pd.concat([o, *results], ignore_index=True)
    groups = origin.set_index("company")["group"]
    paths["group"] = paths["company"].map(groups)
    cols = ["company", "group", "path", "step", *TOKEN_FEATURES, *EVENT_COLUMNS]
    return paths[cols].sort_values(["company", "path", "step"], kind="stable").reset_index(drop=True)


def holdout_check(ckpt, n: int = 200, origins_per_company: int = 3, seed: int = 0, half: bool = True,
                  max_companies: int | None = None) -> dict:
    """One-year-ahead calibration on validation companies of a checkpoint's own data split.

    For each held-out company, up to `origins_per_company` origin years t with a realised frame for t+1 are scored:
    history = frames up to t, macro path = the realised macro tokens of t+1 (a conditional check). Reports, per
    feature, the share of realised values inside the sampled 80% / 95% central intervals, the mean PIT, and the
    pooled quantiles of sampled vs realised values, and the median CRPS of the samples against an unconditional
    climatology (training companies' pooled values) and median absolute error of the sample median vs persistence.
    """
    from .features import attach_macro
    from .metrics import crps_samples
    from .train import is_val, load_checkpoint, load_frames
    model, tok, meta = load_checkpoint(ckpt)
    kind = "pretrain" if meta.get("mode") == "pretrain" else "finetune"
    facts = meta.get("args", {}).get("facts")
    frames, macro = load_frames(kind, meta["cutoff"], meta.get("synthetic", False), facts)
    frames = attach_macro(frames, macro, meta["cutoff"], tok.macro_series)
    val = frames[frames["company"].map(is_val)].sort_values(["company", "fiscal_year"])
    rng = np.random.default_rng(seed)
    hist_parts, real_rows, mp = [], [], []
    cos = sorted(val["company"].unique())
    if max_companies:
        cos = cos[:max_companies]
    mcols = [f"m_{s}" for s in tok.macro_series]
    for co in cos:
        g = val[val["company"] == co].reset_index(drop=True)
        ok = np.flatnonzero(np.diff(g["fiscal_year"].to_numpy()) == 1)
        if not len(ok):
            continue
        for i in rng.choice(ok, min(origins_per_company, len(ok)), replace=False):
            key = f"{co}@{g.loc[i, 'fiscal_year']}"
            hist_parts.append(g.iloc[: i + 1].assign(company=key))
            real_rows.append(g.iloc[[i + 1]].assign(company=key))
    hist = pd.concat(hist_parts, ignore_index=True)
    real = pd.concat(real_rows, ignore_index=True).set_index("company")
    # macro: realised t+1 values per origin; sample_paths shares a path array per country, so score origins one
    # macro state at a time by grouping on the realised macro vector.
    keyed = pd.Series(pd.factorize(pd.MultiIndex.from_frame(real[mcols].round(6).fillna(-1e9)))[0]
                      if mcols else 0, index=real.index)
    import time
    t0 = time.time()
    outs = []
    for _, keys in keyed.groupby(keyed).groups.items():
        mv = real.loc[keys[0], mcols].to_numpy(float)
        arr = np.broadcast_to(mv, (n, 1, len(mcols))).copy()
        outs.append(sample_paths(model, tok, hist[hist["company"].isin(keys)], arr, n, 1, seed=seed, half=half))
    paths = pd.concat(outs, ignore_index=True)
    secs = time.time() - t0
    gen = paths[paths["step"] == 1]
    origin = hist.groupby("company").tail(1).set_index("company")
    res = {"checkpoint": str(ckpt), "n_origins": len(real), "n_paths": n, "sampling_s": round(secs, 1)}
    for f in ("rev_growth", "ebitda_margin", "ebit_margin", "nd_ebitda", "interest_cover", "liab_assets",
              "cfo_rev", "roa"):
        s = gen.pivot_table(index="company", columns="path", values=f, aggfunc="first", dropna=False)
        obs = real[f].reindex(s.index)
        have = obs.notna() & s.notna().mean(axis=1).gt(0.5)
        S, o = s[have].to_numpy(), obs[have].to_numpy()
        if not len(o):
            continue
        q = lambda a, p: np.nanquantile(a, p, axis=1)  # noqa: E731
        cov80 = np.mean((o >= q(S, 0.1)) & (o <= q(S, 0.9)))
        cov95 = np.mean((o >= q(S, 0.025)) & (o <= q(S, 0.975)))
        pit = np.nanmean(S < o[:, None], axis=1)
        qs = [0.05, 0.25, 0.5, 0.75, 0.95]
        clim = frames.loc[~frames["company"].map(is_val), f].dropna().to_numpy()
        clim = rng.choice(clim, min(len(clim), 2000), replace=False)
        crps_m = np.array([crps_samples(S[i], o[i]) for i in range(len(o))])
        crps_c = np.array([crps_samples(clim, o[i]) for i in range(len(o))])
        persist = origin.loc[s.index[have], f].to_numpy()
        res[f] = dict(n=int(len(o)), cov80=round(float(cov80), 3), cov95=round(float(cov95), 3),
                      mean_pit=round(float(pit.mean()), 3),
                      crps_model_median=round(float(np.nanmedian(crps_m)), 4),
                      crps_climatology_median=round(float(np.nanmedian(crps_c)), 4),
                      model_median_abs_err=round(float(np.median(np.abs(np.nanmedian(S, axis=1) - o))), 4),
                      persistence_median_abs_err=round(float(np.nanmedian(np.abs(persist - o))), 4),
                      sampled_q=[round(float(v), 4) for v in np.nanquantile(S[:, : min(S.shape[1], 50)], qs)],
                      realised_q=[round(float(v), 4) for v in np.nanquantile(o, qs)],
                      sampled_missing=round(float(np.mean(np.isnan(S))), 3))
    return res


if __name__ == "__main__":
    import argparse
    import json
    ap = argparse.ArgumentParser(prog="arf.sample", description="held-out one-year-ahead sample check")
    ap.add_argument("check")
    ap.add_argument("--model", required=True)
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--origins", type=int, default=3)
    ap.add_argument("--max-companies", type=int, default=None)
    ap.add_argument("--out", default=None, help="write the JSON report here")
    a = ap.parse_args()
    r = holdout_check(a.model, a.n, a.origins, max_companies=a.max_companies)
    s = json.dumps(r, indent=1)
    print(s)
    if a.out:
        from pathlib import Path
        Path(a.out).write_text(s)
