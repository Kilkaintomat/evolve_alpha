from __future__ import annotations
import pandas as pd
import numpy as np
from helper import DECAYLINEAR, TS_STD, ZSCORE, RANK, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional processing
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    val = panel['value'].unstack('secid')

    # 1. Microstructure: Rank-based VWAP displacement to ensure scale-invariance
    # Using rank-based normalization prevents price-level outliers from skewing the ranking
    vwap_pressure = ZSCORE(RANK((vwap - c) / (vwap + 1e-9)))

    # 2. Overnight component: Signed gap magnitude scaled by volume conviction
    # This captures mean-reversion tendencies linked to overnight price shocks
    gap = (o / c.shift(1)) - 1.0
    rel_vol = val / TS_MEAN(val, 60).replace(0.0, np.nan)
    overnight_gap = RANK(gap) * RANK(rel_vol)

    # 3. Momentum trend: Short-term trend capture (60-day)
    trend_signal = RANK(ret.rolling(60).sum())

    # 4. Parkinson range: Volatility regime proxy
    # Used to dampen signals during high-volatility periods
    parkinson = (np.log(h / l + 1e-9)**2) / (4.0 * np.log(2.0))
    vol_regime = RANK(EMA(parkinson, 20))

    # 5. Composite signal: additive combination of diversified structural signals
    # Combined with dampening of the volatility regime indicator
    raw_signal = trend_signal + vwap_pressure + overnight_gap - 0.5 * vol_regime

    # 6. Regime-aware volatility scaling (60-day window)
    # Normalizing by rolling standard deviation stabilizes signals across market regimes
    hist_vol = TS_STD(ret, 60).replace(0.0, np.nan)
    vol_adjusted = raw_signal / (hist_vol + 1e-9)

    # 7. Final factor: 15-bar smoothing for improved persistence and reduced turnover
    # Increased smoothing reduces transaction costs (turnover_reg penalty) significantly
    final_factor = DECAYLINEAR(ZSCORE(vol_adjusted), 15)
    return final_factor