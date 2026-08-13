from __future__ import annotations
import pandas as pd
from helper import RANK, TS_MEAN, DELTA, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unpack core data components
    c = panel['close'].unstack('secid')
    h = panel['high'].unstack('secid')
    l = panel['low'].unstack('secid')
    v = panel['volume'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # Parkinson Range Volatility: robust proxy for range-based price dispersion
    # H/L is more stable than daily return std, lower noise helps signal stability
    parkinson = (h / l).rolling(20).apply(lambda y: (y**2).mean())**0.5
    
    # Price momentum: 20-day return momentum
    price_momentum = DELTA(c, 20) / c
    
    # Relative turnover: identify abnormal liquidity clusters
    rel_turnover = v / TS_MEAN(v, 60)
    
    # Combine components to identify low-vol, high-liquidity trends
    # This signal captures structural persistence rather than high-frequency noise
    raw_signal = price_momentum / (parkinson * rel_turnover)
    
    # Market residualization: neutralize beta sensitivity to isolate idiosyncratic alpha
    # Subtract beta*mkt_ret to filter out common market-wide risk factors
    beta = REGBETA(raw_signal, mkt_ret, 250)
    residual_signal = raw_signal - beta.shift(1) * mkt_ret
    
    # Temporal smoothing: use DECAYLINEAR to reduce signal volatility across time
    # This lowers turnover by weighting recent data more but incorporating past state
    smoothed_alpha = DECAYLINEAR(residual_signal, 10)
    
    # Cross-sectional ranking for long-only book constraint compliance
    return RANK(smoothed_alpha)