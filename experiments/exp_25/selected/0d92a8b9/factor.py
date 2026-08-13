from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, RANK, DECAYLINEAR, EMA, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives: prices and volume
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')

    # 1. Abnormal Volume: volume / 60-day EMA to capture institutional flow
    # Using EMA as a responsive baseline for volume surges
    abnormal_vol = v / (EMA(v, 60) + 1e-9)

    # 2. Parkinson Volatility: Intraday range volatility as a structural risk component
    # Parkinson range volatility captures intraday liquidity friction better than returns
    hl_ratio = np.log(h / l) ** 2
    parkinson = hl_ratio / (4 * np.log(2))
    rel_vol = parkinson / (EMA(parkinson, 60) + 1e-9)

    # 3. Non-linear interaction: Combine liquidity and volatility
    # Use signed power to amplify the tails of the liquidity-volatility signal
    # This interaction filters pressure by actual flow significance vs volatility regime
    raw_signal = ZSCORE(abnormal_vol) * np.sign(ZSCORE(rel_vol)) * (ZSCORE(rel_vol).abs() ** 0.5)

    # 4. Persistence Optimization: Extend decay to 40 days
    # Balancing responsiveness against the need for longer signal persistence
    # to survive T+1 execution lag and reduce turnover
    smoothed_alpha = DECAYLINEAR(raw_signal, 40)

    # 5. Final Ranking for the cross-section
    # Return the cross-sectional rank for the long-only harness
    return RANK(smoothed_alpha)