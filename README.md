# ASX Risk Foundation Model (v1)

A small generative model of company fundamentals, trained locally, that produces forward financial-stress
probabilities for every ASX 200 company from filings and official statistics only (no market prices). It is
pretrained on US SEC XBRL filings, fine-tuned on ASX annual reports, and validated walk-forward FY2012–FY2023.

- Specification, labels and the pre-registered pass/fail rule: [`SPEC.md`](SPEC.md) (change log in §10).
- Pitch report: `output/report.html` (built by `python -m arf.pipeline report`).
- Earlier structural-model work (pre-v1) is preserved read-only under `legacy/`.

## How it works

```
ASX announcements ──► annual reports (PDF) ──► page text ──► LM extraction (cited, checked) ──┐
SEC XBRL company facts ───────────────────────────────────────────────────────────────────────┤
RBA / BEA / BLS / Fed macro ──────────────────────────────────────────────────────────────────┤
ASX headlines + report text ──► events (rules + LM judge) ─────────────────────────────────────┤
                                                                                              ▼
              company-year frames (24 ratios + 8 event flags + macro) ──► tokens (44 per year)
                                                                                              ▼
              decoder transformer (5.2M params): pretrain SEC ► fine-tune ASX (point-in-time cutoffs)
                                                                                              ▼
              500 sampled 2-year futures per company under historical macro scenarios
                                                                                              ▼
              coded engine: covenant-style breach rules ──► P(stress 1y/2y), distance to distress
```

- **Frames** (`src/arf/features.py`): one row per company-year of unit-free ratios (margins, net debt/EBITDA on a
  bank basis, interest cover, gearing, cash conversion, cost shares, …) and event flags. EBIT/EBITDA add back
  impairments (covenant basis).
- **Model** (`src/arf/model.py`, `train.py`, `sample.py`): next-token prediction over company histories; sampling
  generates future frames conditioned on macro paths; the same scenario index is shared across companies, so paths
  are joint scenarios.
- **Engine** (`src/arf/engine.py`): breach rules per sector group (SPEC §5.4) — the only place risk logic lives;
  used both for sampled paths and for realised labels (`src/arf/labels.py`).
- **Evaluation** (`src/arf/evaluate.py`, `benchmarks.py`, `metrics.py`): walk-forward origins with point-in-time
  frames and fine-tuning at each cutoff, compared with leverage rank, a logistic accounting scorecard, Altman Z''
  and a structural (own-history resampling) benchmark.

## Reproduce

```bash
uv sync
# data (each step is resumable and cached)
uv run python -m arf.asx.cli universe
uv run python -m arf.asx.cli announcements --interval 1.0
uv run python -m arf.asx.cli download --interval 1.0     # selects and downloads annual reports, extracts page text
uv run python -m arf.asx.cli ocr                         # OCR for unreadable PDFs
uv run python -m arf.sec download && uv run python -m arf.sec build
uv run --with xlrd python -m arf.macro fetch && uv run python -m arf.macro build
# extraction (language-model calls; run from an omp eval kernel — see src/arf/extract/run.py)
# events: scripts/judge_events.py in an omp eval kernel, then
uv run python -m arf.pipeline events
# model, backtest, scores, report
uv run python -m arf.pipeline pretrain     # SEC checkpoints at each backtest cutoff
uv run python -m arf.pipeline backtest     # walk-forward FY2012–FY2023 → output/backtest/
uv run python -m arf.pipeline current      # today's scores → output/current/scores.csv
uv run python -m arf.pipeline report       # → output/report.html
uv run pytest -q
```

Large artefacts are git-ignored and reproducible: PDFs and page text (`data/asx/docs/*/`), the SEC API cache
(`data/sec/raw/`), model checkpoints (`models/`).

## Data rules

Every ASX value cites its document (`doc_ids_id`) and page; values failing provenance or unit checks are dropped
(`arf.features.DROP_CHECKS`); nothing is imputed. Every value carries its publication date, and backtests use only
data public at each cutoff. See `data/asx/docs/coverage_summary.md`, `data/sec/coverage.md`, `data/macro/catalog.csv`.

**Licensing note:** ASX's terms for announcement PDFs require "the express written authority of ASX" for commercial
use (quote and URL in `data/asx/docs/coverage_summary.md`). Internal use needs sign-off before production.
