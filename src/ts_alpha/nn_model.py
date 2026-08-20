"""Recurrent / neural ternary classifiers for the model x window bench.

Same contract as model.py: fit on inner_train with early stopping on
inner_val, read out m = p_up - p_down. The sequence input for date t is the
lookback block X[t-L+1 .. t] of the SAME per-stock feature frame the tabular
models see, so the only difference against the tree models is the
architecture, not the information set (past bars only, no extra features).

Normalization: per-feature z-score with mean/std of the train rows, clipped
at +-5; NaN -> 0 after scaling (== train mean). Rows whose original feature
vector is entirely NaN score m = NaN (out of universe -> forced flat
downstream, same convention as model.score).

Determinism: torch.manual_seed per fit, single thread, no dropout at eval.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import torch
from torch import nn

N_CLASSES = 3
LOOKBACK = 20
HIDDEN = 64
MAX_EPOCHS = 100
PATIENCE = 10
BATCH = 128
LR = 1e-3
WEIGHT_DECAY = 1e-4


def _balanced_class_weights(y_enc: np.ndarray) -> torch.Tensor:
    counts = np.bincount(y_enc, minlength=N_CLASSES).astype(float)
    w = np.where(counts > 0, len(y_enc) / (N_CLASSES * np.maximum(counts, 1.0)),
                 0.0)
    return torch.tensor(w, dtype=torch.float32)


class _Scaler:
    """Train-rows z-score; NaN-safe (all-NaN train column scales to 0)."""

    def __init__(self, X_tr: np.ndarray) -> None:
        with np.errstate(all="ignore"):
            self.mu = np.nanmean(X_tr, axis=0)
            self.sd = np.nanstd(X_tr, axis=0)
        self.mu = np.nan_to_num(self.mu, nan=0.0)
        self.sd = np.where(np.isfinite(self.sd) & (self.sd > 1e-12),
                           self.sd, 1.0)

    def __call__(self, X: np.ndarray) -> np.ndarray:
        Z = (X - self.mu) / self.sd
        return np.clip(np.nan_to_num(Z, nan=0.0, posinf=5.0, neginf=-5.0),
                       -5.0, 5.0).astype(np.float32)


def build_sequences(X_full: pd.DataFrame, rows: pd.DatetimeIndex,
                    scaler: _Scaler, lookback: int = LOOKBACK) -> torch.Tensor:
    """(len(rows), lookback, n_features) lookback blocks ending at each row.

    Positions with fewer than ``lookback`` prior bars are left-padded with
    zeros (== train mean after scaling). Rows absent from X_full.index are
    all-zero blocks; the caller masks them to NaN via the original frame.
    """
    Z = scaler(X_full.values.astype(float))
    pos = X_full.index.get_indexer(rows)
    n, f = len(rows), Z.shape[1]
    out = np.zeros((n, lookback, f), dtype=np.float32)
    for i, p in enumerate(pos):
        if p < 0:
            continue
        lo = max(0, p - lookback + 1)
        blk = Z[lo:p + 1]
        out[i, lookback - blk.shape[0]:] = blk
    return torch.from_numpy(out)


class RNNClassifier(nn.Module):
    """LSTM/GRU trunk -> last hidden state -> linear head."""

    def __init__(self, n_features: int, kind: str = "lstm",
                 hidden: int = HIDDEN, layers: int = 1,
                 dropout: float = 0.0) -> None:
        super().__init__()
        rnn_cls = {"lstm": nn.LSTM, "gru": nn.GRU}[kind]
        self.rnn = rnn_cls(n_features, hidden, num_layers=layers,
                           batch_first=True,
                           dropout=dropout if layers > 1 else 0.0)
        self.head = nn.Linear(hidden, N_CLASSES)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        out, _ = self.rnn(x)
        return self.head(out[:, -1])


class ALSTMClassifier(nn.Module):
    """Attention-LSTM (qlib ALSTM): input projection -> LSTM -> additive
    temporal attention over all hidden states, concatenated with the last
    state before the head."""

    def __init__(self, n_features: int, hidden: int = HIDDEN,
                 layers: int = 1, dropout: float = 0.0) -> None:
        super().__init__()
        self.proj = nn.Sequential(nn.Linear(n_features, hidden), nn.Tanh())
        self.rnn = nn.LSTM(hidden, hidden, num_layers=layers,
                           batch_first=True,
                           dropout=dropout if layers > 1 else 0.0)
        self.att = nn.Sequential(nn.Linear(hidden, hidden), nn.Tanh(),
                                 nn.Linear(hidden, 1))
        self.head = nn.Linear(2 * hidden, N_CLASSES)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        out, _ = self.rnn(self.proj(x))                    # (B, L, H)
        w = torch.softmax(self.att(out), dim=1)            # (B, L, 1)
        ctx = (out * w).sum(dim=1)                         # (B, H)
        return self.head(torch.cat([ctx, out[:, -1]], dim=1))


def make_model(kind: str, n_features: int) -> nn.Module:
    if kind in ("lstm", "gru"):
        return RNNClassifier(n_features, kind)
    if kind == "alstm":
        return ALSTMClassifier(n_features)
    raise ValueError(kind)


def _epoch_val_loss(model: nn.Module, xb: torch.Tensor, yb: torch.Tensor,
                    crit: nn.Module) -> float:
    model.eval()
    with torch.no_grad():
        return float(crit(model(xb), yb))


def fit_nn_window(kind: str, X_full: pd.DataFrame,
                  tr_rows: pd.DatetimeIndex, y_tr: pd.Series,
                  val_rows: pd.DatetimeIndex, y_val: pd.Series,
                  *, seed: int) -> tuple[nn.Module, _Scaler] | None:
    """Train one window; None if degenerate (mirrors model.fit_window)."""
    if len(tr_rows) == 0 or y_tr.nunique() < N_CLASSES:
        return None
    torch.manual_seed(seed)
    torch.set_num_threads(1)

    scaler = _Scaler(X_full.reindex(tr_rows).values.astype(float))
    Xt = build_sequences(X_full, tr_rows, scaler)
    yt = torch.from_numpy((y_tr.values + 1.0).astype(np.int64))
    model = make_model(kind, X_full.shape[1])
    crit = nn.CrossEntropyLoss(weight=_balanced_class_weights(yt.numpy()))
    opt = torch.optim.Adam(model.parameters(), lr=LR,
                           weight_decay=WEIGHT_DECAY)

    valid_ok = len(val_rows) >= 10 and y_val.nunique() >= 2
    if valid_ok:
        Xv = build_sequences(X_full, val_rows, scaler)
        yv = torch.from_numpy((y_val.values + 1.0).astype(np.int64))
        val_crit = nn.CrossEntropyLoss(
            weight=_balanced_class_weights(yv.numpy()))

    best_loss, best_state, bad = float("inf"), None, 0
    n = len(Xt)
    max_epochs = MAX_EPOCHS if valid_ok else 30
    for _epoch in range(max_epochs):
        model.train()
        perm = torch.randperm(n)
        for lo in range(0, n, BATCH):
            idx = perm[lo:lo + BATCH]
            opt.zero_grad()
            loss = crit(model(Xt[idx]), yt[idx])
            loss.backward()
            opt.step()
        if not valid_ok:
            continue
        vl = _epoch_val_loss(model, Xv, yv, val_crit)
        if vl < best_loss - 1e-5:
            best_loss, bad = vl, 0
            best_state = {k: v.detach().clone()
                          for k, v in model.state_dict().items()}
        else:
            bad += 1
            if bad >= PATIENCE:
                break
    if best_state is not None:
        model.load_state_dict(best_state)
    model.eval()
    return model, scaler


def score_nn(fitted: tuple[nn.Module, _Scaler] | None, X_full: pd.DataFrame,
             rows: pd.DatetimeIndex) -> pd.Series:
    """m = p_up - p_down over ``rows``; NaN where the row has no features."""
    if fitted is None or len(rows) == 0:
        return pd.Series(np.nan, index=rows)
    model, scaler = fitted
    xb = build_sequences(X_full, rows, scaler)
    with torch.no_grad():
        proba = torch.softmax(model(xb), dim=1).numpy()
    m = pd.Series(proba[:, 2] - proba[:, 0], index=rows)
    m[X_full.reindex(rows).isna().all(axis=1).values] = np.nan
    return m
