from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, TS_MEAN, ZSCORE, DELTA, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack primitives for efficient cross-sectional calculation
    c = panel['close'].unstack('secid')
    val = panel['value'].unstack('secid').replace(0, 1e-9)
    ret = panel['ret'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')
    ruonia = panel['ruonia'].unstack('secid')

    # 1. Macro-Conditioning: FX-regime filter using 20-day trend, smoothed to avoid binary spikes
    usd_trend = EMA(DELTA(np.log(usdrub), 20), 40)
    usd_regime = np.tanh(usd_trend * 10.0)

    # 2. Risk-Regime Filter: RUONIA volatility as a proxy for systemic funding stress
    # High RUONIA volatility suggests market instability, dampening aggressive momentum
    ruonia_vol = EMA(TS_STD(ruonia, 20), 60)
    risk_dampener = 1.0 / (1.0 + ruonia_vol)

    # 3. Microstructure: Amihud illiquidity shock, normalized by 63-day rolling mean
    amihud = (ret.abs() / val).replace([np.inf, -np.inf], np.nan)
    amihud_norm = ZSCORE(amihud - TS_MEAN(amihud, 63))
    
    # 4. Momentum & Reversal: Blend with dynamic regime-conditioning
    # We use ZSCORE to make components comparable before dynamic weighting
    momentum = ZSCORE(ret.rolling(60).mean()) * usd_regime * risk_dampener
    reversal = -ZSCORE(ret.rolling(5).mean())

    # 5. Composite Signal: Dynamically weighted based on regime context
    # We reduce the fixed weight dependency by allowing regime components to dominate during trends
    raw_signal = 0.6 * momentum + 0.4 * (0.6 * reversal + 0.4 * amihud_norm)
    
    # 6. Final signal construction: Rank cross-sectionally to ensure robust ordering
    return RANK(raw_signal)