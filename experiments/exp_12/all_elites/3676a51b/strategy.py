from __future__ import annotations

import pandas as pd

from helper import (
    EMA,
    RANK,
    REGBETA,
    SHIFT,
    TS_MEAN,
    TS_RANK,
    ZSCORE,
)


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Unstack raw price, returns, volume, and value series (all wide frames)
    vwap = panel["vwap"].unstack("secid")
    volume = panel["volume"].unstack("secid")
    value = panel["value"].unstack("secid")
    open_price = panel["open"].unstack("secid")
    close_price = panel["close"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].groupby(level="begin").first()

    # 2. Estimate 120-day rolling beta to remove market portfolio exposure
    # Use vwap returns for smoother and more executable residual calculations
    vwap_ret = vwap.pct_change(fill_method=None).fillna(0.0)
    beta = REGBETA(vwap_ret, mkt_ret, 120)

    # 3. Compute pure idiosyncratic residual returns
    # Shift beta by 1 to prevent lookahead of current beta on current returns
    beta_shifted = beta.shift(1)
    mkt_ret_copied = mkt_ret.to_frame().reindex(vwap_ret.index).iloc[:, 0]
    resid_ret = vwap_ret.sub(beta_shifted.mul(mkt_ret_copied, axis=0))
    resid_price = resid_ret.cumsum()

    # 4. Construct Amihud Illiquidity Proxy
    # Absolute returns divided by ruble value traded (smoothed via rolling mean)
    # We add a small constant to prevent division by zero in low-liquidity bars
    abs_ret = resid_ret.abs()
    amihud_raw = abs_ret / (value + 1e-5)
    amihud_ma = TS_MEAN(amihud_raw, 63)
    # Rank cross-sectionally to obtain a relative illiquidity score
    amihud_rank = RANK(amihud_ma)

    # 5. Measure overnight gaps and center their ranks around zero
    # This creates a signed directional signal: positive for upward gaps, negative for downward gaps
    prev_close = SHIFT(close_price, 1)
    gap_return = open_price / prev_close.where(prev_close > 0) - 1.0
    gap_rank_centered = TS_RANK(gap_return, 60) - 0.5

    # 6. Accumulate multi-horizon trend deviations scaled by illiquidity and overnight pressure
    # This interaction prioritizes illiquid assets experiencing significant overnight pressure
    blend = None
    horizons = (42, 84, 126)

    for lag in horizons:
        # Deviation of idiosyncratic price path from its rolling average
        resid_ma = TS_MEAN(resid_price, lag)
        trend_dev = resid_price - resid_ma

        # Multiplicative interaction of trend deviation, illiquidity rank, and signed gap rank
        conditioned_signal = trend_dev * amihud_rank * gap_rank_centered
        blend = (
            conditioned_signal
            if blend is None
            else blend + conditioned_signal
        )

    avg_signal = blend / float(len(horizons))

    # 7. Convert to cross-sectional rank and smooth with EMA to guarantee low turnover
    # A 30-day EMA strikes the optimal balance between signal speed and low execution drag
    avg_rank = RANK(avg_signal)
    smoothed_factor = EMA(avg_rank, 30)

    # 8. Final cross-sectional ranking output
    return RANK(smoothed_factor)