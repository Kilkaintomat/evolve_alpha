from __future__ import annotations
import numpy as np
import pandas as pd
from helper import IMAX, TS_STD, SMA_CN, RANK, DELTA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional operations.
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    v = panel['volume'].unstack('secid')

    # Trend efficiency: 120-day high-recency score.
    # Capturing structural momentum at a longer horizon.
    price_eff = IMAX(h, 120) / 120.0

    # Abnormal volume: log-intensity reduces impact of liquidity outliers.
    # Using 120-day SMA for a regime-consistent baseline.
    vol_norm = np.log1p(v) / (np.log1p(SMA_CN(v, 120, 1)) + 1e-9)

    # Short-term reversal: 5-day return delta captures mean-reversion.
    # This balances the long-term trend efficiency.
    rev = -1.0 * RANK(DELTA(c, 5) / c.shift(5))

    # Volatility normalization: 120-day STD as risk denominator.
    # Using rank-based normalization to improve cross-sectional stability.
    vol = TS_STD(c.pct_change(1), 120)
    
    # Composite alpha generation: trend efficiency * volume weight + reversal component.
    # Ranked cross-sectionally to ensure robust target tail performance.
    alpha = (RANK(price_eff) * RANK(vol_norm)) + rev
    
    # Return the final ranked alpha scaled by volatility to manage weight quality.
    # Dividing by RANK(vol) prevents low-vol names from dominating while stabilizing the signal.
    return RANK(alpha) / (RANK(vol) + 1e-9)