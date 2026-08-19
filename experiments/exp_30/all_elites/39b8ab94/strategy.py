from __future__ import annotations
import pandas as pd
from helper import ZSCORE, EMA

def entrypoint(panel: pd.DataFrame) -> pd.DataFrame:
    # Use raw return for consistency with target beta-residual metrics
    ret = panel['ret'].unstack('secid')
    # VWAP-close divergence: captures intraday buying/selling pressure
    # Divergence from VWAP is a classic microstructure signal
    close = panel['close'].unstack('secid')
    vwap = panel['vwap'].unstack('secid')
    # Ratio > 1 implies price is trading above average, potential exhaustion
    divergence = (close / vwap.replace(0, 1e-6)) - 1.0
    
    # Combine divergence with a momentum component to capture drift
    # 20-bar lookback matches the intraday grid liquidity decay
    momentum = ret.rolling(20).mean()
    factor = divergence * momentum
    
    # EMA smoothing stabilizes the ranking to reduce turnover
    # This directly addresses the high turnover penalty observed in lineage
    factor_smoothed = EMA(factor, 10)
    
    # Return ZSCORE to provide cross-sectional ranking
    # ZSCORE forces a distribution that is effective for long-only book construction
    return ZSCORE(factor_smoothed)