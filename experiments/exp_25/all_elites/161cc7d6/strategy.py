from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RANK, TS_MEAN, DECAYLINEAR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack fundamentals: Price, volume, and returns for microstructure calculation
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    turnover = panel['turnover'].unstack('secid')

    # 1. Parkinson range volatility (60-day EMA)
    # Provides a lower-noise proxy for daily range volatility relative to close-to-close returns
    parkinson_vol = (np.log(h / l) ** 2) / (4 * np.log(2))
    vol_smooth = EMA(parkinson_vol, 60)

    # 2. Amihud liquidity proxy with clipped denominator
    # Using a floor (1e-6) prevents extreme spikes on low-volume days
    amihud_proxy = abs(ret) / (turnover + 1e-6)
    liq_smooth = EMA(amihud_proxy, 60)

    # 3. Regime-conditioned relative strength
    # Replacing the binary sign with a ZSCORE provides a smoother continuous regime tilt
    price_ma = c.rolling(60).mean()
    rel_strength = ZSCORE(c / price_ma - 1.0)

    # 4. Abnormal volume with decay smoothing to reduce signal churn
    # Applying DECAYLINEAR helps enforce persistence in the churn-heavy volume signal
    avg_vol = TS_MEAN(turnover, 60)
    abn_vol = DECAYLINEAR(turnover / (avg_vol + 1e-9), 60)

    # 5. Integrated Alpha: Microstructure and Regime interplay
    # Normalizing components via ZSCORE ensures neither dominates the ranking
    micro_risk = ZSCORE(liq_smooth) / (ZSCORE(vol_smooth) + 1e-9)
    raw_alpha = (micro_risk * rel_strength) + abn_vol

    # 6. Cross-sectional ranking for stable, long-only harness execution
    # RANK ensures we always output a standardized 0-1 distribution
    return RANK(raw_alpha)