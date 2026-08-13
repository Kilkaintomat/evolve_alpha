from __future__ import annotations
import pandas as pd
from helper import EMA, ZSCORE, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data for cross-sectional operations
    c = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    vol = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    
    # 1. Microstructure pressure: Close-to-VWAP divergence
    # Divergence from VWAP indicates intraday liquidity imbalance.
    # Using 1e-9 to prevent division by zero.
    pressure = (c - vwap) / (c + 1e-9)
    
    # 2. Volume-weighted volatility proxy
    # Capture 'informed' trading activity by weighting returns by volume
    # before calculating volatility; use exponential smoothing to reduce noise.
    vw_ret = EMA(ret * vol, 20) / (EMA(vol, 20) + 1e-9)
    
    # 3. Combine microstructure and volume-weighted trend.
    # Subtracting pressure captures potential mean-reversion in liquidity shocks,
    # while adding vw_ret captures volume-confirmed trends.
    # This mix differentiates the signal from pure momentum.
    raw_alpha = vw_ret - pressure
    
    # 4. Aggressive smoothing to reduce turnover and transaction costs.
    # Span=40 is chosen to target the slow-factor regime (factor_autocorr >= 0.9).
    smoothed = EMA(raw_alpha, span=40)
    
    # 5. ZSCORE normalization for stationary cross-sectional ranking.
    # Ensures that extreme outliers do not disproportionately affect the beta-neutral book.
    return ZSCORE(smoothed)