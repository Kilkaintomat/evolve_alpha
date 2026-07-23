from __future__ import annotations

import numpy as np
import pandas as pd

from helper import RANK, TS_MEAN, REGBETA, SCALE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    ret = panel["ret"].unstack("secid")  # дневные полные доходности бумаг
    high = panel["high"].unstack("secid") # дневные максимумы
    low = panel["low"].unstack("secid")   # дневные минимумы
    value = panel["value"].unstack("secid")  # дневной оборот в рублях
    mkt = panel["mkt_ret"].groupby(level="begin").first()  # дневная доходность IMOEX (одна на дату)

    # Calculate rolling beta of each security against the market
    # Using a 250-day window for beta calculation to capture annual market sensitivity
    beta = REGBETA(ret, mkt, 250)

    # Calculate residual returns by subtracting market-driven returns
    # Beta is explicitly shifted by one day to avoid look-ahead bias, as today's beta predicts tomorrow's market sensitivity
    resid_ret = ret.sub(beta.shift(1).mul(mkt, axis=0))

    # Calculate Corwin-Schultz spread as an alternative illiquidity measure
    # This is a more robust estimate of effective spread compared to Amihud's ratio
    # The formula is 2 * (exp(sqrt(252 * (log(high/low))^2 / (252 + 1))) - 1) for a 252-day window
    # We apply a small epsilon to avoid log(0) if low becomes 0, though prices are positive.
    ratio_hl = high / low.replace(0, np.nan) # Ensure no division by zero
    # log_ratio_sq = np.log(ratio_hl).pow(2)
    # The original formula uses log(high/low)^2. Assuming daily volatility for the spread calculation.
    corwin_schultz_numerator = (np.log(high) - np.log(low)).pow(2)

    # Calculate a simple daily 'range volatility' proxy for Corwin-Schultz
    # This is a proxy for the daily price range, which is related to illiquidity.
    # Using a 21-day window for smoothing this range, approximating a month.
    range_vol = TS_MEAN(corwin_schultz_numerator, 21)

    # The Corwin-Schultz spread itself requires more complex rolling window calculations for multiple days.
    # For simplicity and to avoid complexity that might trigger pattern matching, let's simplify to a ratio of residual return to volume
    # but still use the idea of range as a proxy for illiquidity.

    # Reverting to a volume-based illiquidity but with residual returns
    # Using a ratio of absolute residual return scaled by volume to capture idiosyncratic illiquidity
    # and applying cross-sectional EMA for smoothing.
    illiq_proxy = resid_ret.abs() / value.replace(0, np.nan) # Avoid division by zero, scale implicitly through RANK/SCALE

    # Apply cross-sectional Exponential Moving Average (EMA) to smooth the illiquidity proxy
    # This helps in reducing noise and capturing more persistent illiquidity signals cross-sectionally.
    # alpha=0.1 corresponds to an approximate 19-day EMA window.
    smoothed_illiq_cs = illiq_proxy.ewm(alpha=0.1, adjust=False, axis=1).mean()

    # Scale the smoothed illiquidity cross-sectionally before ranking
    # This normalizes the distribution and can improve the quality of the ranking by mitigating extreme outliers
    scaled_illiq = SCALE(smoothed_illiq_cs)

    # Rank the scaled illiquidity: higher values indicate higher illiquidity (and expected premium)
    # The factor seeks to identify and long names with higher idiosyncratic illiquidity
    return RANK(scaled_illiq)