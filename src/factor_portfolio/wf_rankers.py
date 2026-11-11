# Developed by Iana Kulichenko, Pavel Vokhmyanin and Denis Rakhmankin (evolve_alpha).
"""Walk-forward ranking engine: geometry, feature cube, tuning objectives, rankers.

The offline combiner race (``scripts/combiners_b2_k3n2.py``) fits one model on TRAIN
2014-2022 and trades that model for twelve years.  The arms of the exp30 study instead
re-fit inside a rolling train/tune/OOS contour, so every prediction is out-of-sample on
every window, including ``fit``.  The mechanics of that contour are collected here rather
than in the runner script because they carry the leakage discipline of the study:

* windows are index-based on the panel's bar axis, so ``train`` and ``tune`` are always
  strictly earlier than ``OOS``;
* the last ``skip`` bars of ``train`` and ``tune`` are trimmed, because the target of bar
  ``t`` is the residual return of bar ``t + skip`` and would otherwise reach across the
  boundary (``EVAL_PROTOCOL.boundary_skip_bars``);
* OOS blocks are validated to tile the axis without overlap, so the concatenated score
  matrix cannot contain a bar predicted twice;
* non-finite feature values are neutralized EXPLICITLY and counted, instead of being
  laundered by a ``fillna`` deep inside a normalizer.

Nothing here touches the portfolio: the engine emits a score matrix and the caller hands it
to ``factor_portfolio.beta_neutral`` / ``factor_portfolio.dual_rank`` unchanged.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from factor_portfolio.combiner import _xs_zscore

# Optuna sampler / model seeds are derived from one base seed so a run is reproducible from
# a single CLI argument.  The kinds are enumerated (not hashed from a string) because a hash
# of a str is salted per process and would silently break reproducibility across runs.
SEED_KINDS: dict[str, int] = {
    "single_tune": 0,
    "single_fit": 1,
    "long_tune": 2,
    "long_fit": 3,
    "short_tune": 4,
    "short_fit": 5,
    "lambdarank_tune": 6,
    "lambdarank_fit": 7,
}
_SEED_MOD = 2**31 - 1


class RankerTrainingError(RuntimeError):
    """A ranker could not be trained or produced non-finite scores.

    Raised instead of falling back to another algorithm: a study that quietly swaps
    CatBoost for an IC blend reports a number that answers a different question.
    """


def seed_for(base_seed: int, kind: str, window: int) -> int:
    """Deterministic per-(kind, window) seed derived from the run's base seed."""
    if kind not in SEED_KINDS:
        raise KeyError(f"unknown seed kind {kind!r}; known: {sorted(SEED_KINDS)}")
    return int((int(base_seed) * 1_000_003 + SEED_KINDS[kind] * 100_003 + int(window))
               % _SEED_MOD)


# ---------------------------------------------------------------------------
# Window geometry
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class WFGeometry:
    """Walk-forward contour in trading bars."""

    train_bars: int = 100
    tune_bars: int = 30
    oos_bars: int = 30
    step: int = 30
    skip: int = 2

    def __post_init__(self) -> None:
        for name in ("train_bars", "tune_bars", "oos_bars", "step"):
            if getattr(self, name) < 1:
                raise ValueError(f"{name} must be >= 1, got {getattr(self, name)}")
        if self.skip < 0:
            raise ValueError(f"skip must be >= 0, got {self.skip}")
        if self.skip >= self.train_bars or self.skip >= self.tune_bars:
            raise ValueError(
                f"skip={self.skip} leaves no rows in train={self.train_bars} / "
                f"tune={self.tune_bars} after trimming the target tail")
        if self.step < self.oos_bars:
            raise ValueError(
                f"step={self.step} < oos_bars={self.oos_bars}: OOS blocks would overlap "
                "and the concatenated score matrix would contain duplicated bars")

    @property
    def lookback(self) -> int:
        return self.train_bars + self.tune_bars

    def as_dict(self) -> dict:
        return {"train_bars": self.train_bars, "tune_bars": self.tune_bars,
                "oos_bars": self.oos_bars, "step": self.step, "skip": self.skip}


@dataclass(frozen=True)
class WFWindow:
    """One walk-forward block, as half-open index ranges on the bar axis.

    ``[train_lo, train_hi)`` train, ``[train_hi, tune_hi)`` tune, ``[tune_hi, oos_hi)`` OOS.
    The trimmed slices used for supervised fitting drop the last ``skip`` bars.
    """

    index: int
    train_lo: int
    train_hi: int
    tune_hi: int
    oos_hi: int
    skip: int

    def __post_init__(self) -> None:
        if not (self.train_lo < self.train_hi < self.tune_hi < self.oos_hi):
            raise ValueError(f"degenerate window {self}")

    @property
    def train_slice(self) -> tuple[int, int]:
        return self.train_lo, self.train_hi - self.skip

    @property
    def tune_slice(self) -> tuple[int, int]:
        return self.train_hi, self.tune_hi - self.skip

    @property
    def oos_slice(self) -> tuple[int, int]:
        return self.tune_hi, self.oos_hi

    def as_dict(self) -> dict:
        return {"window": self.index, "train_lo": self.train_lo,
                "train_hi": self.train_hi, "tune_hi": self.tune_hi,
                "oos_hi": self.oos_hi, "skip": self.skip}


def build_windows(n_dates: int, first_oos_index: int,
                  geom: WFGeometry) -> list[WFWindow]:
    """Tile the bar axis with walk-forward windows whose first OOS bar is at or before
    ``first_oos_index``.

    The first window is placed so that its OOS block opens exactly at ``first_oos_index``
    when the panel has enough warmup to the left; otherwise it opens as early as the panel
    allows and the head of the axis simply carries no prediction.
    """
    start = max(int(first_oos_index) - geom.lookback, 0)
    windows: list[WFWindow] = []
    i = start
    while i + geom.lookback < n_dates:
        windows.append(WFWindow(
            index=len(windows),
            train_lo=i,
            train_hi=i + geom.train_bars,
            tune_hi=i + geom.lookback,
            oos_hi=min(i + geom.lookback + geom.oos_bars, n_dates),
            skip=geom.skip,
        ))
        i += geom.step
    assert_disjoint_oos(windows)
    return windows


def assert_disjoint_oos(windows: list[WFWindow]) -> None:
    """Refuse a geometry whose OOS blocks overlap or run backwards."""
    prev_hi = -1
    for w in windows:
        lo, hi = w.oos_slice
        if lo < prev_hi:
            raise ValueError(
                f"window {w.index} OOS starts at {lo} but window {w.index - 1} ends at "
                f"{prev_hi}: overlapping OOS blocks duplicate bars")
        if w.train_hi > lo or w.tune_hi > lo:
            raise ValueError(f"window {w.index}: train/tune reach into OOS")
        prev_hi = hi


# ---------------------------------------------------------------------------
# Feature cube
# ---------------------------------------------------------------------------

@dataclass
class FeatureCube:
    """Cross-sectionally normalized factor cube plus the target and its validity mask.

    ``cube`` is (bars x names x factors) float32, already z-scored within each bar and
    scrubbed of non-finite values.  ``feat_any`` marks the cells where at least one factor
    was finite BEFORE normalization: those are the cells a score may be published on.
    """

    cube: np.ndarray
    feat_any: np.ndarray
    y: np.ndarray
    valid: np.ndarray
    dates: pd.DatetimeIndex
    secids: list[str]
    fids: list[str]
    diagnostics: dict = field(default_factory=dict)

    @property
    def shape(self) -> tuple[int, int, int]:
        return self.cube.shape


def build_feature_cube(wides: dict[str, pd.DataFrame], fwd: pd.DataFrame,
                       dates: pd.DatetimeIndex, secids: list[str]) -> FeatureCube:
    """Build the (bars x names x factors) z-score cube and count every non-finite value.

    Policy on non-finite feature values, applied in the open:

    1. ``+-inf`` in a RAW factor is turned into NaN before normalization.  Left alone it
       poisons the whole bar (the bar mean becomes inf/NaN), so one broken name silently
       zeroes a whole cross-section instead of only itself.
    2. NaN is normalized to 0.0, i.e. "this factor has no opinion on this name today",
       which is the neutral value of a centered z-score.
    3. Anything still non-finite after normalization is forced to 0.0 and counted.

    Every count lands in ``diagnostics`` and from there in the run manifest.
    """
    fids = list(wides)
    n_t, n_s, n_f = len(dates), len(secids), len(fids)
    cube = np.empty((n_t, n_s, n_f), dtype=np.float32)
    feat_any = np.zeros((n_t, n_s), dtype=bool)

    raw_nan = raw_posinf = raw_neginf = 0
    post_nan = post_posinf = post_neginf = 0
    per_factor: dict[str, dict] = {}

    for j, fid in enumerate(fids):
        raw = wides[fid].reindex(index=dates, columns=secids)
        values = raw.to_numpy(dtype=float)
        finite = np.isfinite(values)
        n_pos = int(np.sum(values == np.inf))
        n_neg = int(np.sum(values == -np.inf))
        n_nan = int(np.sum(np.isnan(values)))
        raw_nan += n_nan
        raw_posinf += n_pos
        raw_neginf += n_neg
        feat_any |= finite

        # step 1: inf -> NaN, explicitly, before the normalizer can spread it over the bar
        scrubbed = np.where(finite, values, np.nan)
        z = _xs_zscore(pd.DataFrame(scrubbed, index=dates, columns=secids)).to_numpy(
            dtype=float)
        z_pos = int(np.sum(z == np.inf))
        z_neg = int(np.sum(z == -np.inf))
        z_nan = int(np.sum(np.isnan(z)))
        post_nan += z_nan
        post_posinf += z_pos
        post_neginf += z_neg
        # step 3: nothing non-finite reaches a model
        cube[:, :, j] = np.nan_to_num(z, nan=0.0, posinf=0.0, neginf=0.0).astype(np.float32)

        if n_pos or n_neg or z_pos or z_neg or z_nan:
            per_factor[fid] = {"raw_posinf": n_pos, "raw_neginf": n_neg,
                               "post_nan": z_nan, "post_posinf": z_pos,
                               "post_neginf": z_neg}

    if not np.isfinite(cube).all():  # pragma: no cover - guarded by nan_to_num above
        raise RankerTrainingError("feature cube still holds non-finite values after scrub")

    y = fwd.reindex(index=dates, columns=secids).to_numpy(dtype=float)
    y_inf = int(np.sum(np.isinf(y)))
    valid = np.isfinite(y)

    diagnostics = {
        "n_bars": n_t, "n_names": n_s, "n_factors": n_f,
        "raw_nan": raw_nan, "raw_posinf": raw_posinf, "raw_neginf": raw_neginf,
        "post_norm_nan": post_nan, "post_norm_posinf": post_posinf,
        "post_norm_neginf": post_neginf,
        "nonfinite_forced_to_zero": post_nan + post_posinf + post_neginf,
        "target_inf": y_inf,
        "target_valid_rows": int(valid.sum()),
        "feature_cells_covered": int(feat_any.sum()),
        "factors_with_nonfinite": per_factor,
    }
    return FeatureCube(cube=cube, feat_any=feat_any, y=y, valid=valid,
                       dates=dates, secids=list(secids), fids=fids,
                       diagnostics=diagnostics)


def flatten_valid(cube: np.ndarray, y: np.ndarray, valid: np.ndarray,
                  lo: int, hi: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Rows with a defined target inside ``[lo, hi)``: (X, y, day index relative to lo)."""
    if hi <= lo:
        return (np.empty((0, cube.shape[2]), dtype=np.float32),
                np.empty(0, dtype=float), np.empty(0, dtype=int))
    mask = valid[lo:hi]
    t_idx, s_idx = np.nonzero(mask)
    block = cube[lo:hi]
    return block[t_idx, s_idx], y[lo:hi][mask], t_idx


def flatten_all(cube: np.ndarray, lo: int, hi: int) -> tuple[np.ndarray, np.ndarray]:
    """Every (bar, name) cell inside ``[lo, hi)``: (X, boolean cell mask of that block)."""
    n_bars = max(hi - lo, 0)
    mask = np.ones((n_bars, cube.shape[1]), dtype=bool)
    t_idx, s_idx = np.nonzero(mask)
    return cube[lo:hi][t_idx, s_idx], mask


def flatten_valid_rows(cube: np.ndarray, y: np.ndarray, valid: np.ndarray,
                       rows: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """То же, что flatten_valid, но по произвольному НАБОРУ баров, а не по отрезку.

    Нужно там, где ось обучения разорвана: вырез окон (задача В-1) убирает бары из
    середины train, и отрезок [lo, hi) перестаёт описывать «что видела модель».
    ``rows`` обязан идти по возрастанию — на этом держится группировка по дням, которую
    требуют CatBoost и LightGBM (см. contiguous_group_ids).
    """
    rows = np.asarray(rows, dtype=np.int64)
    if rows.size == 0:
        return (np.empty((0, cube.shape[2]), dtype=np.float32),
                np.empty(0, dtype=float), np.empty(0, dtype=int))
    if np.any(np.diff(rows) <= 0):
        raise RankerTrainingError("rows must be strictly increasing bar positions")
    mask = valid[rows]
    t_pos, s_idx = np.nonzero(mask)
    return cube[rows][t_pos, s_idx], y[rows][mask], t_pos


def flatten_all_rows(cube: np.ndarray, rows: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Все клетки (бар, имя) по набору баров: (X, булева маска блока)."""
    rows = np.asarray(rows, dtype=np.int64)
    mask = np.ones((rows.size, cube.shape[1]), dtype=bool)
    t_pos, s_idx = np.nonzero(mask)
    return cube[rows][t_pos, s_idx], mask


def contiguous_group_ids(t_idx: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Validate that rows are grouped by day and return (group_id, group sizes).

    CatBoost and LightGBM both require every row of a group to sit together.  Both accept a
    silently wrong answer when they do not, so the check is explicit here rather than a
    comment about how ``np.nonzero`` happens to order its output.
    """
    t_idx = np.asarray(t_idx)
    if t_idx.size == 0:
        return np.empty(0, dtype=np.int64), np.empty(0, dtype=np.int64)
    if np.any(np.diff(t_idx) < 0):
        raise RankerTrainingError("group index is not sorted: groups are not contiguous")
    boundaries = np.flatnonzero(np.diff(t_idx)) + 1
    group_id = np.zeros(t_idx.size, dtype=np.int64)
    group_id[boundaries] = 1
    np.cumsum(group_id, out=group_id)
    sizes = np.bincount(group_id).astype(np.int64)
    return group_id, sizes


# ---------------------------------------------------------------------------
# Tuning objectives (top-k tails, never a portfolio metric)
# ---------------------------------------------------------------------------

def _daily_tails(pred: np.ndarray, y: np.ndarray, t_idx: np.ndarray, top_k: int,
                 *, need_both: bool) -> tuple[list[float], list[float]]:
    """Per-day means of the target inside the predicted top-k and bottom-k tails."""
    pred = np.asarray(pred, dtype=float)
    y = np.asarray(y, dtype=float)
    t_idx = np.asarray(t_idx)
    tops: list[float] = []
    bottoms: list[float] = []
    if pred.size == 0:
        return tops, bottoms
    need = 2 * top_k if need_both else top_k
    for day in np.unique(t_idx):
        sel = t_idx == day
        p = pred[sel]
        yy = y[sel]
        if p.size < need:
            continue
        order = np.argsort(-p, kind="stable")
        tops.append(float(np.mean(yy[order[:top_k]])))
        bottoms.append(float(np.mean(yy[order[-top_k:]])))
    return tops, bottoms


def top_tail_utility(pred: np.ndarray, y: np.ndarray, t_idx: np.ndarray,
                     top_k: int) -> float:
    """Mean across days of ``mean(y among the predicted top-k)``.

    The single-head objective for a sleeve: the long head is scored on ``+y``, the short
    head on ``-y``, so both read "how good is what this head would actually buy".
    """
    tops, _ = _daily_tails(pred, y, t_idx, top_k, need_both=False)
    return float(np.mean(tops)) if tops else float("nan")


def top_bottom_spread(pred: np.ndarray, y: np.ndarray, t_idx: np.ndarray,
                      top_k: int) -> float:
    """Mean across days of ``mean(y in top-k) - mean(y in bottom-k)``.

    The objective for a single-score arm, matching the book it feeds: B2 with k names per
    leg trades exactly this spread, so tuning on top-10 (as the notebooks did) optimizes a
    portfolio nobody runs here.
    """
    tops, bottoms = _daily_tails(pred, y, t_idx, top_k, need_both=True)
    if not tops:
        return float("nan")
    return float(np.mean(np.asarray(tops) - np.asarray(bottoms)))


# ---------------------------------------------------------------------------
# Non-learned arms
# ---------------------------------------------------------------------------

def daily_rank_ic_matrix(X: np.ndarray, y: np.ndarray,
                         t_idx: np.ndarray) -> np.ndarray:
    """Daily Spearman IC of every factor at once: (days kept) x (factors).

    One shared implementation for both non-learned arms, and the reason it is written by
    hand instead of via ``pandas.Series.corr``: about 2.6% of (bar, factor) pairs have no
    cross-sectional dispersion at all — the factor is still warming up, or is defined for
    too few names — and their rank vector is constant.  Pearson correlation of a constant
    vector is 0/0.  ``np.corrcoef`` divides anyway and emits a RuntimeWarning per bar, which
    at 347 factors buries the progress log; here the degenerate bars are skipped by an
    explicit ``where=`` guard and simply come out NaN, which is what they mean.

    Bars with 4 or fewer live names are dropped entirely: a rank correlation on four points
    is noise, and the callers' nan-aware aggregation ignores them either way.
    """
    from scipy.stats import rankdata

    n_f = X.shape[1]
    daily = []
    for day in np.unique(t_idx):
        mask = t_idx == day
        if int(mask.sum()) <= 4:
            continue
        xr = rankdata(X[mask], axis=0)
        yr = rankdata(y[mask])
        xr = xr - xr.mean(axis=0)
        yr = yr - yr.mean()
        denom = np.sqrt((xr * xr).sum(axis=0) * float(yr @ yr))
        corr = np.divide(xr.T @ yr, denom, out=np.full(n_f, np.nan), where=denom > 1e-12)
        daily.append(corr)
    return np.asarray(daily) if daily else np.empty((0, n_f), dtype=float)


def factor_ic_signs(X: np.ndarray, y: np.ndarray, t_idx: np.ndarray) -> np.ndarray:
    """Sign of each factor's mean daily RankIC on the supplied rows (+1 when unknown)."""
    n_f = X.shape[1]
    values = daily_rank_ic_matrix(X, y, t_idx)
    if len(values):
        counts = np.isfinite(values).sum(axis=0)
        mean_ic = np.divide(np.nansum(values, axis=0), counts,
                            out=np.zeros(n_f), where=counts > 0)
    else:
        mean_ic = np.zeros(n_f)
    return np.where(np.isfinite(mean_ic) & (mean_ic >= 0), 1.0, -1.0)


def equal_rank_scores(X_train: np.ndarray, y_train: np.ndarray, t_train: np.ndarray,
                      X_predict: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Rolling EqualRank: unit |weight| per factor, sign from train-window RankIC."""
    signs = factor_ic_signs(X_train, y_train, t_train)
    scores = X_predict @ signs / max(X_train.shape[1], 1)
    return scores, signs


def ic_blend_weights(X: np.ndarray, y: np.ndarray, t_idx: np.ndarray) -> np.ndarray:
    """ICIR weights (mean daily IC over its own dispersion), normalized to sum |w| = 1.

    A factor whose IC never varies (or is defined on at most one bar) gets weight 0 rather
    than an infinite ICIR: the ratio is meaningless there, and the sentinel convention of
    this repo is to return the neutral value, not a huge one.
    """
    n_f = X.shape[1]
    weights = np.zeros(n_f, dtype=float)
    values = daily_rank_ic_matrix(X, y, t_idx)
    if not len(values):
        return weights

    finite = np.isfinite(values)
    counts = finite.sum(axis=0)
    usable = counts > 0
    mu = np.divide(np.nansum(values, axis=0), counts, out=np.zeros(n_f), where=usable)
    # дисперсия по определённым дням: ddof=1, поэтому нужно минимум два дня
    centered = np.where(finite, values - mu, 0.0)
    var = np.divide((centered ** 2).sum(axis=0), np.maximum(counts - 1, 1),
                    out=np.zeros(n_f), where=counts > 1)
    sd = np.sqrt(var)
    np.divide(mu, sd, out=weights, where=usable & (sd > 1e-12))
    total = float(np.abs(weights).sum())
    return weights / total if total > 1e-12 else weights


def ic_blend_scores(X_train: np.ndarray, y_train: np.ndarray, t_train: np.ndarray,
                    X_predict: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Rolling IC/ICIR blend; weights come from the train window and nothing else."""
    weights = ic_blend_weights(X_train, y_train, t_train)
    return X_predict @ weights, weights


MARKOWITZ_KINDS = ("inv_vol", "mv_diag", "min_var", "mv_full")


def markowitz_weights(X: np.ndarray, y: np.ndarray, t_idx: np.ndarray,
                      kind: str) -> np.ndarray:
    """Mean-variance weights over the factors' daily RankIC series, sum |w| = 1.

    The daily RankIC of a factor stands in for its return, the same convention ic_blend
    uses; ic_blend itself is the mu/sd member of this family. Kinds:

    * ``inv_vol`` — sign(mu) / sd. Risk only, past IC enters through the sign alone, so a
      factor in a drawdown keeps its weight (the baseline asked for on the 22.09 sync).
    * ``mv_diag`` — mu / sd^2, Markowitz with a diagonal covariance.
    * ``min_var`` — Sigma^-1 applied to the sign vector: minimum variance of the
      sign-aligned IC series, correlations included.
    * ``mv_full`` — Sigma^-1 mu, the unconstrained tangency portfolio.

    Sigma is the Ledoit-Wolf shrunk covariance of the IC series. A missing (bar, factor)
    IC is set to the factor's mean before the covariance, so it adds no co-movement.
    Factors with no dispersion get weight 0. No sign or long-only constraint is imposed
    on ``min_var``/``mv_full``: a negative weight on a sign-aligned factor is a hedge.
    """
    if kind not in MARKOWITZ_KINDS:
        raise ValueError(f"unknown Markowitz kind {kind!r}; expected one of {MARKOWITZ_KINDS}")
    n_f = X.shape[1]
    weights = np.zeros(n_f, dtype=float)
    values = daily_rank_ic_matrix(X, y, t_idx)
    if len(values) < 2:
        return weights

    finite = np.isfinite(values)
    counts = finite.sum(axis=0)
    mu = np.divide(np.nansum(values, axis=0), counts, out=np.zeros(n_f), where=counts > 0)
    centered = np.where(finite, values - mu, 0.0)
    var = np.divide((centered ** 2).sum(axis=0), np.maximum(counts - 1, 1),
                    out=np.zeros(n_f), where=counts > 1)
    sd = np.sqrt(var)
    live = (counts > 1) & (sd > 1e-12)
    sign = np.where(mu >= 0, 1.0, -1.0)

    if kind == "inv_vol":
        np.divide(sign, sd, out=weights, where=live)
    elif kind == "mv_diag":
        np.divide(mu, var, out=weights, where=live)
    else:
        from sklearn.covariance import ledoit_wolf

        idx = np.flatnonzero(live)
        if idx.size:
            cov, _ = ledoit_wolf(centered[:, idx], assume_centered=True)
            rhs = sign[idx] if kind == "min_var" else mu[idx]
            weights[idx] = np.linalg.solve(cov, rhs)

    total = float(np.abs(weights).sum())
    return weights / total if total > 1e-12 else weights


def markowitz_scores(kind: str):
    """Scorer with the equal_rank/ic_blend signature for one Markowitz kind."""
    def scorer(X_train: np.ndarray, y_train: np.ndarray, t_train: np.ndarray,
               X_predict: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        weights = markowitz_weights(X_train, y_train, t_train, kind)
        return X_predict @ weights, weights
    return scorer


# ---------------------------------------------------------------------------
# М-2: risk-based and Black-Litterman arms over sign-aligned IC series
# ---------------------------------------------------------------------------

def shrink_constant_correlation(Z: np.ndarray) -> tuple[np.ndarray, float]:
    """Ledoit-Wolf (2004, JPM 30(4)) shrinkage towards the constant-correlation matrix.

    ``Z`` is T x N and already centered. Returns (shrunk covariance, intensity). The
    sample covariance divides by T, as in the paper; the intensity is clipped to [0, 1].
    """
    t_obs, n = Z.shape
    S = Z.T @ Z / t_obs
    var = np.diag(S).copy()
    sd = np.sqrt(var)
    corr = S / np.outer(sd, sd)
    rbar = (corr.sum() - n) / (n * (n - 1)) if n > 1 else 0.0
    F = rbar * np.outer(sd, sd)
    np.fill_diagonal(F, var)

    Z2 = Z ** 2
    pi_mat = Z2.T @ Z2 / t_obs - S ** 2
    pi_hat = float(pi_mat.sum())
    theta = (Z ** 3).T @ Z / t_obs - var[:, None] * S      # theta[i, j] = theta_ii,ij
    ratio = np.sqrt(np.outer(1.0 / var, var))               # sqrt(s_jj / s_ii)
    off = ratio * theta + ratio.T * theta.T
    np.fill_diagonal(off, 0.0)
    rho_hat = float(np.trace(pi_mat)) + rbar / 2.0 * float(off.sum())
    gamma_hat = float(((F - S) ** 2).sum())
    if gamma_hat <= 0:
        return S, 0.0
    delta = float(np.clip((pi_hat - rho_hat) / gamma_hat / t_obs, 0.0, 1.0))
    return delta * F + (1.0 - delta) * S, delta


def _aligned_ic_moments(X: np.ndarray, y: np.ndarray, t_idx: np.ndarray):
    """Sign-aligned IC statistics of the live factors on one train window.

    Returns (idx, sign, mu_tilde, cov_tilde) where ``idx`` are the live factor columns,
    ``sign`` is the full-length IC sign vector, ``mu_tilde = sign * mu`` (>= 0) and
    ``cov_tilde`` is the constant-correlation-shrunk covariance of the sign-aligned IC
    series. A missing (bar, factor) IC is set to the factor mean, and every variance is
    over the same T bars, so the diagonal is consistent with the off-diagonal.
    """
    n_f = X.shape[1]
    values = daily_rank_ic_matrix(X, y, t_idx)
    sign = np.ones(n_f)
    if len(values) < 3:
        return np.array([], dtype=int), sign, np.array([]), np.empty((0, 0))
    finite = np.isfinite(values)
    counts = finite.sum(axis=0)
    mu = np.divide(np.nansum(values, axis=0), counts, out=np.zeros(n_f), where=counts > 0)
    sign = np.where(mu >= 0, 1.0, -1.0)
    centered = np.where(finite, values - mu, 0.0)
    sd = np.sqrt((centered ** 2).mean(axis=0))
    idx = np.flatnonzero((counts > 1) & (sd > 1e-12))
    if idx.size == 0:
        return idx, sign, np.array([]), np.empty((0, 0))
    Z = centered[:, idx] * sign[idx]
    if idx.size == 1:
        cov = np.array([[float((Z ** 2).mean())]])
    else:
        cov, _ = shrink_constant_correlation(Z)
    return idx, sign, sign[idx] * mu[idx], cov


def _erc(cov: np.ndarray) -> np.ndarray:
    """Equal risk contribution, Spinu (2013): argmin 0.5 x'Cx - (1/N) sum ln x, x > 0."""
    from scipy.optimize import minimize

    n = cov.shape[0]
    if n == 1:
        return np.ones(1)
    C = cov / float(np.mean(np.diag(cov)))
    x0 = 1.0 / np.sqrt(np.diag(C))
    x0 /= np.sqrt(x0 @ C @ x0)

    def fun(x):
        cx = C @ x
        return 0.5 * float(x @ cx) - float(np.log(x).sum()) / n, cx - 1.0 / (n * x)

    res = minimize(fun, x0, jac=True, method="L-BFGS-B",
                   bounds=[(1e-10, None)] * n, options={"maxiter": 2000, "gtol": 1e-10})
    return res.x / res.x.sum()


def _hrp(cov: np.ndarray) -> np.ndarray:
    """Hierarchical risk parity, Lopez de Prado (2016, JPM 42(4)), single linkage."""
    from scipy.cluster.hierarchy import leaves_list, linkage
    from scipy.spatial.distance import squareform

    n = cov.shape[0]
    if n == 1:
        return np.ones(1)
    sd = np.sqrt(np.diag(cov))
    corr = np.clip(cov / np.outer(sd, sd), -1.0, 1.0)
    dist = np.sqrt(np.clip((1.0 - corr) / 2.0, 0.0, None))
    np.fill_diagonal(dist, 0.0)
    order = list(leaves_list(linkage(squareform(dist, checks=False), method="single")))

    def cluster_var(items):
        sub = cov[np.ix_(items, items)]
        ivp = 1.0 / np.diag(sub)
        ivp /= ivp.sum()
        return float(ivp @ sub @ ivp)

    w = np.ones(n)
    stack = [order]
    while stack:
        items = stack.pop()
        if len(items) < 2:
            continue
        half = len(items) // 2
        left, right = items[:half], items[half:]
        v_l, v_r = cluster_var(left), cluster_var(right)
        alpha = 1.0 - v_l / (v_l + v_r)
        w[left] *= alpha
        w[right] *= 1.0 - alpha
        stack += [left, right]
    return w / w.sum()


def _black_litterman(mu_t: np.ndarray, cov: np.ndarray, kappa: float,
                     diagonal: bool) -> np.ndarray:
    """Black-Litterman with an equal-weight prior over sign-aligned alphas.

    Prior portfolio w_eq = 1/N, implied returns pi = delta * C w_eq with delta fitted by
    least squares to mu_tilde. Views P = I, Q = mu_tilde, Omega = D / T; prior uncertainty
    tau = 1/T0, so kappa = T0 / T. Closed form (He-Litterman 1999):
    w = delta * w_eq + (C + kappa * D)^-1 (mu_tilde - pi). ``diagonal`` replaces C in the
    tilt by D, so correlations act only through pi and produce no hedges.
    """
    n = cov.shape[0]
    w_eq = np.full(n, 1.0 / n)
    cw = cov @ w_eq
    delta = float(cw @ mu_t) / float(cw @ cw) if float(cw @ cw) > 0 else 0.0
    pi = delta * cw
    d = np.diag(cov)
    if diagonal:
        tilt = (mu_t - pi) / ((1.0 + kappa) * d)
    else:
        tilt = np.linalg.solve(cov + kappa * np.diag(d), mu_t - pi)
    return delta * w_eq + tilt


M2_KINDS = ("erc", "hrp", "bl_k5", "bl_diag_k5")


def m2_weights(X: np.ndarray, y: np.ndarray, t_idx: np.ndarray, kind: str,
               kappa: float = 5.0) -> np.ndarray:
    """Weights of one М-2 arm on the raw factor columns, sum |w| = 1.

    All arms work in the sign-aligned space (every alpha oriented by its train IC sign)
    and map back as w_raw = sign * w. ERC and HRP use risk only, BL uses risk and mean IC.
    """
    if kind not in M2_KINDS:
        raise ValueError(f"unknown М-2 kind {kind!r}; expected one of {M2_KINDS}")
    n_f = X.shape[1]
    weights = np.zeros(n_f, dtype=float)
    idx, sign, mu_t, cov = _aligned_ic_moments(X, y, t_idx)
    if idx.size == 0:
        return weights
    if kind == "erc":
        w = _erc(cov)
    elif kind == "hrp":
        w = _hrp(cov)
    else:
        w = _black_litterman(mu_t, cov, kappa, diagonal=(kind == "bl_diag_k5"))
    weights[idx] = sign[idx] * w
    total = float(np.abs(weights).sum())
    return weights / total if total > 1e-12 else weights


def m2_scores(kind: str):
    """Scorer with the equal_rank/ic_blend signature for one М-2 kind."""
    def scorer(X_train: np.ndarray, y_train: np.ndarray, t_train: np.ndarray,
               X_predict: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        weights = m2_weights(X_train, y_train, t_train, kind)
        return X_predict @ weights, weights
    return scorer


# ---------------------------------------------------------------------------
# Learned rankers
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class RankerFit:
    """One trained ranker: its OOS scores, the iteration early stopping chose, its params."""

    scores: np.ndarray
    best_iteration: int
    params: dict


def within_day_relevance(values: np.ndarray, t_idx: np.ndarray,
                         side: float = 1.0) -> np.ndarray:
    """Continuous within-day percentile rank of ``side * values``.

    ``side = +1`` gives the long head's relevance (best future residual return ranks first),
    ``side = -1`` the short head's.  The rank is left CONTINUOUS: CatBoost accepts float
    relevance, and binning to grades throws away the fine ordering that carries the signal
    at RankIC ~0.03.
    """
    pct = pd.Series(np.asarray(values, dtype=float) * float(side)).groupby(
        np.asarray(t_idx)).rank(pct=True, method="average").to_numpy(dtype=float)
    return np.nan_to_num(pct, nan=0.5)


def catboost_yetirank_space(trial) -> dict:
    """Hyper-parameter space shared by the single arm and BOTH dual heads."""
    return {
        "depth": trial.suggest_int("depth", 3, 6),
        "learning_rate": trial.suggest_float("learning_rate", 0.01, 0.3, log=True),
        "l2_leaf_reg": trial.suggest_float("l2_leaf_reg", 1e-2, 1e2, log=True),
        "random_strength": trial.suggest_float("random_strength", 1e-3, 10.0, log=True),
    }


def lambdarank_space(trial) -> dict:
    """LightGBM LambdaRank space, the loss/framework control for the CatBoost arm."""
    return {
        "num_leaves": trial.suggest_int("num_leaves", 3, 31),
        "learning_rate": trial.suggest_float("learning_rate", 0.01, 0.3, log=True),
        "min_child_samples": trial.suggest_int("min_child_samples", 5, 50),
        "reg_lambda": trial.suggest_float("reg_lambda", 1e-2, 1e2, log=True),
    }


def fit_predict_catboost_yetirank(
    params: dict,
    train: tuple[np.ndarray, np.ndarray, np.ndarray],
    tune: tuple[np.ndarray, np.ndarray, np.ndarray],
    predict_X: np.ndarray,
    *,
    seed: int,
    top_k: int,
    threads: int = 1,
    side: float = 1.0,
    iterations: int = 300,
    early_stopping_rounds: int = 30,
) -> RankerFit:
    """CatBoostRanker / YetiRank on one window; early stopping lives on the tune block."""
    from catboost import CatBoostRanker, Pool  # type: ignore[import-untyped]

    X_tr, y_tr, t_tr = train
    X_va, y_va, t_va = tune
    if len(X_tr) == 0 or len(X_va) == 0:
        raise RankerTrainingError(
            f"empty block for CatBoost YetiRank: train rows={len(X_tr)}, "
            f"tune rows={len(X_va)}")

    group_tr, _ = contiguous_group_ids(t_tr)
    group_va, _ = contiguous_group_ids(t_va)
    labels_tr = within_day_relevance(y_tr, t_tr, side)
    labels_va = within_day_relevance(y_va, t_va, side)

    model = CatBoostRanker(
        loss_function="YetiRank",
        eval_metric=f"NDCG:top={top_k}",
        iterations=int(iterations),
        depth=int(params["depth"]),
        learning_rate=float(params["learning_rate"]),
        l2_leaf_reg=float(params["l2_leaf_reg"]),
        random_strength=float(params["random_strength"]),
        random_seed=int(seed),
        thread_count=int(threads),
        verbose=False,
        allow_writing_files=False,
    )
    try:
        model.fit(Pool(X_tr, label=labels_tr, group_id=group_tr),
                  eval_set=Pool(X_va, label=labels_va, group_id=group_va),
                  early_stopping_rounds=int(early_stopping_rounds),
                  use_best_model=True, verbose=False)
        scores = np.asarray(model.predict(predict_X), dtype=float)
    except RankerTrainingError:
        raise
    except Exception as exc:  # noqa: BLE001 - re-raised as an explicit, diagnosed failure
        raise RankerTrainingError(
            f"CatBoost YetiRank failed (side={side:+.0f}, seed={seed}, "
            f"train rows={len(X_tr)}/{len(np.unique(t_tr))} groups, "
            f"tune rows={len(X_va)}/{len(np.unique(t_va))} groups, "
            f"features={X_tr.shape[1]}, params={params}): "
            f"{type(exc).__name__}: {exc}") from exc
    if not np.isfinite(scores).all():
        raise RankerTrainingError(
            f"CatBoost YetiRank produced {int((~np.isfinite(scores)).sum())} non-finite "
            f"scores (side={side:+.0f}, seed={seed}, params={params})")
    best = int(model.get_best_iteration() or 0)
    return RankerFit(scores=scores, best_iteration=best + 1 if best >= 0 else iterations,
                     params=dict(params))


def fit_predict_lambdarank(
    params: dict,
    train: tuple[np.ndarray, np.ndarray, np.ndarray],
    tune: tuple[np.ndarray, np.ndarray, np.ndarray],
    predict_X: np.ndarray,
    *,
    seed: int,
    top_k: int,
    threads: int = 1,
    n_estimators: int = 300,
    early_stopping_rounds: int = 30,
) -> RankerFit:
    """LightGBM LambdaRank on one window, same contour and early stopping as the CatBoost arm.

    Relevance is binned to five grades on purpose: LightGBM's default ``label_gain`` table
    stops at 31, so raw ranks on a ~50 name universe make ``LGBMRanker.fit`` raise.  That
    coarsening IS part of what the loss/framework control measures.
    """
    import lightgbm as lgb  # type: ignore[import-untyped]

    X_tr, y_tr, t_tr = train
    X_va, y_va, t_va = tune
    if len(X_tr) == 0 or len(X_va) == 0:
        raise RankerTrainingError(
            f"empty block for LambdaRank: train rows={len(X_tr)}, tune rows={len(X_va)}")

    _, sizes_tr = contiguous_group_ids(t_tr)
    _, sizes_va = contiguous_group_ids(t_va)
    labels_tr = np.clip((within_day_relevance(y_tr, t_tr) * 5.0).astype(int), 0, 4)
    labels_va = np.clip((within_day_relevance(y_va, t_va) * 5.0).astype(int), 0, 4)

    model = lgb.LGBMRanker(
        objective="lambdarank",
        n_estimators=int(n_estimators),
        num_leaves=int(params["num_leaves"]),
        learning_rate=float(params["learning_rate"]),
        min_child_samples=int(params["min_child_samples"]),
        reg_lambda=float(params["reg_lambda"]),
        random_state=int(seed),
        bagging_seed=int(seed),
        feature_fraction_seed=int(seed),
        data_random_seed=int(seed),
        deterministic=True,
        force_row_wise=True,
        num_threads=int(threads),
        n_jobs=int(threads),
        verbose=-1,
    )
    try:
        model.fit(X_tr, labels_tr, group=sizes_tr,
                  eval_set=[(X_va, labels_va)], eval_group=[sizes_va],
                  eval_at=[int(top_k)],
                  callbacks=[lgb.early_stopping(int(early_stopping_rounds), verbose=False)])
        scores = np.asarray(model.predict(predict_X), dtype=float)
    except RankerTrainingError:
        raise
    except Exception as exc:  # noqa: BLE001 - re-raised as an explicit, diagnosed failure
        raise RankerTrainingError(
            f"LightGBM LambdaRank failed (seed={seed}, train rows={len(X_tr)}/"
            f"{len(sizes_tr)} groups, tune rows={len(X_va)}/{len(sizes_va)} groups, "
            f"features={X_tr.shape[1]}, params={params}): "
            f"{type(exc).__name__}: {exc}") from exc
    if not np.isfinite(scores).all():
        raise RankerTrainingError(
            f"LightGBM LambdaRank produced {int((~np.isfinite(scores)).sum())} non-finite "
            f"scores (seed={seed}, params={params})")
    return RankerFit(scores=scores,
                     best_iteration=int(model.best_iteration_ or n_estimators),
                     params=dict(params))


def rank_blend(primary: pd.DataFrame, anchor: pd.DataFrame,
               alpha: float = 0.5) -> pd.DataFrame:
    """Within-bar percentile-rank blend of two score matrices."""
    return (alpha * primary.rank(axis=1, pct=True)
            + (1.0 - alpha) * anchor.rank(axis=1, pct=True))


# ---------------------------------------------------------------------------
# Per-window checkpointing (a killed run resumes; it never silently restarts)
# ---------------------------------------------------------------------------

def save_wf_checkpoint(path, heads: list[np.ndarray], n_done: int,
                       geom: WFGeometry) -> None:
    """Write the partial OOS matrices atomically, stamped with their geometry."""
    path = Path(path)
    payload: dict[str, np.ndarray] = {f"head{i}": h for i, h in enumerate(heads)}
    payload["n_done"] = np.asarray(int(n_done))
    payload["geometry"] = np.asarray(json.dumps(geom.as_dict(), sort_keys=True))
    # np.savez appends .npz when the name lacks it, so the temp name must already end in it
    tmp = path.with_suffix(".tmp.npz")
    np.savez(tmp, **payload)
    os.replace(tmp, path)


def load_wf_checkpoint(path, n_heads: int,
                       geom: WFGeometry) -> tuple[list[np.ndarray] | None, int, str]:
    """Read a checkpoint. Returns (heads, windows done, reason) — heads is None on refusal.

    A checkpoint written under a different contour is REFUSED rather than reused: its OOS
    blocks sit on different bars, so mixing it into the current run would splice two
    protocols into one score matrix.
    """
    path = Path(path)
    if not path.is_file():
        return None, 0, "no_checkpoint"
    try:
        data = np.load(path, allow_pickle=False)
        if str(data["geometry"]) != json.dumps(geom.as_dict(), sort_keys=True):
            return None, 0, "geometry_mismatch"
        heads = [data[f"head{i}"] for i in range(n_heads)]
        done = int(data["n_done"])
    except Exception as exc:  # noqa: BLE001 - a corrupt checkpoint must not kill the run
        return None, 0, f"unreadable:{type(exc).__name__}:{exc}"
    return heads, done, "resumed"


def prune_journal(path, n_done: int) -> int:
    """Drop journal records of windows past the checkpoint; returns how many survive.

    Windows finished after the last checkpoint are recomputed on resume, so their records
    must go or the arm's ``hp_journal`` would carry a window twice.
    """
    path = Path(path)
    if not path.is_file():
        return 0
    kept = [ln for ln in path.read_text().splitlines()
            if ln.strip() and json.loads(ln).get("window", 0) < n_done]
    path.write_text("".join(f"{ln}\n" for ln in kept))
    return len(kept)
