from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MEAN, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking primitives for cross-sectional processing
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['value'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Microstructure anomaly: Price-VWAP deviation scaled by turnover.
    # Captures liquidity-induced price pressure; normalized via ZSCORE to prevent outliers.
    liquidity_dev = ZSCORE(((c - vwap) / (vwap + 1e-9)) * turnover)

    # 2. Amihud liquidity-divergence: Measures price impact per unit of ruble volume.
    # Identifies institutional microstructure frictions; use ZSCORE for stable cross-sectional weighting.
    amihud = (ret.abs() / v.replace(0, 1e-9))
    amihud_divergence = ZSCORE(amihud - TS_MEAN(amihud, 60))

    # 3. Macro-trend conditioning: Capture USDRUB-linked risk regimes.
    # Scale the total signal by the 20-day USDRUB return trend to tilt exposure.
    macro_tilt = (usdrub.pct_change(20).rolling(20).mean() > 0).astype(float) * 2.0 - 1.0

    # 4. Volatility dumper: Parkinson volatility smoothed over 120 days.
    # Provides stable risk-control baseline to dampen signals during high-volatility regimes.
    parkinson = (np.log(h / l.replace(0, 1e-9)) ** 2) / (4.0 * np.log(2.0))
    vol_dampener = 1.0 / (EMA(parkinson, 120) + 1e-9)

    # 5. Composite signal construction.
    # Combining liquidity components and conditioning with macro-trend and volatility dampening.
    raw_signal = (-1.0 * liquidity_dev - 0.5 * amihud_divergence) * vol_dampener * macro_tilt

    # 6. Final smoothing: 20-bar DecayLinear to reduce churn and transaction costs.
    # Increased window to 20 improves persistence and aligns with the observed alpha decay profile.
    return RANK(DECAYLINEAR(raw_signal, 20))