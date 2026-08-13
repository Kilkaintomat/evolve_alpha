from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, DECAYLINEAR, TS_MEAN, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for calculation
    close = panel['close'].unstack('secid')
    open_p = panel['open'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Trend Momentum: 20-day decay-weighted vol-adjusted return
    # Captures persistence while avoiding high-volatility noise
    vol_adj_ret = ret / (TS_STD(ret, 20) + 1e-9)
    trend = DECAYLINEAR(vol_adj_ret, 20)

    # 2. Microstructure: VWAP-drift proxy
    # Measures intraday price pressure (close vs vwap) which identifies exhaustion
    vwap_drift = (close / (vwap + 1e-9)) - 1.0

    # 3. Liquidity: Amihud shock to identify execution-constrained regimes
    # This helps the Beta-Neutral book manage the short-leg risk efficiently
    amihud = ret.abs() / (turnover + 1e-9)
    liq_shock = -(amihud / (TS_MEAN(amihud, 60) + 1e-9))

    # 4. Synthesis: Additive ZSCORE combination
    # Combining trend, microstructure, and liquidity without aggressive gating
    # Weights selected to balance momentum with microstructure-driven mean reversion
    raw_signal = 0.4 * ZSCORE(trend) - 0.3 * ZSCORE(vwap_drift) + 0.3 * ZSCORE(liq_shock)

    # 5. Smoothing: EMA(12) to balance signal recency with turnover costs
    # Reduces autocorr while improving recency-weighted IC performance
    return RANK(EMA(raw_signal, 12))