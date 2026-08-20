from __future__ import annotations
import pandas as pd
import numpy as np
from helper import RANK, EMA, DECAYLINEAR, IMAX, TS_MEAN, ZSCORE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core primitives
    c = panel['close'].unstack('secid')
    o = panel['open'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    vw = panel['vwap'].unstack('secid')
    
    # 1. Volume-Weighted Liquidity/Sentiment: Capture microstructure risk
    # Use log volume change as a proxy for liquidity shocks
    log_v = np.log1p(v)
    rel_vol = log_v / EMA(log_v, 60).replace(0.0, np.nan)
    
    # 2. Overnight Gap with Volume Filter: Only signal if volume confirms
    # Gap captures structural inefficiency, rel_vol acts as the conviction gate
    gap = ((o / c.shift(1)) - 1.0) * rel_vol
    
    # 3. Multi-scale Trend Anchor: Combine IMAX (short-term) and 252d return (long-term)
    # Improves regime consistency and Martin recency
    trend_short = IMAX(h, 30) / 30.0
    trend_long = (c / c.shift(252)) - 1.0
    
    # 4. Microstructure Pressure: Close relative to VWAP
    # Divergence indicates potential mean-reversion pressure
    micro = (c / vw.replace(0.0, np.nan)) - 1.0
    
    # 5. Volatility Normalization: Parkinson range
    # Using TS_MEAN(60) to provide a stable scalar for cross-sectional ranking
    parkinson = (np.log(h / l) ** 2) / (4.0 * np.log(2.0))
    vol_scaler = 1.0 / (TS_MEAN(parkinson, 60).replace(0.0, np.nan).pow(0.5) + 1e-9)
    
    # 6. Composite Alpha: Rank combined components to ensure equal contribution
    # Summation provides a robust multi-factor signal, scaled by volatility
    raw_signal = (RANK(trend_short) + RANK(trend_long) + RANK(gap) - RANK(micro)) * vol_scaler
    
    # 7. Final Smoothing: DECAYLINEAR(60) balances signal persistence and turnover
    # We aim to keep turnover low while retaining sufficient responsiveness to new information
    return DECAYLINEAR(raw_signal, 60)