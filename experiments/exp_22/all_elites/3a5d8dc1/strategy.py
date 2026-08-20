from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MEAN, WMA_CN, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitive market data for cross-sectional processing.
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-Conditioning: Smoothed USDRUB regime trend.
    # Captures systemic FX stress to modulate liquidity premiums.
    usd_delta = DELTA(np.log(usdrub), 60)
    usd_regime = EMA(usd_delta, 20)

    # 2. Microstructure anomaly: Price-VWAP deviation scaled by turnover.
    # Captures liquidity-induced price pressure relative to volume discovery.
    liquidity_dev = ((c - vwap) / (vwap + 1e-9)) * turnover

    # 3. Amihud liquidity-divergence: Measures price impact per unit of ruble volume.
    # Reduced lookback to 60 days to align with eligibility constraints.
    amihud = (ret.abs() / v.replace(0, 1e-9))
    amihud_divergence = amihud - TS_MEAN(amihud, 60)

    # 4. Structural risk control: Parkinson volatility smoothed over 40 days.
    # Shorter window allows the dampener to react to recent spikes in volatility.
    parkinson = (np.log(h / l.replace(0, 1e-9)) ** 2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (EMA(parkinson, 40) + 1e-9)

    # 5. Composite signal construction: Combine mean-reversion and liquidity features.
    # Conditioned by the macro-regime to flip exposure when FX stress is high.
    raw_signal = (-1.0 * liquidity_dev - 0.5 * amihud_divergence) * vol_dampener * np.sign(usd_regime)

    # 6. Final smoothing: 20-bar WMA to reduce churn and transaction costs.
    # WMA_CN provides better tail-persistence than simple DecayLinear.
    return RANK(WMA_CN(raw_signal, 20))