from __future__ import annotations
import pandas as pd
from helper import ZSCORE, DECAYLINEAR, SHIFT, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format for cross-sectional operations
    adj_c = panel['adj_close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    close_p = panel['close'].unstack('secid')

    # Calculate beta-residual returns to focus on idiosyncratic stock alpha
    # Beta is estimated over a trailing 250-bar window as per requirement
    beta = REGBETA(ret, mkt_ret, 250)
    res_ret = ret - beta.shift(1) * mkt_ret

    # Overnight gap component captures mean-reversion in overnight news
    prev_c = SHIFT(adj_c, 1)
    overnight_gap = (open_p - prev_c) / prev_c

    # Intraday liquidity pressure: relative distance from VWAP
    # Divergence from VWAP often indicates temporary order-flow imbalances
    intraday_pressure = (close_p / vwap) - 1

    # Combine the residual return with the microstructure signals
    # We subtract the gap and pressure to act as a mean-reversion signal
    raw_signal = res_ret - 0.5 * overnight_gap - 0.5 * intraday_pressure

    # Smooth with DECAYLINEAR to ensure signal stability and reduce turnover cost
    # 60-bar window balances responsiveness with trade-frequency mitigation
    smoothed_signal = DECAYLINEAR(raw_signal, 60)

    # Return ZSCORE to provide consistent cross-sectional ranking
    return ZSCORE(smoothed_signal)