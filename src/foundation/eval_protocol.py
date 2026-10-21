"""Single source of truth for the evaluation protocol.

The evolution scorer (factor_research) and the champion backtest (factor_portfolio) both
read EVAL_PROTOCOL. The set of methods and their parameters (rolling window without
fixation versus fit-once fixation, resample horizon, residual-beta window, lag, combiner
mode) must match across evolution and backtest. Only the data partition (train_val versus
test) and the read-out metric (RankIC versus portfolio PnL) differ.

Two parameter regimes (alpha_factors.pdf, ML section): a rolling-linear combiner reuses
rolling windows without fixing weights (weights re-estimate each step); LightGBM fixes its
hyperparameters. The factor evaluation code stays identical in both stages.
"""
from __future__ import annotations

import os
from dataclasses import dataclass

# Контур intraday_hour (лончер run_alpha.sh --contour intraday_hour) переключает рабочий
# горизонт на часовые бары: resample=1h, lag=decide_t_trade_t1_open (сигнал по закрытию
# часа h, исполнение по открытию часа h+1). Числовые параметры протокола (beta_window_bars,
# horizon_bars, exec_lag_bars) НЕ меняются: панель контура кодирует ret как total-return
# открытие-к-открытию, и сдвиги в барах означают там ровно требуемый тайминг.
_RESAMPLE = os.environ.get("ALPHA_EVAL_RESAMPLE", "1d")
_LAG = os.environ.get("ALPHA_EVAL_LAG", "decide_t_trade_t1_close")


@dataclass(frozen=True)
class EvalProtocol:
    """Shared evaluation methods and parameters for evolution and backtest."""

    resample: str = _RESAMPLE                    # working horizon: 1d (MOEX EOD) or 1h
    factor_window: str = "rolling_no_fixation"   # recompute the factor from each prefix
    residual_beta: str = "rolling_no_fixation"   # rolling OLS beta vs IMOEX, lagged
    beta_window_bars: int = 250                  # in bars of the working horizon
    horizon_bars: int = 1                        # forward residual-return horizon, bars
    lag: str = _LAG                              # ТЗ: decide on bar t, trade on bar t+1
    exec_lag_bars: int = 2                       # weights formed at t earn ret starting at t+2
    combiner: str = "rolling_linear"             # rolling_linear (start) or lightgbm (fixed)
    normalization: str = "rolling_zscore"

    @property
    def ic_skip_bars(self) -> int:
        """Bars between the signal bar and the first earnable return bar.

        The IC family must score the factor against the return it can actually
        capture: with exec_lag_bars = 2 (decide at close t, fill at close t+1)
        the first earned bar is t+2, so the 1-bar IC target is ret.shift(-2).
        """
        return self.exec_lag_bars - 1

    @property
    def boundary_skip_bars(self) -> int:
        """Bars to drop at the END of a window so its target stays inside it.

        The IC target of bar t is the residual return of bar t + ic_skip_bars +
        horizon_bars, so the last two bars of any window are scored against bars
        of the NEXT window. П-7 of the audit requires those bars dropped at every
        window boundary; trim_window_tail does it.
        """
        return self.ic_skip_bars + self.horizon_bars

    def fingerprint(self) -> str:
        """Stable string logged with the champion to prove the same protocol ran in both stages."""
        return "|".join(f"{k}={v}" for k, v in sorted(vars(self).items()))


EVAL_PROTOCOL = EvalProtocol()


def trim_window_tail(dates, *, protocol: EvalProtocol = EVAL_PROTOCOL):
    """Drop the last boundary_skip_bars bars of a window's date index (П-7).

    Warming a factor across a boundary backwards is legal (it reads only the past),
    so only the tail is trimmed. Returns the index unchanged when it is shorter
    than the skip.
    """
    n = protocol.boundary_skip_bars
    if n <= 0 or len(dates) <= n:
        return dates
    return dates[:-n]


def forward_target(target_wide, dates=None, *, horizon_bars: int | None = None, eligible=None,
                   protocol: EvalProtocol = EVAL_PROTOCOL):
    """Цель IC бара t: доходность бара t + ic_skip_bars + horizon_bars, сдвиг по ПОЛНОЙ оси.

    Единственное место, где делается этот сдвиг. Порядок операций здесь и есть содержание
    функции: сначала shift по всей торговой оси `target_wide`, только потом отбор `dates`.
    Обратный порядок (сначала урезать окно допуска до баров дыр, затем сдвинуть) склеивает
    дыры и приписывает последним барам дыры доходность первых баров СЛЕДУЮЩЕЙ дыры, то
    есть следующего года: на девяти дырах exp_905 так портились 18 из 424 баров.

    Хвостовая обрезка П-7 (trim_window_tail внутри exclude_window_dates) убирает бары, чья
    цель вообще выходит за правую границу дыры, и остаётся нужной: эти две функции решают
    разные половины одной задачи и не заменяют друг друга.

    Args:
        target_wide: широкий (bars x secid) фрейм цели на ПОЛНОЙ торговой оси.
        dates: если задано — индекс, на который переиндексируется результат (бары дыр).
        horizon_bars: горизонт в барах; по умолчанию protocol.horizon_bars.
    """
    h = protocol.horizon_bars if horizon_bars is None else int(horizon_bars)
    fwd = calendar_target(target_wide, protocol.ic_skip_bars + h, eligible=eligible)
    return fwd if dates is None else fwd.reindex(dates)


def calendar_target(target_wide, steps, *, eligible=None):
    """Forward target on the full grid; purge paths crossing a reserved block."""
    fwd = target_wide.shift(-steps)
    if eligible is not None:
        keep = eligible.reindex(target_wide.index, fill_value=False).astype(bool)
        valid = keep.copy()
        for offset in range(1, steps + 1):
            valid &= keep.shift(-offset, fill_value=False)
        fwd = fwd.where(valid, axis=0)
    from foundation.trading_calendar import trading_mask, metric_mask
    # Score signals only if their next-bar order can execute. Metric exclusions
    # are applied after the target shift; prices/rolling history retain Sundays.
    import pandas as pd
    can_execute = pd.Series(trading_mask(target_wide.index), index=target_wide.index).shift(-1, fill_value=False)
    fwd = fwd.where(can_execute & metric_mask(target_wide.index), axis=0)
    return fwd
