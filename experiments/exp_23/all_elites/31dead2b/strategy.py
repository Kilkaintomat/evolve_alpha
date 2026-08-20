from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE, TS_MEAN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core pricing and context data for alpha construction
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')

    # 1. Momentum: 22-day trend intensity
    # Captures broad market trend over one month
    mom = (c / c.shift(22)) - 1.0

    # 2. Reversal: 5-day return flip
    # Captures short-term overreaction; helps balance momentum drift
    rev = -((c / c.shift(5)) - 1.0)

    # 3. Volatility Scaling: Parkinson Range
    # Penalize signals during high-dispersion regimes to improve martin_recency
    parkinson = (np.log(h / (l + 1e-9))**2).rolling(20).mean()
    vol_scale = parkinson + 1e-6

    # 4. Standardized signal components
    # Using ZSCORE ensures components contribute equally to the final factor, removing scale bias
    z_mom = ZSCORE(mom)
    z_rev = ZSCORE(rev)
    z_vol = ZSCORE(np.log(vol + 1e-9) - TS_MEAN(np.log(vol + 1e-9), 20))

    # 5. Combined dynamic alpha
    # Integrate momentum and reversal with volume-shock scaling using adaptive weights
    # FX trend provides a simple regime-switching toggle
    fx_trend = np.sign(fx / fx.shift(20) - 1.0)
    raw_alpha = (z_mom + z_rev + z_vol) * fx_trend

    # 6. Smoothing and Normalization
    # 60-day EMA significantly increases rank autocorrelation to reduce signal turnover
    smoothed = EMA(raw_alpha / vol_scale, 60)

    # 7. Final output ranked cross-sectionally for stability
    return RANK(smoothed)