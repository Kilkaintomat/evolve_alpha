from __future__ import annotations
import numpy as np
import pandas as pd
from helper import TS_MEAN, EMA, RANK

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core price/volume data
    c = panel['close'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')

    # 1. Microstructure: VWAP deviation captures intraday pressure
    vwap_spread = (vw - c) / (c + 1e-8)

    # 2. Amihud-based Liquidity Weight: target microstructure frictions
    # Ratio of turnover to absolute return captures price impact sensitivity
    abs_ret = ret.abs().replace(0, 1e-8)
    amihud_proxy = vol / abs_ret
    liquidity_weight = RANK(amihud_proxy)

    # 3. Composite Signal: Combine VWAP spread with liquidity-adjusted conviction
    # Using rank-normalized components to bound influence
    signal = RANK(vwap_spread) * liquidity_weight

    # 4. Mean Reversion: 21-day window to capture short-term drift anomalies
    # Faster lookback (21 vs 63) improves RankIC sensitivity to recent microstructure shifts
    signal_mean = signal.rolling(21).mean()
    mean_rev = signal - signal_mean

    # 5. Smoothing: 20-day EMA to control turnover while keeping responsiveness
    # Reduced window from 60 to 20 to lower turnover penalty and improve recency
    smoothed_signal = EMA(mean_rev, 20)

    # 6. Final Neutralization: Cross-sectional ranking
    return RANK(smoothed_signal)