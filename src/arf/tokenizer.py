"""Frame tokenizer (SPEC §5.1): fixed-order tokens per company-year, JSON-serialisable.

Frame layout (one token per slot, always in this order):
  header   group, country, size bucket
  macro    one token per macro series (`Tokenizer.macro_series`), quantised, or `na`
  features one token per `arf.features.TOKEN_FEATURES`, quantised, or `na`
  events   one token per `arf.schema.EVENT_TYPES`: `0`, `1` or `na` (unknown, e.g. SEC data)
A sequence is `<bos>` followed by consecutive frames. No company identifiers are tokens.

Quantisation (`Bins`, fit on training values only): interior edges are the quantiles of the training values at
`linspace(tail_q, 1 − tail_q, n_bins + 1)`; values repeated across several quantiles (point masses such as 0 or the
interest-cover cap) get their own exact `atom` token; values below the first / at or above the last edge fall into
open-ended `lo` / `hi` tail tokens that store up to `max_tail` empirical training tail values. Decoding samples
uniformly within an interior bin, returns the atom value exactly, and draws a stored tail value for tail tokens.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from .features import EVENT_COLUMNS, N_SIZE_BUCKETS, TOKEN_FEATURES
from .schema import EVENT_TYPES, GROUPS

SPECIALS = ("<pad>", "<bos>")
COUNTRIES = ("AU", "US")
PAD, BOS = 0, 1


@dataclass
class Bins:
    """Quantile bins for one variable. Local token order: lo, b0..b{k-1}, a0..a{m-1}, hi, na."""
    edges: list[float]
    atoms: list[float]
    lo_tail: list[float]
    hi_tail: list[float]

    @classmethod
    def fit(cls, values, n_bins: int, tail_q: float, max_tail: int = 256, seed: int = 0) -> "Bins":
        x = np.asarray(values, float)
        x = x[np.isfinite(x)]
        if len(x) == 0:
            return cls([0.0], [], [], [])
        raw = np.quantile(x, np.linspace(tail_q, 1 - tail_q, n_bins + 1))
        vals, counts = np.unique(raw, return_counts=True)
        atoms = [float(v) for v, c in zip(vals, counts) if c > 1 and np.any(x == v)]
        edges = [float(v) for v in vals]
        rng = np.random.default_rng(seed)
        atom_arr = np.array(atoms)
        lo = x[x < edges[0]]
        hi = x[(x >= edges[-1]) & ~np.isin(x, atom_arr)]

        def sub(a):
            a = np.sort(a)
            return [float(v) for v in (rng.choice(a, max_tail, replace=False) if len(a) > max_tail else a)]
        return cls(edges, atoms, sub(lo), sub(hi))

    @property
    def n_interior(self) -> int:
        return max(len(self.edges) - 1, 0)

    @property
    def size(self) -> int:
        return 1 + self.n_interior + len(self.atoms) + 2

    def names(self) -> list[str]:
        return (["lo"] + [f"b{i}" for i in range(self.n_interior)] + [f"a{j}" for j in range(len(self.atoms))]
                + ["hi", "na"])

    def encode(self, values) -> np.ndarray:
        x = np.asarray(values, float)
        e = np.asarray(self.edges)
        k = self.n_interior
        out = np.empty(len(x), np.int64)
        idx = np.searchsorted(e, x, side="right") - 1  # interior bin i: e[i] <= x < e[i+1]
        out[:] = 1 + np.clip(idx, 0, max(k - 1, 0))
        out[x < e[0]] = 0
        out[x >= e[-1]] = 1 + k + len(self.atoms)
        for j, a in enumerate(self.atoms):
            out[x == a] = 1 + k + j
        out[~np.isfinite(x)] = self.size - 1
        return out

    def decode(self, idx, rng: np.random.Generator) -> np.ndarray:
        idx = np.asarray(idx, np.int64)
        k, m = self.n_interior, len(self.atoms)
        e = np.asarray(self.edges)
        out = np.full(len(idx), np.nan)
        interior = (idx >= 1) & (idx <= k)
        if interior.any():
            i = idx[interior] - 1
            v = e[i] + rng.random(interior.sum()) * (e[i + 1] - e[i])
            # float rounding on very narrow bins (or a lower edge that is an atom) can move a draw out of its bin
            for fix in ((e[i] + e[i + 1]) / 2, np.nextafter(e[i], e[i + 1])):
                bad = self.encode(v) != idx[interior]
                v[bad] = fix[bad]
            out[interior] = v
        atom = (idx > k) & (idx <= k + m)
        if atom.any():
            out[atom] = np.asarray(self.atoms)[idx[atom] - 1 - k]
        for code, tail, edge in ((0, self.lo_tail, e[0]), (1 + k + m, self.hi_tail, e[-1])):
            sel = idx == code
            if sel.any():
                out[sel] = rng.choice(np.asarray(tail), sel.sum()) if tail else edge
        return out


@dataclass
class Tokenizer:
    features: dict[str, Bins]
    macro: dict[str, Bins]
    vocab: list[str] = field(default_factory=list)
    slots: list[tuple[str, str]] = field(default_factory=list)  # (kind, name) per frame position

    # ---- construction -------------------------------------------------------------------------------------------
    @classmethod
    def fit(cls, frames: pd.DataFrame, macro_values: dict[str, np.ndarray] | None = None, n_bins: int = 64,
            tail_q: float = 0.01, macro_bins: int = 16, macro_tail_q: float = 0.02) -> "Tokenizer":
        """Fit feature bins on `frames` (training split only) and macro bins on `macro_values` (series → values
        available at the cutoff); when `macro_values` is None, the frames' `m_<series>` columns are used."""
        feats = {f: Bins.fit(frames[f].to_numpy(float), n_bins, tail_q) for f in TOKEN_FEATURES}
        if macro_values is None:
            macro_values = {c[2:]: frames[c].to_numpy(float) for c in frames.columns if c.startswith("m_")}
        macro = {s: Bins.fit(v, macro_bins, macro_tail_q) for s, v in sorted(macro_values.items())}
        tok = cls(feats, macro)
        tok._build()
        return tok

    def _build(self) -> None:
        v = list(SPECIALS)
        v += [f"group:{g}" for g in GROUPS] + [f"country:{c}" for c in COUNTRIES]
        v += [f"size:{s}" for s in range(-1, N_SIZE_BUCKETS)]
        self.slots = [("header", "group"), ("header", "country"), ("header", "size")]
        self._offset: dict[str, int] = {}
        for kind, table in (("macro", self.macro), ("feature", self.features)):
            for name, b in table.items():
                self._offset[f"{kind}:{name}"] = len(v)
                v += [f"{kind[0]}:{name}:{t}" for t in b.names()]
                self.slots.append((kind, name))
        for e in EVENT_TYPES:
            self._offset[f"event:{e}"] = len(v)
            v += [f"e:{e}:{t}" for t in ("0", "1", "na")]
            self.slots.append(("event", e))
        self.vocab = v
        self._index = {t: i for i, t in enumerate(v)}

    # ---- properties ---------------------------------------------------------------------------------------------
    @property
    def frame_len(self) -> int:
        return len(self.slots)

    @property
    def vocab_size(self) -> int:
        return len(self.vocab)

    @property
    def macro_series(self) -> list[str]:
        return list(self.macro)

    def slot_allowed(self) -> np.ndarray:
        """(frame_len, vocab) bool: tokens permitted at each slot."""
        m = np.zeros((self.frame_len, self.vocab_size), bool)
        for s, (kind, name) in enumerate(self.slots):
            prefix = {"header": f"{name}:"}.get(kind)
            if kind == "header":
                m[s] = [t.startswith(prefix) for t in self.vocab]
            else:
                o = self._offset[f"{kind}:{name}"]
                m[s, o:o + self._slot_size(kind, name)] = True
        return m

    def loss_slots(self) -> np.ndarray:
        """(frame_len,) bool: slots predicted with loss (company features and events)."""
        return np.array([k in ("feature", "event") for k, _ in self.slots])

    def _slot_size(self, kind: str, name: str) -> int:
        if kind == "event":
            return 3
        return (self.macro if kind == "macro" else self.features)[name].size

    # ---- encode / decode ----------------------------------------------------------------------------------------
    def encode_frames(self, frames: pd.DataFrame) -> np.ndarray:
        """(n_frames, frame_len) int64 token ids, deterministic."""
        n = len(frames)
        out = np.empty((n, self.frame_len), np.int64)
        for s, (kind, name) in enumerate(self.slots):
            if kind == "header":
                col = {"size": "size_bucket"}.get(name, name)
                vals = frames[col].astype(int if name == "size" else str).to_numpy() if col in frames else None
                keys = [f"{name}:{x}" for x in vals] if vals is not None else [f"{name}:-1"] * n
                out[:, s] = [self._index[k] for k in keys]
            elif kind == "event":
                col = f"ev_{name}"
                x = frames[col].to_numpy(float) if col in frames else np.full(n, np.nan)
                local = np.where(np.isnan(x), 2, (x > 0).astype(int))
                out[:, s] = self._offset[f"event:{name}"] + local
            else:
                col = name if kind == "feature" else f"m_{name}"
                x = frames[col].to_numpy(float) if col in frames else np.full(n, np.nan)
                b = self.features[name] if kind == "feature" else self.macro[name]
                out[:, s] = self._offset[f"{kind}:{name}"] + b.encode(x)
        return out

    def encode_macro(self, values: np.ndarray) -> np.ndarray:
        """Macro token ids for values (..., n_macro) in `macro_series` order (NaN → `na`)."""
        v = np.asarray(values, float)
        out = np.empty(v.shape, np.int64)
        for j, s in enumerate(self.macro):
            out[..., j] = self._offset[f"macro:{s}"] + self.macro[s].encode(v[..., j].ravel()).reshape(v.shape[:-1])
        return out

    def decode_frames(self, tokens: np.ndarray, rng: np.random.Generator) -> pd.DataFrame:
        """Feature and event values from (n, frame_len) token ids; feature values sampled within bins."""
        tokens = np.asarray(tokens)
        cols: dict[str, np.ndarray] = {}
        for s, (kind, name) in enumerate(self.slots):
            if kind == "feature":
                cols[name] = self.features[name].decode(tokens[:, s] - self._offset[f"feature:{name}"], rng)
            elif kind == "event":
                local = tokens[:, s] - self._offset[f"event:{name}"]
                cols[f"ev_{name}"] = np.where(local == 2, np.nan, (local == 1).astype(float))
        return pd.DataFrame(cols, columns=list(TOKEN_FEATURES) + list(EVENT_COLUMNS))

    def tokens_to_str(self, ids) -> list[str]:
        return [self.vocab[i] for i in ids]

    # ---- serialisation ------------------------------------------------------------------------------------------
    def to_json(self) -> str:
        enc = lambda t: {k: vars(b) for k, b in t.items()}  # noqa: E731
        return json.dumps({"features": enc(self.features), "macro": enc(self.macro)})

    @classmethod
    def from_json(cls, s: str) -> "Tokenizer":
        d = json.loads(s)
        tok = cls({k: Bins(**b) for k, b in d["features"].items()},
                  {k: Bins(**b) for k, b in d["macro"].items()})
        tok._build()
        return tok

    def save(self, path) -> None:
        Path(path).write_text(self.to_json())

    @classmethod
    def load(cls, path) -> "Tokenizer":
        return cls.from_json(Path(path).read_text())
