"""Pretraining on SEC frames and fine-tuning on ASX frames (SPEC §5.3), point-in-time by `--cutoff`.

  uv run python -m arf.train pretrain --cutoff 2026-12-16 [--out models/pretrain_2026-12-16]
  uv run python -m arf.train finetune --from models/pretrain_2026-12-16 --cutoff 2026-12-16 [--out ...]
  uv run python -m arf.train pretrain --synthetic --cutoff 2020-12-31   # smoke run on synthetic data (tests only)

Point-in-time: facts are filtered to report_date ≤ cutoff *before* frames are built (so later comparatives never fill
earlier frames), frames with available_date ≤ cutoff are kept, events dated ≤ cutoff, and macro values with
available_date ≤ cutoff (others become `na` tokens). The tokenizer is fit at pretraining on the training companies'
frames only (validation companies excluded) and macro history available at the cutoff; fine-tuning reuses it.
Validation split: ~10% of companies by a stable hash of the company id. Early stopping on validation loss.
A checkpoint directory holds `model.pt`, `tokenizer.json`, `config.json`, `meta.json` (cutoff, data, params,
curves, wall-clock, tokens/s) and `train.log`.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import time
import zlib
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from . import features as F_
from .model import FrameTransformer, ModelConfig, default_device
from .schema import FACT_COLUMNS
from .tokenizer import BOS, PAD, Tokenizer

ROOT = Path(__file__).resolve().parents[2]
VAL_SHARE = 10  # 1 in VAL_SHARE companies


# ---- data ---------------------------------------------------------------------------------------------------------
def is_val(company: str) -> bool:
    """Validation split by company; v2 chain ids (`TICKER|FY`, `TICKER|H1`) split on the ticker."""
    return zlib.crc32(str(company).split("|")[0].encode()) % VAL_SHARE == 0


def cutoff_frames(frames: pd.DataFrame, cutoff) -> pd.DataFrame:
    """Frames public by `cutoff` (available_date ≤ cutoff)."""
    return frames[pd.to_datetime(frames["available_date"]) <= pd.Timestamp(cutoff)].reset_index(drop=True)


def synthetic_facts(n_companies: int = 40, years=range(2005, 2021), seed: int = 0) -> pd.DataFrame:
    """SYNTHETIC facts for tests and smoke runs only (never written to data/). Revenue follows a random walk with a
    company-specific drift; margins and leverage are AR(1); a few companies slide into losses."""
    rng = np.random.default_rng(seed)
    rows = []
    for c in range(n_companies):
        rev, margin, lev = 100 * np.exp(rng.normal(0, 1)), rng.uniform(0.05, 0.3), rng.uniform(0.1, 0.6)
        drift, shares = rng.normal(0.03, 0.05), 100.0
        for y in years:
            rev *= math.exp(drift + rng.normal(0, 0.1))
            margin = 0.8 * margin + 0.2 * 0.15 + rng.normal(0, 0.03) - (0.05 if c % 10 == 0 and y > 2015 else 0)
            lev = min(max(0.7 * lev + 0.3 * 0.35 + rng.normal(0, 0.05), 0.0), 0.95)
            shares *= math.exp(max(rng.normal(0, 0.03), 0))
            ta = rev * 1.5
            ebitda = margin * rev
            da = 0.04 * rev
            debt = lev * ta * 0.6
            cash = 0.05 * ta
            fc = 0.05 * debt
            vals = dict(revenue=rev, ebit=ebitda - da, d_and_a=da, finance_costs=fc, finance_income=0.01 * cash,
                        profit_before_tax=ebitda - da - fc, npat=0.7 * (ebitda - da - fc), total_assets=ta,
                        total_liabilities=lev * ta, total_equity=(1 - lev) * ta, cash=cash,
                        borrowings_noncurrent=debt, cfo=0.9 * ebitda, capex_ppe=0.05 * rev,
                        dividends_paid=max(0.3 * 0.7 * (ebitda - da - fc), 0.0), employee_expense=0.3 * rev,
                        intangibles=0.1 * ta, shares_on_issue=shares)
            pe = pd.Timestamp(f"{y}-06-30")
            for f, v in vals.items():
                rows.append((f"SYN{c:03d}", y, pe, pe + pd.Timedelta(days=60), "current", f, v, "AUD", "", "",
                             "synthetic", "ok"))
    df = pd.DataFrame(rows, columns=list(FACT_COLUMNS))
    df["group"] = "nonfin"
    return df


def sec_excluded_ciks() -> set[int]:
    """CIKs never used for pretraining: ASX 200 dual listings (`data/sec/exclude_asx.csv`), which are in the ASX
    test set (leakage guard)."""
    p = ROOT / "data/sec/exclude_asx.csv"
    return set(pd.read_csv(p)["cik"].astype(int)) if p.exists() else set()


def load_frames(kind: str, cutoff, synthetic: bool = False, facts_path=None):
    """(frames, macro) for `kind` in {pretrain, finetune, finetune_v2}, restricted to the cutoff. `facts_path`
    overrides the SEC facts file (pretrain). `finetune_v2`: v2 frames (FY + H1 TTM) as two annual chains per company,
    company id `TICKER|FY` / `TICKER|H1` (SPEC_v2 §9)."""
    macro = F_.load_macro(ROOT / "data")
    if kind in ("finetune_v2", "finetune_v3"):
        if kind == "finetune_v2":
            from .halfyear import frames_v2_at as frames_at
        else:
            from .v3data import frames_v3_at as frames_at
        fr = frames_at(cutoff, ROOT / "data")
        return fr.assign(company=fr["company"] + "|" + fr["period"]), macro
    if synthetic:
        facts, groups, events, country = synthetic_facts(), None, None, "US" if kind == "pretrain" else "AU"
    elif kind == "pretrain":
        facts = pd.read_parquet(facts_path or ROOT / "data/sec/facts.parquet")
        facts = facts[~facts["cik"].astype(int).isin(sec_excluded_ciks())].copy()
        facts["report_date"] = pd.to_datetime(facts["report_date"])
        groups, events, country = None, None, "US"
    else:
        facts = F_.load_asx_facts(ROOT / "data")
        uni = pd.read_csv(ROOT / "data/universe/universe.csv")
        key = "ticker" if "ticker" in uni else uni.columns[0]
        groups = uni.set_index(key)["group"]
        events = F_.load_asx_events(ROOT / "data")
        if events is not None:
            events = events[pd.to_datetime(events["date"]) <= pd.Timestamp(cutoff)]
        country = "AU"
    facts = F_.facts_as_of(facts, cutoff)
    frames = cutoff_frames(F_.build_frames(facts, groups, events, country=country), cutoff)
    return frames, macro


def company_runs(frames: pd.DataFrame, tokens: np.ndarray) -> list[np.ndarray]:
    """Token blocks (n_frames, frame_len) per run of consecutive fiscal years per company."""
    runs = []
    f = frames.reset_index(drop=True)
    for _, idx in f.groupby("company").indices.items():
        idx = idx[np.argsort(f["fiscal_year"].to_numpy()[idx])]
        fy = f["fiscal_year"].to_numpy()[idx]
        breaks = np.flatnonzero(np.diff(fy) != 1) + 1
        runs += [tokens[part] for part in np.split(idx, breaks)]
    return runs


def windows(runs: list[np.ndarray], max_frames: int, rng: np.random.Generator | None) -> list[np.ndarray]:
    """Split runs into windows of ≤ max_frames frames; a random offset per run (rng) varies the context each epoch
    while every frame is a target exactly once per epoch."""
    out = []
    for r in runs:
        off = int(rng.integers(0, max_frames)) if (rng is not None and len(r) > max_frames) else 0
        starts = ([0] if off else []) + list(range(off, len(r), max_frames))
        bounds = starts + [len(r)]
        out += [r[a:b] for a, b in zip(bounds[:-1], bounds[1:]) if b > a]
    return out


def to_batch(ws: list[np.ndarray], device) -> tuple[torch.Tensor, torch.Tensor]:
    L = ws[0].shape[1]
    T = 1 + max(len(w) for w in ws) * L
    x = np.full((len(ws), T), PAD, np.int64)
    valid = np.zeros((len(ws), T), bool)
    for i, w in enumerate(ws):
        n = 1 + len(w) * L
        x[i, 0] = BOS
        x[i, 1:n] = w.ravel()
        valid[i, :n] = True
    return torch.from_numpy(x).to(device), torch.from_numpy(valid).to(device)


# ---- model io -----------------------------------------------------------------------------------------------------
def build_model(tok: Tokenizer, **cfg) -> FrameTransformer:
    c = ModelConfig(vocab_size=tok.vocab_size, frame_len=tok.frame_len, **cfg)
    return FrameTransformer(c, torch.from_numpy(tok.slot_allowed()), torch.from_numpy(tok.loss_slots()))


def save_checkpoint(out: Path, model: FrameTransformer, tok: Tokenizer, meta: dict) -> None:
    out.mkdir(parents=True, exist_ok=True)
    torch.save({k: v.detach().cpu() for k, v in model.state_dict().items()}, out / "model.pt")
    tok.save(out / "tokenizer.json")
    (out / "config.json").write_text(json.dumps(model.cfg.to_dict(), indent=1))
    (out / "meta.json").write_text(json.dumps(meta, indent=1, default=str))


def load_checkpoint(path, device=None):
    """(model in eval mode on device, tokenizer, meta)."""
    path = Path(path)
    device = device or default_device()
    tok = Tokenizer.load(path / "tokenizer.json")
    cfg = json.loads((path / "config.json").read_text())
    model = FrameTransformer(ModelConfig(**cfg), torch.from_numpy(tok.slot_allowed()),
                             torch.from_numpy(tok.loss_slots()))
    model.load_state_dict(torch.load(path / "model.pt", map_location="cpu"))
    meta = json.loads((path / "meta.json").read_text()) if (path / "meta.json").exists() else {}
    return model.to(device).eval(), tok, meta


# ---- training -----------------------------------------------------------------------------------------------------
@torch.no_grad()
def evaluate(model, ws, batch, device) -> float:
    model.eval()
    tot, n = 0.0, 0
    for i in range(0, len(ws), batch):
        x, v = to_batch(ws[i:i + batch], device)
        s, c = model.loss(x, v)
        tot, n = tot + float(s), n + int(c)
    return tot / max(n, 1)


def fit(model, train_runs, val_runs, *, epochs, batch, lr, patience, device, log, seed=0, warmup=200,
        weight_decay=0.1, max_steps=None, amp=True):
    """AdamW with linear warmup + cosine decay; early stopping on validation loss (restores the best weights).
    `amp`: bfloat16 autocast on MPS/CUDA (≈1.3× faster on Apple MPS); fp32 master weights; ignored on CPU."""
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    model.to(device)
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=weight_decay, betas=(0.9, 0.95))
    mf = model.cfg.max_frames
    val_ws = windows(val_runs, mf, None)
    steps_per_epoch = math.ceil(len(windows(train_runs, mf, None)) / batch)
    total = epochs * steps_per_epoch if max_steps is None else max_steps
    sched = torch.optim.lr_scheduler.LambdaLR(
        opt, lambda s: min(1.0, (s + 1) / warmup) * 0.5 * (1 + math.cos(math.pi * min(s / max(total, 1), 1.0))))
    best, best_state, bad, curve, step = float("inf"), None, 0, [], 0
    t0 = time.time()
    tokens_seen = 0
    for ep in range(epochs):
        model.train()
        ws = windows(train_runs, mf, rng)
        order = rng.permutation(len(ws))
        tl, tn, te = 0.0, 0, time.time()
        for i in range(0, len(ws), batch):
            x, v = to_batch([ws[j] for j in order[i:i + batch]], device)
            with torch.autocast(device.type, dtype=torch.bfloat16, enabled=amp and device.type != "cpu"):
                s, c = model.loss(x, v)
            loss = s / c.clamp(min=1)
            opt.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step()
            sched.step()
            step += 1
            tl, tn = tl + float(s.detach()), tn + int(c)
            tokens_seen += int(v.sum())
            if max_steps is not None and step >= max_steps:
                break
        vl = evaluate(model, val_ws, batch, device) if val_ws else float("nan")
        el = time.time() - t0
        rec = dict(epoch=ep + 1, step=step, train_loss=tl / max(tn, 1), val_loss=vl, elapsed_s=round(el, 1),
                   tokens_per_s=round(tokens_seen / el), epoch_s=round(time.time() - te, 1))
        curve.append(rec)
        log(json.dumps(rec))
        if vl < best - 1e-4 or not val_ws:
            best, bad = vl, 0
            best_state = {k: t.detach().clone() for k, t in model.state_dict().items()}
        else:
            bad += 1
            if bad >= patience:
                log(f"early stop at epoch {ep + 1}; best val {best:.4f}")
                break
        if max_steps is not None and step >= max_steps:
            break
    if best_state is not None:
        model.load_state_dict(best_state)
    return dict(curve=curve, best_val_loss=best, wall_clock_s=round(time.time() - t0, 1), steps=step,
                tokens_seen=tokens_seen, tokens_per_s=round(tokens_seen / max(time.time() - t0, 1e-9)))


def fit_tokenizer(frames: pd.DataFrame, macro: pd.DataFrame | None, cutoff) -> Tokenizer:
    """Tokenizer fit on training-split companies only (validation companies never inform the bins) and on macro
    values available by `cutoff`."""
    train = frames[~frames["company"].map(is_val).to_numpy()]
    return Tokenizer.fit(train, F_.macro_values_by_series(macro, cutoff) or None)


def run(args) -> Path:
    device = torch.device(args.device) if args.device else default_device()
    cutoff = pd.Timestamp(args.cutoff)
    frames, macro = load_frames(args.cmd, cutoff, args.synthetic, getattr(args, "facts", None))
    if args.max_companies:
        keep = sorted(frames["company"].unique())[: args.max_companies]
        frames = frames[frames["company"].isin(keep)]
    val_mask = frames["company"].map(is_val).to_numpy()
    tag = ("synthetic_" if args.synthetic else "") + f"{args.cmd}_{cutoff.date()}"
    out = Path(args.out) if args.out else ROOT / "models" / tag
    out.mkdir(parents=True, exist_ok=True)
    logf = open(out / "train.log", "a")

    def log(msg):
        line = f"{time.strftime('%H:%M:%S')} {msg}"
        print(line, flush=True)
        logf.write(line + "\n")
        logf.flush()

    parent = None
    if args.cmd == "pretrain":
        tok = fit_tokenizer(frames, macro, cutoff)
        cfg = dict(max_frames=args.max_frames, d_model=args.d_model, n_layers=args.n_layers, n_heads=args.n_heads,
                   d_ff=4 * args.d_model, dropout=args.dropout)
        model = build_model(tok, **cfg)
    else:
        parent = getattr(args, "from")
        model, tok, pmeta = load_checkpoint(parent, device)
        if pd.Timestamp(pmeta.get("cutoff", cutoff)) > cutoff:
            raise SystemExit(f"parent checkpoint cutoff {pmeta['cutoff']} is after {cutoff.date()}")
    frames = F_.attach_macro(frames, macro, cutoff, tok.macro_series)
    tokens = tok.encode_frames(frames)
    train_runs = company_runs(frames[~val_mask], tokens[~val_mask])
    val_runs = company_runs(frames[val_mask], tokens[val_mask])
    n_params = model.n_params()
    log(f"{args.cmd} cutoff={cutoff.date()} frames={len(frames)} companies={frames['company'].nunique()} "
        f"val_companies={frames.loc[val_mask, 'company'].nunique()} vocab={tok.vocab_size} "
        f"frame_len={tok.frame_len} params={n_params:,} device={device}")
    res = fit(model, train_runs, val_runs, epochs=args.epochs, batch=args.batch, lr=args.lr, patience=args.patience,
              device=device, log=log, seed=args.seed, warmup=args.warmup, max_steps=args.max_steps,
              amp=not args.no_amp)
    src = Path(getattr(args, "facts", None) or ROOT / "data/sec/facts.parquet")
    facts_sha = (hashlib.sha256(src.read_bytes()).hexdigest()[:16]
                 if args.cmd == "pretrain" and not args.synthetic and src.exists() else None)
    meta = dict(mode=args.cmd, cutoff=str(cutoff.date()), synthetic=args.synthetic, parent=parent,
                facts_sha256_16=facts_sha,
                excluded_ciks=sorted(sec_excluded_ciks()) if args.cmd == "pretrain" and not args.synthetic else [],
                facts=str(getattr(args, "facts", None) or ("data/sec/facts.parquet" if args.cmd == "pretrain"
                                                           else "data/asx/facts")),
                n_frames=len(frames), n_companies=int(frames["company"].nunique()),
                n_val_companies=int(frames.loc[val_mask, "company"].nunique()),
                fiscal_years=[int(frames["fiscal_year"].min()), int(frames["fiscal_year"].max())],
                max_available_date=str(pd.to_datetime(frames["available_date"]).max().date()),
                macro_series=tok.macro_series, n_params=n_params, device=str(device),
                args={k: v for k, v in vars(args).items()}, **res)
    save_checkpoint(out, model, tok, meta)
    log(f"saved {out} best_val={res['best_val_loss']:.4f} wall={res['wall_clock_s']}s "
        f"tokens/s={res['tokens_per_s']}")
    logf.close()
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(prog="arf.train", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("pretrain", "finetune"):
        p = sub.add_parser(name)
        p.add_argument("--cutoff", required=True, help="YYYY-MM-DD; only data public by then is used")
        p.add_argument("--out", help="checkpoint directory (default models/<mode>_<cutoff>)")
        p.add_argument("--epochs", type=int, default=40 if name == "pretrain" else 30)
        p.add_argument("--batch", type=int, default=64 if name == "pretrain" else 32)
        p.add_argument("--lr", type=float, default=3e-4 if name == "pretrain" else 1e-4)
        p.add_argument("--warmup", type=int, default=200 if name == "pretrain" else 20)
        p.add_argument("--patience", type=int, default=3 if name == "pretrain" else 4)
        p.add_argument("--max-steps", type=int, default=None)
        p.add_argument("--max-companies", type=int, default=None, help="debug: first N companies only")
        p.add_argument("--device", default=None)
        p.add_argument("--seed", type=int, default=0)
        p.add_argument("--no-amp", action="store_true", help="disable bfloat16 autocast")
        p.add_argument("--synthetic", action="store_true", help="smoke run on in-memory synthetic facts")
        if name == "pretrain":
            p.add_argument("--facts", default=None, help="SEC facts parquet (default data/sec/facts.parquet)")
            p.add_argument("--max-frames", type=int, default=8)
            p.add_argument("--d-model", type=int, default=256)
            p.add_argument("--n-layers", type=int, default=6)
            p.add_argument("--n-heads", type=int, default=8)
            p.add_argument("--dropout", type=float, default=0.1)
        else:
            p.add_argument("--from", required=True, help="pretrained checkpoint directory")
    run(ap.parse_args(argv))


if __name__ == "__main__":
    main()
