"""Decoder-only transformer over frame token sequences (SPEC §5.3).

Sequence = `<bos>` + frames of `frame_len` tokens. Position p ≥ 1 has slot (p − 1) % frame_len and frame index
(p − 1) // frame_len; the input embedding is token + slot + frame-index embeddings (learned), `<bos>` uses an extra
slot id. Attention is causal (pre-LN blocks). Logits at position p predict the token at p + 1 and are restricted to the
tokens allowed in that slot; the loss counts only targets in company feature / event slots (header and macro tokens
are conditioning).

`prefill` + `step` implement a key/value cache where a company's history prefix is computed once and shared across all
sampled paths (broadcast, no copy), which makes 200 companies × 500 paths × 2 years cheap on one GPU/MPS device.
"""
from __future__ import annotations

import math
from dataclasses import asdict, dataclass

import torch
import torch.nn as nn
import torch.nn.functional as F


@dataclass
class ModelConfig:
    vocab_size: int
    frame_len: int
    max_frames: int = 8
    d_model: int = 256
    n_layers: int = 6
    n_heads: int = 8
    d_ff: int = 1024
    dropout: float = 0.1

    def to_dict(self) -> dict:
        return asdict(self)


def default_device() -> torch.device:
    return torch.device("mps" if torch.backends.mps.is_available() else
                        "cuda" if torch.cuda.is_available() else "cpu")


class Block(nn.Module):
    def __init__(self, c: ModelConfig):
        super().__init__()
        self.h, self.dh = c.n_heads, c.d_model // c.n_heads
        self.ln1 = nn.LayerNorm(c.d_model)
        self.qkv = nn.Linear(c.d_model, 3 * c.d_model)
        self.proj = nn.Linear(c.d_model, c.d_model)
        self.ln2 = nn.LayerNorm(c.d_model)
        self.mlp = nn.Sequential(nn.Linear(c.d_model, c.d_ff), nn.GELU(), nn.Linear(c.d_ff, c.d_model))
        self.drop = nn.Dropout(c.dropout)
        self.p = c.dropout

    def _qkv(self, x):
        q, k, v = self.qkv(self.ln1(x)).split(self.h * self.dh, dim=-1)
        shape = x.shape[:-1] + (self.h, self.dh)
        # (..., T, h, dh) -> (..., h, T, dh)
        return (t.view(shape).transpose(-2, -3) for t in (q, k, v))

    def _out(self, x, a):
        a = a.transpose(-2, -3).reshape(x.shape)
        x = x + self.drop(self.proj(a))
        return x + self.drop(self.mlp(self.ln2(x)))

    def forward(self, x):
        q, k, v = self._qkv(x)
        a = F.scaled_dot_product_attention(q, k, v, is_causal=True, dropout_p=self.p if self.training else 0.0)
        return self._out(x, a), (k, v)

    def step(self, x, prefix, suffix, t):
        """x: (C, n, 1, d). prefix: (k, v) each (C, h, P, dh). suffix: (k, v) each (C, n, h, S, dh); position t of
        the suffix is filled with this token's key/value and attention covers prefix + suffix[:t+1]."""
        q, k, v = self._qkv(x)  # (C, n, h, 1, dh)
        sk, sv = suffix
        sk[:, :, :, t] = k[:, :, :, 0]
        sv[:, :, :, t] = v[:, :, :, 0]
        scale = 1.0 / math.sqrt(self.dh)
        qp = q[:, :, :, 0].transpose(1, 2)  # (C, h, n, dh): paths act as query rows against the shared prefix
        sp = (qp @ prefix[0].transpose(-1, -2)) * scale  # (C, h, n, P)
        ss = (q @ sk[:, :, :, : t + 1].transpose(-1, -2))[:, :, :, 0] * scale  # (C, n, h, t+1)
        P = sp.shape[-1]
        w = torch.softmax(torch.cat([sp.transpose(1, 2), ss], dim=-1), dim=-1)  # (C, n, h, P+t+1)
        ap = (w[..., :P].transpose(1, 2) @ prefix[1]).transpose(1, 2)  # (C, n, h, dh)
        as_ = (w[..., P:].unsqueeze(-2) @ sv[:, :, :, : t + 1])[:, :, :, 0]  # (C, n, h, dh)
        return self._out(x, (ap + as_).unsqueeze(-2))


class FrameTransformer(nn.Module):
    def __init__(self, c: ModelConfig, slot_allowed: torch.Tensor, loss_slots: torch.Tensor):
        super().__init__()
        self.cfg = c
        self.tok = nn.Embedding(c.vocab_size, c.d_model)
        self.slot = nn.Embedding(c.frame_len + 1, c.d_model)  # last id = <bos>
        self.frame = nn.Embedding(c.max_frames + 1, c.d_model)
        self.drop = nn.Dropout(c.dropout)
        self.blocks = nn.ModuleList(Block(c) for _ in range(c.n_layers))
        self.ln = nn.LayerNorm(c.d_model)
        self.head = nn.Linear(c.d_model, c.vocab_size, bias=False)
        self.head.weight = self.tok.weight  # tied
        # Additive logit mask for the token *after* each position: target slot of position p is p % frame_len.
        bias = torch.zeros(c.frame_len, c.vocab_size).masked_fill(~slot_allowed.bool(), float("-inf"))
        self.register_buffer("slot_bias", bias, persistent=False)
        self.register_buffer("loss_slots", loss_slots.bool(), persistent=False)
        self.apply(self._init)

    @staticmethod
    def _init(m):
        if isinstance(m, (nn.Linear, nn.Embedding)):
            nn.init.normal_(m.weight, std=0.02)
        if isinstance(m, nn.Linear) and m.bias is not None:
            nn.init.zeros_(m.bias)

    def n_params(self) -> int:
        return sum(p.numel() for p in self.parameters())

    def _pos_ids(self, positions: torch.Tensor):
        L = self.cfg.frame_len
        slot = torch.where(positions == 0, L, (positions - 1) % L)
        frame = torch.where(positions == 0, 0, (positions - 1) // L).clamp(max=self.cfg.max_frames)
        return slot, frame

    def embed(self, tokens: torch.Tensor, positions: torch.Tensor):
        slot, frame = self._pos_ids(positions)
        return self.drop(self.tok(tokens) + self.slot(slot) + self.frame(frame))

    def _logits(self, h, positions):
        logits = self.head(self.ln(h))
        return logits + self.slot_bias[positions % self.cfg.frame_len]

    def forward(self, tokens: torch.Tensor):
        """tokens (B, T) starting with <bos> → slot-restricted logits (B, T, V)."""
        pos = torch.arange(tokens.shape[1], device=tokens.device)
        x = self.embed(tokens, pos)
        for b in self.blocks:
            x, _ = b(x)
        return self._logits(x, pos)

    def loss(self, tokens: torch.Tensor, valid: torch.Tensor):
        """Mean next-token NLL over feature/event targets. `valid` (B, T) marks real (non-pad) tokens.
        Returns (sum_nll, n_targets)."""
        logits = self.forward(tokens[:, :-1])
        tgt = tokens[:, 1:]
        pos = torch.arange(tgt.shape[1], device=tokens.device)
        mask = valid[:, 1:] & self.loss_slots[pos % self.cfg.frame_len]
        tgt = tgt.masked_fill(~mask, -100)
        nll = F.cross_entropy(logits.reshape(-1, logits.shape[-1]), tgt.reshape(-1), reduction="sum",
                              ignore_index=-100)
        return nll, mask.sum()

    # ---- cached incremental decoding ----------------------------------------------------------------------------
    @torch.no_grad()
    def prefill(self, tokens: torch.Tensor):
        """tokens (C, P) → (logits for position P (C, V), per-layer prefix (k, v))."""
        pos = torch.arange(tokens.shape[1], device=tokens.device)
        x = self.embed(tokens, pos)
        cache = []
        for b in self.blocks:
            x, kv = b(x)
            cache.append(kv)
        return self._logits(x[:, -1:], pos[-1:])[:, 0], cache

    def new_suffix(self, C: int, n: int, S: int, device, dtype=torch.float32):
        h, dh = self.cfg.n_heads, self.cfg.d_model // self.cfg.n_heads
        return [(torch.empty(C, n, h, S, dh, device=device, dtype=dtype),
                 torch.empty(C, n, h, S, dh, device=device, dtype=dtype)) for _ in self.blocks]

    @torch.no_grad()
    def step(self, tokens: torch.Tensor, position: int, prefix, suffix, t: int):
        """tokens (C, n) at absolute `position` (suffix index t) → logits (C, n, V) for position + 1."""
        pos = torch.tensor([position], device=tokens.device)
        x = self.embed(tokens.unsqueeze(-1), pos)  # (C, n, 1, d)
        for b, pre, suf in zip(self.blocks, prefix, suffix):
            x = b.step(x, pre, suf, t)
        return self._logits(x, pos)[:, :, 0]
