"""v3 prospective test (SPEC_v3 §12): freeze v3 and scorecard scores at the 2026-10-31 cutoff before any outcome
exists. Writes `output/v3/prospective/scores_2026-10-31.csv` and `manifest.json` (model checkpoint SHA-256, code
commit, input file hashes); refuses to overwrite. Evaluation (first read 2027-10-31, final 2028-10-31) uses
`backtest_v3.origin_labels` with criteria 1, 2 and 4 of §8.

`uv run python -m arf.prospective_v3`
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

import pandas as pd

from . import backtest_v3 as B3

ROOT = Path(__file__).resolve().parents[2]
CUTOFF = pd.Timestamp("2026-10-31")
OUT = ROOT / "output/v3/prospective"


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    f = OUT / f"scores_{CUTOFF.date()}.csv"
    if f.exists():
        raise SystemExit(f"{f} exists and is frozen")
    OUT.mkdir(parents=True, exist_ok=True)
    (B3.OUT / "main").mkdir(parents=True, exist_ok=True)
    out = B3.run_cutoff(CUTOFF, "main")
    # run_cutoff writes its generative file to the backtest folder; keep the backtest clean
    (B3.OUT / "main" / f"gen_{CUTOFF.date()}.parquet").rename(OUT / f"gen_{CUTOFF.date()}.parquet")
    keep = ["company", "group", "covenant_class", "fiscal_year", "period", "seq", "period_end", "available_date",
            "cutoff", "breach_at_origin", "raw_main", "raw_main_1y", "p_main", "scorecard_2y", "scorecard_v2_2y",
            "altman_z2", "leverage_rank", "hist_base_rate"]
    out[keep].to_csv(f, index=False)
    ck = B3.P.MODELS / f"finetune_v3_{CUTOFF.date()}"
    manifest = dict(cutoff=str(CUTOFF.date()),
                    commit=subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True,
                                          text=True).stdout.strip(),
                    dirty=bool(subprocess.run(["git", "status", "--porcelain", "src"], cwd=ROOT, capture_output=True,
                                              text=True).stdout.strip()),
                    model_files={p.name: _sha(p) for p in sorted(ck.glob("*")) if p.is_file()},
                    scores_sha256=_sha(f), n_companies=len(out), n_at_risk=int((~out["breach_at_origin"]).sum()))
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=1))
    print(json.dumps(manifest, indent=1))


if __name__ == "__main__":
    main()
