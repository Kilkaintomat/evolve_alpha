from __future__ import annotations
import pandas as pd
from helper import RANK, TS_MEAN, REGBETA, DECAYLINEAR, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core components for factor construction
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    v = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')

    # 1. Microstructure: Normalize volume to cross-sectional comparability
    # Using ZSCORE of volume to ensure it doesn't dominate purely on scale
    vol_rank = ZSCORE(v)

    # 2. Intraday price pressure: (High - Close) captures mean-reversion signals
    # Normalize by price to keep the range stable
    pressure = (h - c) / c.replace(0, 1e-9)
    
    # 3. Raw alpha: Interaction between price exhaustion and normalized volume
    raw_alpha = -1.0 * pressure * vol_rank

    # 4. Market-Neutrality: Residualize against IMOEX to isolate stock-specific signal
    # Using 60-day window to remain responsive but smoother than instantaneous
    beta = REGBETA(raw_alpha, mkt_ret, 60)
    residual_alpha = raw_alpha - beta.shift(1) * mkt_ret

    # 5. Stability: Reduce signal turnover via temporal decay
    # 60-bar window aligns with the need to reduce annual turnover below ~10x
    smoothed_alpha = DECAYLINEAR(residual_alpha, 60)

    # Return the cross-sectional ranking
    return RANK(smoothed_alpha)