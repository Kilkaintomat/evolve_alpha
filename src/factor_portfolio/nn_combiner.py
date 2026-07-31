"""NN-комбайнер библиотеки факторов: LSTM / GRU / ALSTM с регрессионной головой.

Кросс-секционная постановка, та же, что у ладдера Combiner: вход — библиотечные
факторы, выход — один скор на (бар, бумага), таргет — форвардный резидуальный
ретёрн (как в _train_xy стадии 3). Отличие от табличных мод: вход для точки
(t, s) — блок последних ``lookback`` баров кросс-секционно z-скорированных
значений всех факторов бумаги s, поэтому модель видит динамику фактора, а не
только его последний срез.

Архитектуры повторяют src/ts_alpha/nn_model.py (бенч ts_alpha), голова заменена
на регрессию (1 выход, MSE). Ранний стоп — по хвосту обучающего окна (последние
``inner_frac`` баров TRAIN, с зазором skip-баров), выборка допуска не участвует.

Использование:
    nn = NNCombiner("lstm").fit(wides_train, target_wide, seed=0)
    score_wide = nn.predict_wide(wides_eval)   # dates x secids
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import torch
from torch import nn

from factor_portfolio.combiner import _xs_zscore

LOOKBACK = 20
HIDDEN = 64
MAX_EPOCHS = 30
PATIENCE = 4
BATCH = 1024
LR = 1e-3
WEIGHT_DECAY = 1e-4
INNER_FRAC = 0.1
SKIP_BARS = 2


class _RNNReg(nn.Module):
    def __init__(self, n_features: int, kind: str, hidden: int = HIDDEN) -> None:
        super().__init__()
        rnn_cls = {"lstm": nn.LSTM, "gru": nn.GRU}[kind]
        self.rnn = rnn_cls(n_features, hidden, num_layers=1, batch_first=True)
        self.head = nn.Linear(hidden, 1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        out, _ = self.rnn(x)
        return self.head(out[:, -1]).squeeze(-1)


class _ALSTMReg(nn.Module):
    """qlib ALSTM: проекция входа -> LSTM -> аддитивное темпоральное внимание."""

    def __init__(self, n_features: int, hidden: int = HIDDEN) -> None:
        super().__init__()
        self.proj = nn.Sequential(nn.Linear(n_features, hidden), nn.Tanh())
        self.rnn = nn.LSTM(hidden, hidden, num_layers=1, batch_first=True)
        self.att = nn.Sequential(nn.Linear(hidden, hidden), nn.Tanh(),
                                 nn.Linear(hidden, 1))
        self.head = nn.Linear(2 * hidden, 1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        out, _ = self.rnn(self.proj(x))
        w = torch.softmax(self.att(out), dim=1)
        ctx = (out * w).sum(dim=1)
        return self.head(torch.cat([ctx, out[:, -1]], dim=1)).squeeze(-1)


def _make_model(kind: str, n_features: int) -> nn.Module:
    if kind in ("lstm", "gru"):
        return _RNNReg(n_features, kind)
    if kind == "alstm":
        return _ALSTMReg(n_features)
    raise ValueError(kind)


def _stock_blocks(wides: dict[str, pd.DataFrame]) -> tuple[pd.DatetimeIndex, list[str], np.ndarray]:
    """(dates, secids, массив dates x secids x n_factors) из кросс-секционных z-скоров."""
    fids = list(wides)
    z0 = _xs_zscore(wides[fids[0]])
    dates, secids = z0.index, list(z0.columns)
    cube = np.empty((len(dates), len(secids), len(fids)), dtype=np.float32)
    cube[:, :, 0] = z0.values
    for j, fid in enumerate(fids[1:], start=1):
        z = _xs_zscore(wides[fid]).reindex(index=dates, columns=secids)
        cube[:, :, j] = z.values.astype(np.float32)
    return dates, secids, np.nan_to_num(cube, nan=0.0)


def _sequences(cube: np.ndarray, t_idx: np.ndarray, s_idx: np.ndarray,
               lookback: int) -> torch.Tensor:
    """Блоки (len(idx), lookback, n_factors), паддинг нулями слева."""
    n, f = len(t_idx), cube.shape[2]
    out = np.zeros((n, lookback, f), dtype=np.float32)
    for i, (t, s) in enumerate(zip(t_idx, s_idx)):
        lo = max(0, t - lookback + 1)
        blk = cube[lo:t + 1, s, :]
        out[i, lookback - blk.shape[0]:] = blk
    return torch.from_numpy(out)


class NNCombiner:
    """Один NN-комбайнер: fit на TRAIN, predict_wide на любой панели."""

    def __init__(self, kind: str, *, lookback: int = LOOKBACK,
                 hidden: int = HIDDEN, max_epochs: int = MAX_EPOCHS,
                 batch: int = BATCH, threads: int = 8) -> None:
        self.kind = kind
        self.lookback = lookback
        self.hidden = hidden
        self.max_epochs = max_epochs
        self.batch = batch
        self.threads = threads
        self._model: nn.Module | None = None
        self._fids: list[str] | None = None

    def fit(self, wides: dict[str, pd.DataFrame], target_wide: pd.DataFrame,
            *, seed: int = 0, recency_halflife: int | None = None) -> "NNCombiner":
        torch.manual_seed(seed)
        torch.set_num_threads(self.threads)
        self._fids = list(wides)
        dates, secids, cube = _stock_blocks(wides)
        y = target_wide.reindex(index=dates, columns=secids).values.astype(np.float32)

        t_grid, s_grid = np.meshgrid(np.arange(len(dates)), np.arange(len(secids)),
                                     indexing="ij")
        valid = np.isfinite(y)
        # ранний стоп: последние INNER_FRAC баров обучения, с зазором SKIP_BARS
        n_inner = max(int(len(dates) * INNER_FRAC), 60)
        cut = len(dates) - n_inner
        is_tr = valid & (t_grid < cut - SKIP_BARS)
        is_iv = valid & (t_grid >= cut)

        t_tr, s_tr = t_grid[is_tr], s_grid[is_tr]
        t_iv, s_iv = t_grid[is_iv], s_grid[is_iv]
        if len(t_tr) < 500:
            raise ValueError(f"NNCombiner({self.kind}): мало обучающих точек: {len(t_tr)}")
        Xt = _sequences(cube, t_tr, s_tr, self.lookback)
        yt = torch.from_numpy(y[is_tr])
        Xv = _sequences(cube, t_iv, s_iv, self.lookback)
        yv = torch.from_numpy(y[is_iv])
        w_tr = None
        if recency_halflife and recency_halflife > 0:
            age = (cut - 1 - t_tr).astype(np.float32)
            w_tr = torch.from_numpy(np.power(0.5, age / float(recency_halflife)))

        model = _make_model(self.kind, cube.shape[2])
        opt = torch.optim.Adam(model.parameters(), lr=LR, weight_decay=WEIGHT_DECAY)
        best_loss, best_state, bad = float("inf"), None, 0
        n = len(Xt)
        for _epoch in range(self.max_epochs):
            model.train()
            perm = torch.randperm(n)
            for lo in range(0, n, self.batch):
                idx = perm[lo:lo + self.batch]
                opt.zero_grad()
                pred = model(Xt[idx])
                if w_tr is not None:
                    loss = (w_tr[idx] * (pred - yt[idx]) ** 2).mean()
                else:
                    loss = ((pred - yt[idx]) ** 2).mean()
                loss.backward()
                opt.step()
            model.eval()
            with torch.no_grad():
                vl = float(((model(Xv) - yv) ** 2).mean())
            if vl < best_loss - 1e-9:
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
        self._model = model
        return self

    def predict_wide(self, wides: dict[str, pd.DataFrame]) -> pd.DataFrame:
        """Скор dates x secids на панели, по которой посчитаны wides."""
        assert self._model is not None and self._fids is not None
        wides = {fid: wides[fid] for fid in self._fids}
        dates, secids, cube = _stock_blocks(wides)
        t_grid, s_grid = np.meshgrid(np.arange(len(dates)), np.arange(len(secids)),
                                     indexing="ij")
        t_idx, s_idx = t_grid.ravel(), s_grid.ravel()
        scores = np.empty(len(t_idx), dtype=np.float32)
        with torch.no_grad():
            for lo in range(0, len(t_idx), 8192):
                xb = _sequences(cube, t_idx[lo:lo + 8192], s_idx[lo:lo + 8192],
                                self.lookback)
                scores[lo:lo + 8192] = self._model(xb).numpy()
        out = pd.DataFrame(scores.reshape(len(dates), len(secids)),
                           index=dates, columns=secids)
        # вне вселенной (все факторы NaN на баре) скор не выдаётся
        mask = None
        for fid in self._fids:
            m = wides[fid].reindex(index=dates, columns=secids).isna()
            mask = m if mask is None else (mask & m)
        return out.mask(mask)
