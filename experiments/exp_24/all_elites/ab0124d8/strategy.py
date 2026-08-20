from __future__ import annotations
import pandas as pd
from helper import TS_RANK, DECAYLINEAR, TS_CORR, TS_MEAN, EMA, TS_STD, RANK, SCALE
from seed_pools.ops import INDNEUTRALIZE

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstacking core data for cross-sectional operations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    sector = panel['sector'].unstack('secid')

    # Divergence: Price/VWAP ratio captures intraday microstructure drift
    # Smoothing with EMA(20) to suppress high-frequency noise and lower turnover
    price_div = EMA((close / (vwap + 1e-9)) - 1.0, 20)
    
    # Volume-Price Interplay: Correlation of price and volume signals abnormal flow
    # Using a 20-day window to capture trend-supporting volume shocks
    pv_corr = TS_CORR(close, vol, 20)
    
    # Volatility Normalization: Divide by trailing 20-day return std to stabilize rank distribution
    # This forces the factor to weight signals by risk-adjusted return magnitude
    vol_norm = TS_STD(ret, 20)
    raw_alpha = (price_div * pv_corr) / (vol_norm + 1e-9)
    
    # Industry Neutralization: Remove sector-specific bias to maintain pure alpha
    neutral_alpha = INDNEUTRALIZE(raw_alpha, sector)
    
    # Persistence: Final smoothing via DECAYLINEAR to ensure signal survives execution lag
    # This improves ranking autocorrelation, directly addressing the turnover cost
    final_signal = DECAYLINEAR(neutral_alpha, 40)
    
    # Return scaled rank for cross-sectional consistency in the long-only book
    return RANK(final_signal)