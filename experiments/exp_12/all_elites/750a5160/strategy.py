from __future__ import annotations

import pandas as pd

from helper import RANK, TS_MEAN, TS_RANK, SHIFT, SIGN, EMA, REGBETA


def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # 1. Unstack raw price, volume, and index series
    vwap = panel["vwap"].unstack("secid")
    volume = panel["volume"].unstack("secid")
    open_p = panel["open"].unstack("secid")
    close_p = panel["close"].unstack("secid")
    ret = panel["ret"].unstack("secid")
    mkt_ret = panel["mkt_ret"].unstack("secid")

    # 2. Extract idiosyncratic returns via beta-residualization
    # Estimate rolling 60-day beta of each security relative to the IMOEX index
    beta = REGBETA(ret, mkt_ret, 60)
    # Subtract market beta component to get residual returns (lagged beta to avoid look-ahead)
    res_ret = ret - SHIFT(beta, 1) * mkt_ret
    # Reconstruct an idiosyncratic cumulative price path from the residual returns
    res_price = res_ret.cumsum()

    # 3. Robust, scaled overnight gap formulation
    prev_close = SHIFT(close_p, 1)
    raw_gap = open_p / prev_close.where(prev_close > 0) - 1.0
    # Smooth the gap over a 21-day window and convert to a cross-sectional daily rank
    smoothed_gap = TS_MEAN(raw_gap, 21)
    gap_regime = RANK(smoothed_gap)

    # 4. Long-term volume surge tracker, scaled using TS_RANK to suppress price-volume outliers
    long_vol_ma = TS_MEAN(volume, 120)
    raw_vol_surge = volume / long_vol_ma.where(long_vol_ma > 0)
    vol_surge_rank = TS_RANK(raw_vol_surge, 60)

    blend = None
    # Use multi-horizon trend windows to ensure stability across different market conditions
    horizons = (60, 90, 120, 180, 250)

    for lag in horizons:
        # Measure idiosyncratic trend deviation on the reconstructed residual price path
        res_ma = TS_MEAN(res_price, lag)
        trend_dev = res_price / res_ma.where(res_ma > 0) - 1.0

        # Standardize the trend signal cross-sectionally
        trend_rank = RANK(trend_dev)

        # Combine the scaled trend, volume, and overnight gap components
        # Multiplying standardized signals preserves ordinal structures without outlier dominance
        conditioned_signal = trend_rank * vol_surge_rank * gap_regime

        # Accumulate the ranked signal for this horizon
        sig_rank = RANK(conditioned_signal)
        blend = sig_rank if blend is None else blend + sig_rank

    # Compute the average ranking across all trend horizons
    avg_blend = blend / float(len(horizons))

    # 5. Final smoothing with a 30-day EMA to suppress high-frequency noise and dramatically reduce turnover costs
    smoothed_blend = EMA(avg_blend, 30)

    # Re-rank cross-sectionally to return a clean, un-decayed rank representation
    return RANK(smoothed_blend)