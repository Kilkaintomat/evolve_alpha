from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, ZSCORE, TS_MEAN, RSQUARE_T

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack core pricing and context data for alpha construction
    c = panel['adj_close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    fx = panel['usdrub'].unstack('secid')

    # 1. Momentum: 22-day trend intensity
    mom = (c / c.shift(22)) - 1.0
    
    # Path-quality constraint: only favor momentum with high linear trend fit (R^2)
    # This filters out choppy, low-conviction trends.
    trend_fit = RSQUARE_T(mom, 22)
    mom_quality = mom * trend_fit

    # 2. Reversal: Reduced to 3 days to better capture short-term liquidity-providing anomalies
    rev = -((c / c.shift(3)) - 1.0)

    # 3. Volatility Scaling: Parkinson Range
    # Penalize signals during high-dispersion regimes
    parkinson = (np.log(h / (l + 1e-9))**2).rolling(20).mean()
    vol_scale = parkinson + 1e-6

    # 4. Standardized signal components
    z_mom = ZSCORE(mom_quality)
    z_rev = ZSCORE(rev)
    z_vol = ZSCORE(np.log(vol + 1e-9) - TS_MEAN(np.log(vol + 1e-9), 20))

    # 5. Combined dynamic alpha
    # FX trend provides a regime-switching toggle for macro sensitivity
    fx_trend = np.sign(fx / fx.shift(20) - 1.0)
    raw_alpha = (z_mom + z_rev + z_vol) * fx_trend

    # 6. Smoothing and Normalization
    # Reduced EMA window to 30 to enable faster adaptation to market shifts
    smoothed = EMA(raw_alpha / vol_scale, 30)

    # 7. Final output ranked cross-sectionally for stability
    return RANK(smoothed)