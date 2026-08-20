from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, RSQUARE_T, DECAYLINEAR, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract pricing and market inputs
    high = panel['high'].unstack('secid')
    low = panel['low'].unstack('secid')
    c = panel['adj_close'].unstack('secid')
    o = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    
    # Microstructure: Overnight gap signal, ranked to ensure cross-sectional stability
    prev_c = c.shift(1)
    overnight_gap = RANK(np.log((o / (prev_c + 1e-9)).clip(0.9, 1.1)))

    # Path Quality: Parkinson-vol-normalized trend consistency
    # Range-based vol (log(H/L)) is more robust to intraday noise than return standard deviation
    log_range = np.log((high / (low + 1e-9)).clip(1, 10))**2
    parkinson = log_range.rolling(60, min_periods=20).mean()
    trend_consistency = RANK(RSQUARE_T(c, 60) / (parkinson + 1e-9))

    # Liquidity: VWAP-divergence captures intraday price pressure
    vwap_div = RANK(-(c / (vwap + 1e-9) - 1.0))

    # Regime Filter: EMA-smoothed market trend to provide continuous directional conviction
    mkt_trend = mkt_ret.rolling(60).mean()
    regime_mask = EMA(mkt_trend, 20)

    # Signal Synthesis: Blended components with increased decay windows to control turnover
    raw_signal = (0.35 * trend_consistency + 0.3 * overnight_gap + 0.35 * vwap_div)
    
    # Apply longer decay window to prioritize signal persistence; target autocorr > 0.9
    smoothed_signal = DECAYLINEAR(raw_signal, 504) * regime_mask

    # Volatility normalization using Parkinson range to dampen idiosyncratic risk
    vol_adj = np.sqrt(parkinson) + 1e-9
    final_signal = smoothed_signal / vol_adj

    # Final cross-sectional rank for stable long-only participation
    return RANK(final_signal)