from __future__ import annotations
import pandas as pd
import numpy as np
from helper import IMAX, TS_STD, SMA_CN

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional operations.
    # c: close, h: high, l: low, v: volume
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    v = panel['volume'].unstack('secid')

    # Calculate a 120-day price efficiency score (Aroon-style recency of highs).
    # Longer lookback (120 vs 60) improves signal stability and reduces rank churn.
    price_eff = IMAX(h, 120) / 120.0

    # Abnormal volume calculation using log-intensity to reduce outlier sensitivity.
    # Log-scaling dampens the impact of extreme liquidity events (like block trades).
    vol_norm = np.log1p(v) / (np.log1p(SMA_CN(v, 120, 1)) + 1e-9)

    # Use 120-day rolling STD for volatility normalization.
    # Expanding from 20 to 120 creates a more regime-consistent risk denominator,
    # reducing sensitivity to short-term volatility spikes.
    vol = TS_STD(c.pct_change(1), 120)
    
    # Combine efficiency with log-volume dynamics and scale by long-term volatility.
    # The factor models liquidity-aware price trend quality while strictly 
    # dampening noise-driven turnover.
    factor = (price_eff * vol_norm) / (vol + 1e-9)

    return factor