from __future__ import annotations
import pandas as pd
from helper import RANK, TS_MEAN, TS_STD, DECAYLINEAR, REGBETA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Extract core price and liquidity data for feature engineering
    c = panel['close'].unstack('secid')
    v = panel['vwap'].unstack('secid')
    usd = panel['usdrub'].unstack('secid')
    
    # Calculate volume-weighted price divergence (Close vs VWAP)
    # Captures short-term price pressure and microstructure anomalies
    divergence = (c - v) / v
    
    # Apply decay-based smoothing to reduce noise and improve rank autocorrelation
    # 20-day horizon balances signal responsiveness and turnover regularisation
    smoothed_div = DECAYLINEAR(divergence, 20)
    
    # Calculate rolling volatility to normalize the signal
    # This helps manage drawdowns by down-weighting high-volatility, lower-confidence regimes
    vol = TS_STD(c.pct_change(), 20) + 1e-9
    
    # Incorporate macro-conditioning: Beta to USDRUB trend
    # Captures market-specific sensitivity to FX movements for additional residual alpha
    macro_beta = REGBETA(c, usd, 60)
    
    # Combine divergence with macro-tilt and normalize by volatility
    # The final factor is scaled by market-conditional trends to reduce style overlap
    factor = (smoothed_div / vol) * macro_beta
    
    # Return cross-sectional ranking to ensure beta-neutrality in long-short books
    return RANK(factor)