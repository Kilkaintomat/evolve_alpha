from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, ZSCORE, EMA, REGBETA, DECAYLINEAR, TS_STD

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking for cross-sectional operations
    adj_close = panel['adj_close'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    usdrub = panel['usdrub'].unstack('secid')

    # 1. Macro-conditionality: Beta to USDRUB to capture FX-risk sensitivity
    # Use 60-day window to calculate stable FX-beta exposure
    usdrub_beta = REGBETA(ret, usdrub, 60)

    # 2. Advanced Liquidity: Volume-turnover divergence
    # Using volume weighted by price range to measure liquidity depth
    # Divergence between range and volume is a strong proxy for microstructure noise
    range_vol = np.log(h / (l + 1e-9))
    liq_score = volume.rolling(20).mean() / (range_vol.rolling(20).mean() + 1e-6)

    # 3. Residual Alpha: USDRUB-beta scaled by liquidity score
    # Multiplicative interaction suppresses signal in low-liquidity (high-noise) regimes
    raw_alpha = usdrub_beta * ZSCORE(liq_score)

    # 4. Tail Risk Control: Parkinson range volatility filter
    # Penalize stocks with extreme ranges to improve Martin ratio
    vol_cap = RANK(1.0 / (range_vol.rolling(20).mean() + 1e-6))
    
    # 5. Smoothing and Final Ranking
    # Apply decay to capture trend persistence, capped by volatility health
    smoothed = EMA(DECAYLINEAR(raw_alpha, 12), 10) * vol_cap

    # Final cross-sectional ranking to produce the alpha signal
    return RANK(smoothed)