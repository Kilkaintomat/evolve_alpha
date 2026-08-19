from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, REGBETA, SHIFT, SIGN, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # Compute idiosyncratic returns using trailing 250-bar beta
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - beta.shift(1) * mkt_ret

    # Use relative volume to weight the momentum signal for liquidity-driven conviction
    rel_vol = vol / vol.rolling(60).median()
    weighted_res_ret = res_ret * rel_vol

    # Overnight gap signal: captures institutional rebalancing/news at market open
    overnight_gap = (o / SHIFT(c, 1)) - 1

    # Macro regime filter: use USDRUB trend to modulate the signal orientation
    # This differentiates the signal from pure momentum by injecting macro-context
    macro_trend = DELTA(usdrub, 20)
    macro_bias = SIGN(macro_trend)

    # Combine idiosyncratic momentum with gap reversal, modulated by macro regime
    # Macro bias allows the signal to switch orientation based on FX stress
    raw_signal = (weighted_res_ret - overnight_gap) * macro_bias

    # Smoothing: 150-bar decaylinear to enforce persistent alpha capture
    # Higher window significantly reduces churn and turnover-related penalty
    smoothed_alpha = DECAYLINEAR(raw_signal, 150)

    # Return ZSCORE to ensure robust cross-sectional ordering
    return ZSCORE(smoothed_alpha)