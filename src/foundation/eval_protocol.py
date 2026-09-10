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
# часа h, исполнение по открытию часа h+1). Параметры beta_window_bars и exec_lag_bars НЕ
# меняются: панель контура кодирует ret как total-return открытие-к-открытию, и сдвиги в
# барах означают там ровно требуемый тайминг.
#
# horizon_bars с 2026-09-03 настраивается (ALPHA_EVAL_HORIZON_BARS, лончер ставит 10 на
# часовом контуре). До правки цель предсказания была ОДИН бар вперёд на любом контуре, то
# есть на часовой панели фактор отбирался по способности угадать следующий час, а книга
# была обязана переставляться каждый час, чтобы эту способность реализовать. Замер exp_30:
# медианный годовой оборот книги B2 равен 1240 при комиссии 3 б.п. с каждой стороны, то
# есть около 37% капитала в год уходило в комиссию, медианная доходность книги -94%.
# Горизонт H означает две согласованные вещи: цель это НАКОПЛЕННАЯ остаточная доходность
# H баров, начиная с первого заработанного (t+2), а книга держит состав H баров
# (ALPHA_TK_REBALANCE, ставится лончером тем же числом). Держать одно без другого нельзя:
# цель на H баров при ежебарном ребалансе оставила бы оборот прежним, а ребаланс раз в H
# баров при однобаровой цели отбирал бы факторы по горизонту, на котором книга не торгует.
_RESAMPLE = os.environ.get("ALPHA_EVAL_RESAMPLE", "1d")
_LAG = os.environ.get("ALPHA_EVAL_LAG", "decide_t_trade_t1_close")
_HORIZON = max(int(os.environ.get("ALPHA_EVAL_HORIZON_BARS", "1")), 1)


@dataclass(frozen=True)
class EvalProtocol:
    """Shared evaluation methods and parameters for evolution and backtest."""

    resample: str = _RESAMPLE                    # working horizon: 1d (MOEX EOD) or 1h
    factor_window: str = "rolling_no_fixation"   # recompute the factor from each prefix
    residual_beta: str = "rolling_no_fixation"   # rolling OLS beta vs IMOEX, lagged
    beta_window_bars: int = 250                  # in bars of the working horizon
    horizon_bars: int = _HORIZON                 # forward residual-return horizon, bars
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
