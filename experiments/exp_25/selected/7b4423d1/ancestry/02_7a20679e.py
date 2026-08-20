from __future__ import annotations
import pandas as pd
import numpy as np
from helper import ZSCORE, EMA, RANK, DECAYLINEAR, CORR

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack primitives for microstructure/trend signals
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt = panel['mkt_ret'].unstack('secid')
    
    # 1. Microstructure: Corwin-Schultz spread proxy (high/low ratio)
    # Captures liquidity friction; 20-day EMA provides stability for trade-cost estimation.
    spread_proxy = EMA(np.log(h / l) ** 2, 20)
    
    # 2. Structural trend decomposition (Persistence)
    # Trend/Vol ratio captures momentum with volatility-adjusting decay-weighted bounds.
    long_trend = DECAYLINEAR(c, 120)
    short_trend = EMA(c, 20)
    trend_signal = (short_trend / long_trend) - 1.0
    
    # 3. New Mechanism: Information Diffusion Lag (Lead-Lag)
    # Capture cross-sectional beta to lagged market returns as friction proxy.
    # Using 60-day window to remain consistent with other structural parameters.
    lead_lag = CORR(ret, mkt.shift(1), 60)
    
    # 4. New Mechanism: Intraday Reversion
    # Overnight gap vs market to capture short-term mean reversion anomalies.
    gap = (o / c.shift(1) - 1.0) - mkt
    
    # 5. Integrated Alpha Construction
    # Blend microstructure, trend, and lead-lag mechanisms.
    # Normalization with ZSCORE ensures components contribute equally to the ranking.
    raw_alpha = ZSCORE(trend_signal) * ZSCORE(spread_proxy) + ZSCORE(lead_lag) - 0.5 * ZSCORE(gap)
    
    # 6. Stability Layer
    # Final smoothing prevents high-frequency churn and ensures low-turnover execution.
    alpha_smooth = EMA(raw_alpha, 10)
    
    # 7. Final cross-sectional ranking
    # Standardizes the output into a stable 0-1 range for the long-only harness.
    return RANK(alpha_smooth)