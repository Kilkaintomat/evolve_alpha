from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core market primitives for cross-sectional calculation
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Volume-scaled Price-VWAP deviation
    # Captures liquidity-induced price pressure relative to typical volume
    dev = (c - vwap) / (vwap + 1e-9)
    liquidity_dev = dev * turnover

    # 2. Volatility Management: Parkinson range for robust intraday risk calculation
    # Replaced simple EMA with a longer window to dampen noise during regime switches
    parkinson = (np.log(h / l.replace(0, 1e-9)) ** 2) / (4.0 * np.log(2.0))
    vol_dampener = EMA(parkinson, 60)

    # 3. Liquidity Risk: Amihud-based idiosyncratic liquidity shock
    # Measures the price impact relative to trading volume to penalize illiquid outliers
    amihud = (ret.abs() / val.replace(0, 1e-9)).replace([np.inf, -np.inf], np.nan)
    amihud_shock = (amihud / TS_MEAN(amihud.fillna(method='ffill'), 60)) - 1.0

    # 4. Composite Signal: Combining mean-reversion with liquidity shock penalty
    # Negative sign targets mean-reversion; dampening scales by risk and liquidity friction
    raw_signal = -1.0 * liquidity_dev / (vol_dampener + 1e-9) - 0.2 * amihud_shock

    # 5. Signal Stabilization: 10-day decay-linear smoothing
    # Significantly reduces the turnover regularizer penalty as per turnover_reduction insight
    smoothed_signal = DECAYLINEAR(raw_signal, 10)

    # 6. Final Ranking: Cross-sectional alpha output
    # Returning the final factor rank for long-only book allocation
    return RANK(smoothed_signal)