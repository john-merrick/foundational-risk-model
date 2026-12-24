"""v3 SEC pretraining (SPEC_v3 §4): the v1 cutoffs and hyperparameters with the v3 token vocabulary (adds the two
debt-maturity features). Checkpoints `models/pretrain_v3_<cutoff>`; existing checkpoints are skipped.

`uv run python -m arf.pretrain_v3 [--check]`  (`--check` reports SEC coverage of the new features and exits)
"""
from __future__ import annotations

import sys
from types import SimpleNamespace

import pandas as pd

from . import pipeline as P
from . import train as T

CUTOFFS = P.PRETRAIN_CUTOFFS


def ckpt(cutoff) -> "P.Path":
    usable = [c for c in CUTOFFS if pd.Timestamp(c) <= pd.Timestamp(cutoff)]
    return P.MODELS / f"pretrain_v3_{usable[-1]}"


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if "--check" in argv:
        fr, _ = T.load_frames("pretrain", CUTOFFS[-1])
        print(len(fr), fr[["st_debt_share", "st_debt_liquidity"]].notna().mean().round(3).to_dict())
        return
    for c in CUTOFFS:
        out = P.MODELS / f"pretrain_v3_{c}"
        if any(out.glob("*.pt")):
            continue
        args = SimpleNamespace(cmd="pretrain", cutoff=c, out=str(out), epochs=40, batch=64, lr=3e-4, warmup=200,
                               patience=3, max_steps=None, max_companies=None, device=None, seed=P.SEED,
                               no_amp=False, synthetic=False, facts=None, max_frames=8, d_model=256, n_layers=6,
                               n_heads=8, dropout=0.1)
        T.run(args)
        print(f"done {c}", flush=True)


if __name__ == "__main__":
    main()
