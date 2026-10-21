"""Library walk-forward engine — Paris-strict, prefix-only apply, no freeze.

The strategy supplies three callbacks (`tune_fn`, `apply_fn`,
`propose_use_fn`). The engine controls the cadence, the slice contents,
and the apply-window iteration. Strategy code can never see any row past
the bar whose signal it is asked to emit.

There is no parameter-freeze mode. The engine always re-tunes every
`apply_window` rows through the entire visible dataframe (Paris-style
rolling walk-forward) — this is the only contour the project supports.

Slice contracts handed to the callbacks:

  tune_fn  (train_slice, ruonia_train)
      train_slice  = df.iloc[start : start + train_window]
                     with realized-return columns dropped.

  apply_fn (prefix_slice, ruonia_prefix, params)
      prefix_slice = df.iloc[max(0, t_pos + 1 - train_window) : t_pos + 1]
                     with realized-return columns dropped.
      The engine iterates `t` over the apply window and calls apply_fn
      once per `t`. The strategy may return a full signal series; only
      `signal[t] = series.iloc[-1]` is consumed. The strategy CANNOT
      observe any row past `t` — the input slice does not contain those
      rows. Look-ahead bias is architecturally impossible. The params
      mapping also includes `_previous_signal`, the actual signal emitted
      for the previous bar, so state-machine strategies can preserve open
      position state without reading future rows.

      Engine injects `params['_previous_signal']: int ∈ {-1, 0, +1}` —
      последний committed signal предыдущего apply window. Stateful
      стратегии (которые внутри `apply_fn` итерируют prefix и хранят
      позицию) могут использовать его как стартовую позицию у границы
      окна и не делать spurious flip при rolling re-tune. Стратегии,
      которые игнорируют этот ключ, получают прежнее поведение (back-compat).

  propose_use_fn (params, validate_slice, ruonia_validate, signal_validate)
      validate_slice  = df.iloc[v_lo : tr_hi] with `ret_pair` re-attached
                        (past only, never the forthcoming apply window).
      signal_validate = the pre-computed signal that apply_fn emitted on
                        each validation date via prefix-only iteration.

Strategy code cannot bypass this layer: tune slices are stripped of
realized-return columns, apply is iterated date by date with prefix-only
slices, propose_use never sees the future.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Callable, Mapping

import numpy as np
import optuna
import pandas as pd

from foundation.scoring import (
    DEFAULT_COMMISSION_BPS,
    calmar_from_path,
    cost_aware_lagged_factors,
    cost_aware_lagged_path,
    cost_aware_lagged_ratio_factors,
    cost_aware_lagged_ratio_path,
    cost_aware_lagged_returns,
    lagged_signal,
    normalized_signal,
    sharpe_from_returns,
)

_REALIZED = ("ret_pair", "pair_return", "ret1", "ret2",
             "return", "return_1", "return_2")

TuneFn = Callable[[pd.DataFrame, pd.DataFrame], Mapping[str, Any]]
ApplyFn = Callable[[pd.DataFrame, pd.DataFrame, Mapping[str, Any]], pd.Series]
ProposeUseFn = Callable[
    [Mapping[str, Any], pd.DataFrame, pd.DataFrame, pd.Series], bool
]

PARIS_INITIAL_WINDOW = 100
PARIS_STEP = 30
PARIS_PERFORMANCE_WINDOW = 50


# ---------------------------------------------------------------------------
# Optuna proxy
# ---------------------------------------------------------------------------

class _StudyGuard:
    """Wraps an Optuna study to cap optimize() at 30 trials per window.

    Memory optimization: после `optimize()` study освобождается, а
    best_params/best_value кэшируются. Без этого Optuna держит в памяти
    всю историю trials (~300 KB на study); за 50 эпох × 20 кандидатов ×
    ~22 пары × ~50 окон = ~22 000 studies = ~6.6 GB утечки.
    """

    MAX_TRIALS = 30

    def __init__(self, study: optuna.Study) -> None:
        self._study: optuna.Study | None = study
        self._best_params_cached: dict[str, Any] | None = None
        self._best_value_cached: float | None = None
        self._completed_count: int = 0

    @property
    def best_params(self) -> dict[str, Any]:
        # После optimize() возвращаем cached value (study уже освобождён).
        if self._best_params_cached is not None:
            return dict(self._best_params_cached)
        if self._study is None:
            return {"_no_trials_completed": True}
        try:
            completed = [t for t in self._study.trials
                         if t.state == optuna.trial.TrialState.COMPLETE]
        except Exception:
            completed = []
        if not completed:
            return {"_no_trials_completed": True}
        try:
            return dict(self._study.best_params)
        except ValueError:
            return {"_no_trials_completed": True}

    @property
    def best_value(self) -> float:
        if self._best_value_cached is not None:
            return self._best_value_cached
        if self._study is None:
            return float("nan")
        try:
            return float(self._study.best_value)
        except ValueError:
            return float("nan")

    @property
    def trials(self):
        return self._study.trials if self._study is not None else []

    def optimize(self, objective, n_trials: int = 30, **kwargs: Any) -> None:
        if n_trials > self.MAX_TRIALS:
            raise ValueError(
                f"n_trials={n_trials} exceeds the hard cap of "
                f"{self.MAX_TRIALS} per walk-forward window"
            )
        kwargs.pop("timeout", None)
        kwargs.pop("show_progress_bar", None)
        assert self._study is not None, "Study уже освобождён"
        try:
            self._study.optimize(objective, n_trials=n_trials, **kwargs)
        finally:
            # Cache best_params / best_value ПЕРЕД освобождением study.
            try:
                completed = [t for t in self._study.trials
                             if t.state == optuna.trial.TrialState.COMPLETE]
                self._completed_count = len(completed)
                if completed:
                    self._best_params_cached = dict(self._study.best_params)
                    self._best_value_cached = float(self._study.best_value)
                else:
                    self._best_params_cached = {"_no_trials_completed": True}
                    self._best_value_cached = float("nan")
            except (ValueError, Exception):
                self._best_params_cached = {"_no_trials_completed": True}
                self._best_value_cached = float("nan")
            # Освобождаем reference на study — Python GC может освободить
            # in-memory storage trials (~300 KB) когда последний reference
            # уходит. gc.collect() гарантирует немедленное освобождение.
            self._study = None
            import gc
            gc.collect()


def create_study(
    study_name: str = "tune",
    seed: int = 42,
    multivariate: bool = True,
) -> _StudyGuard:
    """Create an Optuna study with a deterministic TPE sampler."""
    optuna.logging.set_verbosity(optuna.logging.WARNING)
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", optuna.exceptions.ExperimentalWarning)
        sampler = optuna.samplers.TPESampler(seed=seed, multivariate=multivariate)
    study = optuna.create_study(direction="maximize", sampler=sampler, study_name=study_name)
    return _StudyGuard(study)


# ---------------------------------------------------------------------------
# Default internal validator: strategy return vs RUONIA − 1 %
# ---------------------------------------------------------------------------

def default_propose_use_ruonia(
    params: Mapping[str, Any],
    validate_slice: pd.DataFrame,
    ruonia_slice: pd.DataFrame,
    signal_validate: pd.Series,
) -> bool:
    """Compare strategy cumulative return on the validation tail
    against the RUONIA-minus-one-percent benchmark.
    """
    _ = params
    if validate_slice.empty or "ret_pair" not in validate_slice.columns:
        return True
    sig = np.asarray(signal_validate.reindex(validate_slice.index).fillna(0).values, dtype=float)
    rp = np.asarray(validate_slice["ret_pair"].values, dtype=float)
    if sig.size != rp.size or sig.size == 0:
        return True
    strat_return = float(np.prod(
        cost_aware_lagged_factors(
            sig, rp, commission_bps=DEFAULT_COMMISSION_BPS
        )
    ))
    ann_pct = pd.to_numeric(ruonia_slice.get("value", pd.Series(dtype=float)),
                            errors="coerce").reindex(validate_slice.index).ffill().fillna(0.0)
    bench_daily = (ann_pct - 1.0) / 100.0 / 365.0
    bench_return = float(np.prod(1.0 + bench_daily.values))
    return strat_return > bench_return


# ---------------------------------------------------------------------------
# Result containers
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class WindowReport:
    train_start: Any
    train_end: Any
    apply_start: Any
    apply_end: Any
    params: dict[str, Any]
    use_params: bool


@dataclass(frozen=True)
class WalkforwardResult:
    signal: pd.Series
    last_params: dict[str, Any]
    last_use_params: bool
    history: list[WindowReport] = field(default_factory=list)
    train_window: int = 0
    apply_window: int = 0


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _sanitize(df: pd.DataFrame) -> pd.DataFrame:
    return df.drop(columns=[c for c in _REALIZED if c in df.columns],
                   errors="ignore").copy()


def _normalize_signal(series, index: pd.Index) -> pd.Series:
    s = pd.Series(series)
    if not s.index.equals(index):
        s = s.reindex(index)
    s = s.fillna(0)
    s = s.clip(-1, 1)
    return s.astype(int)


def _resolve_pos(df_index: pd.Index, ts: Any) -> int | None:
    """Resolve a timestamp to a positional integer index, or None if absent."""
    try:
        pos = df_index.get_loc(ts)
    except KeyError:
        return None
    if isinstance(pos, slice):
        return int(pos.stop) - 1
    if isinstance(pos, np.ndarray):
        matches = np.flatnonzero(pos)
        if matches.size == 0:
            return None
        return int(matches[-1])
    return int(pos)


def _apply_per_date(
    apply_fn: ApplyFn,
    df: pd.DataFrame,
    ruonia: pd.DataFrame,
    params: Mapping[str, Any],
    target_idx: pd.Index,
    *,
    train_window: int,
    initial_position: int = 0,
) -> pd.Series:
    """Iterate `target_idx` date by date and call `apply_fn` with prefix-only.

    For each `t` in `target_idx`:

        prefix_slice = df.iloc[max(0, t_pos + 1 - train_window) : t_pos + 1]

    is passed to `apply_fn`. The slice contains only rows strictly in the
    past plus the bar `t` itself — never any row past `t`. The strategy may
    return a full series; the engine reads `signal[t] = series.iloc[-1]`.
    The engine injects `_previous_signal` into a per-date copy of `params`.
    This is past-only state: it is the signal produced for the prior bar,
    allowing causal state machines to continue an open position across
    prefix slices and walk-forward parameter windows.

    Look-ahead bias is architecturally impossible: future rows are not
    present in the slice that `apply_fn` sees.
    """
    out = pd.Series(0, index=target_idx, dtype=int)
    if target_idx.empty:
        return out
    previous_signal = int(np.clip(initial_position, -1, 1))
    for t in target_idx:
        t_pos = _resolve_pos(df.index, t)
        if t_pos is None:
            continue
        prefix_lo = max(0, t_pos + 1 - train_window)
        prefix_slice = _sanitize(df.iloc[prefix_lo : t_pos + 1])
        if prefix_slice.empty:
            continue
        prefix_ruonia = ruonia.reindex(prefix_slice.index).ffill().fillna(0.0)
        try:
            params_for_date = dict(params)
            params_for_date["_previous_signal"] = previous_signal
            sig = apply_fn(prefix_slice, prefix_ruonia, MappingProxyType(params_for_date))
        except Exception:
            # Candidate apply raised — abstain on this date only.
            previous_signal = 0
            continue
        try:
            value = int(_normalize_signal(sig, pd.Index([t])).iloc[0])
        except Exception:
            previous_signal = 0
            continue
        out.loc[t] = value
        previous_signal = value
    return out


def _validate_hparams(train_window: int, apply_window: int) -> None:
    if not (60 <= train_window <= 504):
        raise ValueError(f"train_window={train_window} outside [60, 504]")
    if not (5 <= apply_window <= 63):
        raise ValueError(f"apply_window={apply_window} outside [5, 63]")
    if apply_window >= train_window:
        raise ValueError(f"apply_window={apply_window} must be < train_window={train_window}")


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def run_walkforward(
    df: pd.DataFrame,
    ruonia: pd.DataFrame,
    *,
    tune_fn: TuneFn,
    apply_fn: ApplyFn,
    propose_use_fn: ProposeUseFn = default_propose_use_ruonia,
    train_window: int = PARIS_INITIAL_WINDOW,
    apply_window: int = PARIS_STEP,
    perf_window: int = PARIS_PERFORMANCE_WINDOW,
    freeze_tune_after: pd.Timestamp | None = None,
    **legacy_kwargs: Any,
) -> WalkforwardResult:
    """Rolling walk-forward with prefix-only apply iteration.

    Re-tunes every `apply_window` rows through the entire dataframe (Paris
    contour) by default. The final partial tail after the last complete
    window is covered by re-applying the last accepted params via the same
    prefix-only iteration.

    `freeze_tune_after`: если задано, tune_fn перестаёт вызываться когда
    конец train-окна (`tr_hi - 1`) выходит за эту дату. Apply продолжает
    итерироваться через весь df с last accepted params. Это даёт строгое
    разделение train (tune+apply rolling) / val (apply only с фиксированными
    параметрами). Используется чтобы LLM-кандидат фитился ТОЛЬКО на train,
    а на val происходит only out-of-sample apply для архивного отбора.

    `apply_fn` is invoked once per target date with a slice that ends at
    that date — future rows are never visible to the candidate. The engine
    passes `_previous_signal` in the params copy for each date so causal
    state machines can preserve position state.

    Any unknown keyword arguments are silently accepted for backwards
    compatibility with older callers — they have no effect.
    """
    _ = legacy_kwargs
    _validate_hparams(train_window, apply_window)
    if df.empty:
        return WalkforwardResult(signal=pd.Series(dtype=int), last_params={},
                                 last_use_params=False,
                                 train_window=train_window, apply_window=apply_window)

    signal = pd.Series(0, index=df.index, dtype=int)
    history: list[WindowReport] = []
    last_params: dict[str, Any] = {}
    last_use_params: bool = False
    # _previous_signal threading: stateful strategies (which iterate prefix
    # and rebuild position state) reset to pos=0 inside each apply window,
    # which on rolling re-tune at the 30-day boundary can force a spurious
    # entry/exit. Передаём через params['_previous_signal'] последнее
    # committed значение прошлого apply window; стратегия может его прочесть
    # и использовать как начальную позицию у границы. Стратегии, которые
    # не читают этот ключ, получают прежнее поведение (back-compat).
    last_committed_signal: int = 0

    n = len(df)
    start = 0

    # Pre-compute realized pair return once (only used for the validate slice
    # and the val-frozen reference; never exposed to tune or apply).
    realized = (df["adj1"].pct_change().fillna(0.0)
                - df["adj2"].pct_change().fillna(0.0))

    # ---- Rolling re-tune phase ----------------------------------------------
    while start + train_window + apply_window <= n:
        tr_lo = start
        tr_hi = start + train_window
        ap_lo = tr_hi
        ap_hi = min(tr_hi + apply_window, n)

        # Если freeze_tune_after задан И последняя строка train окна вышла
        # за эту дату — НЕ вызываем tune_fn, используем last_params.
        # Это значит strategy на val-датах применяется с train-end params.
        tune_frozen_here = (
            freeze_tune_after is not None
            and last_params  # есть хоть один tune call в train
            and df.index[tr_hi - 1] > freeze_tune_after
        )

        train_slice = _sanitize(df.iloc[tr_lo:tr_hi])
        ruonia_train = ruonia.reindex(train_slice.index).ffill().fillna(0.0)

        if tune_frozen_here:
            # Используем last_params (последний tune был в train)
            params = dict(last_params)
        else:
            try:
                raw_params = tune_fn(train_slice, ruonia_train)
                params = dict(raw_params)
            except Exception as e:
                params = {"_tune_fn_raised": type(e).__name__}

        # ---- internal validation (prefix-only) ------------------------
        v_lo = max(tr_lo, tr_hi - perf_window)
        validate_idx = df.index[v_lo:tr_hi]
        try:
            sig_validate = _apply_per_date(
                apply_fn, df, ruonia, MappingProxyType(params), validate_idx,
                train_window=train_window,
            )
        except Exception:
            sig_validate = pd.Series(0, index=validate_idx, dtype=int)

        validate_slice = df.iloc[v_lo:tr_hi].copy()
        validate_slice["ret_pair"] = realized.iloc[v_lo:tr_hi].values
        try:
            use_params = bool(propose_use_fn(
                MappingProxyType(params), validate_slice,
                ruonia.reindex(validate_idx).ffill().fillna(0.0),
                sig_validate,
            ))
        except Exception:
            use_params = True

        # ---- application (prefix-only per-date) ------------------------
        target_idx = df.index[ap_lo:ap_hi]
        # Thread _previous_signal в params для apply: стратегия может
        # прочесть последний committed signal предыдущего apply window
        # как стартовую позицию у границы и не делать spurious flip.
        apply_params = {**dict(params), "_previous_signal": int(last_committed_signal)}
        try:
            sig_chunk = _apply_per_date(
                apply_fn, df, ruonia, MappingProxyType(apply_params), target_idx,
                train_window=train_window,
                initial_position=(
                    int(signal.iloc[ap_lo - 1]) if ap_lo > 0 and len(signal) else 0
                ),
            )
        except Exception:
            sig_chunk = pd.Series(0, index=target_idx, dtype=int)
        if not use_params:
            sig_chunk[:] = 0
        signal.loc[target_idx] = sig_chunk.values
        # Update committed signal for next apply window's _previous_signal.
        if len(sig_chunk) > 0:
            last_committed_signal = int(sig_chunk.iloc[-1])

        history.append(WindowReport(
            train_start=df.index[tr_lo], train_end=df.index[tr_hi - 1],
            apply_start=df.index[ap_lo], apply_end=df.index[ap_hi - 1],
            params=dict(params), use_params=use_params,
        ))
        last_params, last_use_params = dict(params), use_params

        start += apply_window

    # ---- Final partial tail: re-apply last accepted params --------------
    tail_pos = start + train_window
    if last_params and tail_pos < n:
        target_idx = df.index[tail_pos:n]
        tail_params = {**dict(last_params), "_previous_signal": int(last_committed_signal)}
        try:
            sig_tail = _apply_per_date(
                apply_fn, df, ruonia,
                MappingProxyType(tail_params), target_idx,
                train_window=train_window,
                initial_position=(
                    int(signal.iloc[tail_pos - 1]) if tail_pos > 0 and len(signal) else 0
                ),
            )
        except Exception:
            sig_tail = pd.Series(0, index=target_idx, dtype=int)
        if not last_use_params:
            sig_tail[:] = 0
        signal.loc[target_idx] = sig_tail.values
        history.append(WindowReport(
            train_start=df.index[max(0, tail_pos - train_window)],
            train_end=df.index[tail_pos - 1],
            apply_start=df.index[tail_pos],
            apply_end=df.index[n - 1],
            params=dict(last_params),
            use_params=last_use_params,
        ))

    return WalkforwardResult(
        signal=signal.astype(int),
        last_params=dict(last_params),
        last_use_params=last_use_params,
        history=history,
        train_window=train_window,
        apply_window=apply_window,
    )


def run_paris_walkforward(
    df: pd.DataFrame,
    ruonia: pd.DataFrame,
    *,
    tune_fn: TuneFn,
    apply_fn: ApplyFn,
    propose_use_fn: ProposeUseFn = default_propose_use_ruonia,
    initial_window: int = PARIS_INITIAL_WINDOW,
    step: int = PARIS_STEP,
    performance_window: int = PARIS_PERFORMANCE_WINDOW,
    freeze_tune_after: pd.Timestamp | None = None,
    **legacy_kwargs: Any,
) -> WalkforwardResult:
    """Rolling walk-forward over all available data — alias for run_walkforward.

    Kept as a separate symbol so older configs that name this function
    explicitly keep working. Identical to `run_walkforward` with
    `(train_window=initial_window, apply_window=step, perf_window=performance_window)`.

    `freeze_tune_after` пробрасывается в run_walkforward для строгого
    train/val разделения.
    """
    _ = legacy_kwargs
    return run_walkforward(
        df,
        ruonia,
        tune_fn=tune_fn,
        apply_fn=apply_fn,
        propose_use_fn=propose_use_fn,
        train_window=initial_window,
        apply_window=step,
        perf_window=performance_window,
        freeze_tune_after=freeze_tune_after,
    )
