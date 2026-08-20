from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA, SHIFT

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Unstack data into wide format for cross-sectional operations
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    volume = panel['volume'].unstack('secid')
    ret = panel['ret'].unstack('secid')
    mkt_ret = panel['mkt_ret'].unstack('secid')
    
    # 1. Residual Momentum: capture stock-specific alpha relative to market
    # We use a 20-bar EMA to smooth the residuals and ensure persistence
    residuals = ret - mkt_ret
    mom = EMA(residuals, 20)
    
    # 2. Microstructure Price-Volume Discrepancy: capture liquidity-based reversal
    # A persistent divergence between price and VWAP signals mean reversion
    price_pressure = (close / vwap) - 1
    # We use a 20-bar EMA to avoid daily noise while keeping the signal responsive
    reversal = -EMA(price_pressure, 20)
    
    # 3. Liquidity weighting: modulate the reversal strength by volume turnover
    # This ensures the signal is most active in liquid, tradeable regimes
    turnover_vol = volume / volume.rolling(60).median()
    
    # Combine the components into a single alpha factor
    # Reversal (microstructure) + Residual Mom (directional)
    combined_alpha = reversal + 0.5 * mom
    
    # Apply liquidity modulation for stability
    factor = combined_alpha * turnover_vol
    
    # Final cross-sectional normalization for rank-based book consistency
    return ZSCORE(factor)